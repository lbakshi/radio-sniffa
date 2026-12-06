"""Small DAgger-style trial on an engineered fly-derived motor bottleneck.

Teacher assists during data gathering; evaluations switch fully to the readout.
"""
import json
import numpy as np
import tensorflow as tf
from direct_motor_feasibility import collect,feedback_for
from direct_motor_rollout import fit,run
from flybody_radio_loop import flight_environment,POLICY
from flybody.tasks.synthetic_trajectories import constant_speed_trajectory
from validate_beacon import environment
from validate_calibration import inputs
from validate_descending import DescendingPathway

def gather(model,net,mix):
 env=flight_environment(1.0);dt=env.control_timestep()
 q,v=constant_speed_trajectory(n_steps=6000,speed=20,init_pos=(0,0,1),body_rot_angle_y=-47.5,control_timestep=dt)
 env.task._traj_generator.set_next_trajectory(q,v);t=env.reset();spec=env.action_spec();initial=env.task._walker.get_pose(env.physics)[0].copy()
 src,phase=environment(1101);rng=np.random.default_rng(116101);radio=None;features=[];labels=[]
 for step in range(5000):
  obs=t.observation
  if step%5==0:
   pos=env.task._walker.get_pose(env.physics)[0];xy=np.array([[3.5,2.5]])+(pos[:2]-initial[:2])[None,:]*.1
   radio=inputs(xy,src,phase,2.,rng,.25)[0]
  inp=tf.nest.map_structure(lambda x:tf.convert_to_tensor(np.asarray(x,dtype=np.float32)[None,...]),obs)
  teacher=np.clip(np.asarray(POLICY(inp).mean()[0].numpy()),-1,1)
  if step>=3000:
   z=radio.copy();z[np.r_[np.arange(12,27),np.arange(39,54)]]=(np.tanh(feedback_for(obs,'reference')/5.)+1.)/2.
   neural=net.transform(z[None,:])[0];mean,scale,weights,ym=model;learner=((neural-mean)/scale)@weights+ym
   if step%5==0:features.append(z);labels.append(teacher.copy())
   action=(1-mix)*teacher+mix*np.clip(learner,-1,1)
  else:action=teacher
  action=np.clip(action,-1,1);a=spec.minimum+(action+1)*.5*(spec.maximum-spec.minimum);t=env.step(a.copy())
  if t.last():break
 elapsed=float(env.physics.time());ended=bool(t.last());env.close()
 return np.array(features),np.array(labels),{'teacher_assisted_learner_fraction':mix,'samples_added':len(features),'seconds':round(elapsed,4),'terminated':ended}

if __name__=='__main__':
 x,y,_=collect('reference');x=x[:600];y=y[:600];net=DescendingPathway('flywire');results=[];rounds=[]
 model=fit(net.transform(x),y)
 for i in range(3):
  evaluation=run('fly',model,net,'reference');evaluation['iteration']=i;results.append(evaluation)
  print(json.dumps({'evaluation':evaluation}),flush=True)
  with open('outputs/pherom-prototype/direct-motor-dagger.json','w') as f:json.dump({'evaluations':results,'training_rounds':rounds},f,indent=2)
  if i==2:break
  nx,ny,info=gather(model,net,(.2,.5)[i]);rounds.append(info);print(json.dumps({'training':info}),flush=True)
  if not len(nx):break
  x=np.vstack((x,nx));y=np.vstack((y,ny));model=fit(net.transform(x),y)
