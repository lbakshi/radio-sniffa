"""Offline imitation of a flight policy through a fly-derived activity bottleneck.

This is not closed-loop control. FlyWire sensory mapping and readout are invented;
body dynamics and teacher labels come from Flybody's non-connectome policy.
"""
import json
import numpy as np
import tensorflow as tf
from flybody_radio_loop import flight_environment,POLICY
from flybody.tasks.synthetic_trajectories import constant_speed_trajectory
from validate_calibration import inputs
from validate_beacon import environment
from validate_pathway import norm
from validate_descending import DescendingPathway

def feedback_for(obs, mode='original'):
 if mode=='original':
  keys=('walker/gyro','walker/velocimeter','walker/world_zaxis','walker/joints_pos','walker/joints_vel')
  return np.concatenate([np.ravel(obs[k]) for k in keys])[:30]
 if mode=='wing':
  # Observable joints 3:9 are the six wing axes in this Flybody model.
  values=np.concatenate((obs['walker/ref_displacement'][0],obs['walker/ref_root_quat'][0],obs['walker/gyro'],obs['walker/velocimeter'],obs['walker/world_zaxis'],obs['walker/joints_pos'][3:9],obs['walker/joints_vel'][3:9]/500.,obs['walker/accelerometer'][:2]/500.))
  assert len(values)==30
  return values
 if mode=='reference':
  # One point of the engineered reference plus simulated body feedback.
  values=np.concatenate((obs['walker/ref_displacement'][0],obs['walker/ref_root_quat'][0],obs['walker/gyro'],obs['walker/velocimeter'],obs['walker/world_zaxis'],obs['walker/joints_pos']))
  assert len(values)>=30
  return values[:30]
 raise ValueError('Unknown feedback mapping')

def collect(feedback_mode='original'):
 env=flight_environment(1.0);dt=env.control_timestep()
 q,v=constant_speed_trajectory(n_steps=6000,speed=20,init_pos=(0,0,1),body_rot_angle_y=-47.5,control_timestep=dt)
 env.task._traj_generator.set_next_trajectory(q,v);timestep=env.reset();spec=env.action_spec();initial=env.task._walker.get_pose(env.physics)[0].copy()
 source,phase=environment(1101);rng=np.random.default_rng(116101);features=[];actions=[];times=[]
 for step in range(5000):
  obs=timestep.observation
  inp=tf.nest.map_structure(lambda x:tf.convert_to_tensor(np.asarray(x,dtype=np.float32)[None,...]),obs)
  canonical=np.asarray(POLICY(inp).mean()[0].numpy());assert np.isfinite(canonical).all()
  if step%5==0:
   pos=env.task._walker.get_pose(env.physics)[0];xy=np.array([[3.5,2.5]])+(pos[:2]-initial[:2])[None,:]*.1
   radio=inputs(xy,source,phase,2.,rng,.25)[0]
   # 30 arbitrary simulated proprioceptive features fill unused PN channels.
   proprio=feedback_for(obs,feedback_mode)
   slots=np.r_[np.arange(12,27),np.arange(39,54)]
   radio[slots]=(np.tanh(proprio/5.)+1.)/2.
   features.append(radio);actions.append(np.clip(canonical,-1,1));times.append(float(env.physics.time()))
  a=spec.minimum+(np.clip(canonical,-1,1)+1)*.5*(spec.maximum-spec.minimum);timestep=env.step(a.copy())
  if timestep.last():break
 env.close();return np.array(features),np.array(actions),np.array(times)

def assess(x,y,split):
 # Train-only centering/scaling; a ridge readout, not a biological synapse fit.
 x0=x[:split].mean(axis=0);scale=np.maximum(x[:split].std(axis=0),1e-5)
 X=(x-x0)/scale;Xm=X[:split];y0=y[:split].mean(axis=0)
 weights=np.linalg.solve(Xm.T@Xm+1.*np.eye(Xm.shape[1]),Xm.T@(y[:split]-y0))
 predicted=X[split:]@weights+y0;err=predicted-y[split:]
 return {'rmse':float(np.sqrt(np.mean(err**2))),'mean_absolute_error':float(np.mean(abs(err))),
  'per_action_rmse':np.sqrt(np.mean(err**2,axis=0)).round(4).tolist()}
if __name__=='__main__':
 x,y,t=collect();n=len(x);split=int(n*.6);assert n>300 and x.shape[1]==54 and y.shape[1]==12
 results={'mean_action_baseline':assess(np.zeros((n,1)),y,split),'raw_sensor_readout':assess(x,y,split)}
 for name in ('flywire','shuffled'):
  features=DescendingPathway(name).transform(x)
  results[name+'_descending_readout']=assess(features,y,split)
 out={'samples':n,'train_samples':split,'test_samples':n-split,'train_interval_s':[round(float(t[0]),4),round(float(t[split-1]),4)],'test_interval_s':[round(float(t[split]),4),round(float(t[-1]),4)],
  'results':results,'limitations':'Offline time-split imitation on one teacher-controlled flight; no deployment, training across trajectories or physical Seeed data. Feature-to-neuron assignment and ridge readout are invented.'}
 with open('outputs/pherom-prototype/direct-motor-feasibility.json','w') as f:json.dump(out,f,indent=2)
 print(json.dumps(out,indent=2),flush=True)
