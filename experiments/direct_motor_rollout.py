"""Teacher warmup, then a learned fly-derived motor readout controls Flybody.

Synthetic sensory mapping and ridge output are engineered; no physical device.
"""
import json
import numpy as np
import tensorflow as tf
from direct_motor_feasibility import collect,feedback_for
from flybody_radio_loop import flight_environment,POLICY
from flybody.tasks.synthetic_trajectories import constant_speed_trajectory
from validate_beacon import environment
from validate_calibration import inputs
from validate_descending import DescendingPathway
from flybody.tasks.constants import _TERMINAL_HEIGHT,_TERMINAL_QACC

def fit(x,y):
 mean=x.mean(axis=0);scale=np.maximum(x.std(axis=0),1e-5);z=(x-mean)/scale;ym=y.mean(axis=0)
 weights=np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@(y-ym))
 return mean,scale,weights,ym

def run(kind,model,net,feedback_mode="original",teacher_indices=None,secondary_model=None,secondary_indices=None):
 env=flight_environment(1.0);dt=env.control_timestep()
 q,v=constant_speed_trajectory(n_steps=6000,speed=20,init_pos=(0,0,1),body_rot_angle_y=-47.5,control_timestep=dt)
 env.task._traj_generator.set_next_trajectory(q,v);t=env.reset();spec=env.action_spec();initial=env.task._walker.get_pose(env.physics)[0].copy()
 src,phase=environment(1101);rng=np.random.default_rng(116101);radio=None;errors=[];clipped=0;done_reason='duration'
 for step in range(5000):
  obs=t.observation
  if step%5==0:
   pos=env.task._walker.get_pose(env.physics)[0];xy=np.array([[3.5,2.5]])+(pos[:2]-initial[:2])[None,:]*.1
   radio=inputs(xy,src,phase,2.,rng,.25)[0]
  if step<3000 or kind=='teacher':
   inp=tf.nest.map_structure(lambda x:tf.convert_to_tensor(np.asarray(x,dtype=np.float32)[None,...]),obs)
   action=np.asarray(POLICY(inp).mean()[0].numpy())
  elif kind=='mean':action=model[3]
  else:
   z=radio.copy();feedback=feedback_for(obs,feedback_mode)
   z[np.r_[np.arange(12,27),np.arange(39,54)]]=(np.tanh(feedback/5.)+1.)/2.
   raw_z=z.copy()
   if kind=='fly':z=net.transform(z[None,:])[0]
   if callable(model):action=model(z)
   else:
    mean,scale,weight,ym=model;action=((z-mean)/scale)@weight+ym
  if step>=3000 and secondary_model is not None:
   auxiliary=secondary_model(raw_z);action=np.asarray(action).copy();action[secondary_indices]=auxiliary[secondary_indices]
  if step>=3000 and teacher_indices:
   inp=tf.nest.map_structure(lambda x:tf.convert_to_tensor(np.asarray(x,dtype=np.float32)[None,...]),obs)
   teacher=np.asarray(POLICY(inp).mean()[0].numpy())
   action=np.asarray(action).copy();action[teacher_indices]=teacher[teacher_indices]
  if not np.isfinite(action).all():done_reason='nonfinite_action';break
  clipped+=int(step>=3000 and np.any(abs(action)>1));action=np.clip(action,-1,1)
  a=spec.minimum+(action+1)*.5*(spec.maximum-spec.minimum);t=env.step(a.copy())
  if step>=3000 and step%5==0:
   p=env.task._walker.get_pose(env.physics)[0];ref=env.task._ref_qpos[min(step+1,len(env.task._ref_qpos)-1),:3];errors.append(float(np.linalg.norm(p-ref)))
  if t.last():done_reason='environment_terminated';break
 height=float(np.asarray(env.task._walker.observables.thorax_height(env.physics)))
 acceleration=float(np.linalg.norm(env.physics.data.qacc))
 diagnostics={'thorax_height_model_units':height,'terminal_height_model_units':_TERMINAL_HEIGHT,
  'qacc_norm':acceleration,'terminal_qacc_norm':_TERMINAL_QACC,
  'height_below_limit':height<_TERMINAL_HEIGHT,'acceleration_exceeded':acceleration>_TERMINAL_QACC,
  'trajectory_end':bool(env.task._reached_traj_end),'discount':float(t.discount) if t.discount is not None else None}
 result={'controller':kind,'teacher_action_indices':teacher_indices or [],'simulated_seconds':round(float(env.physics.time()),4),'post_switch_seconds':round(max(0.,float(env.physics.time())-.6),4),
  'reason':done_reason,'terminal_diagnostics':diagnostics,'mean_post_switch_tracking_error_model_units':float(np.mean(errors)) if errors else None,
  'last_tracking_error_model_units':errors[-1] if errors else None,'post_switch_steps_with_clipping':clipped}
 env.close();return result

if __name__=='__main__':
 x,y,t=collect();assert len(x)>=1000;split=600;net=DescendingPathway('flywire')
 models={'raw':fit(x[:split],y[:split]),'fly':fit(net.transform(x[:split]),y[:split]),'mean':fit(np.zeros((split,1)),y[:split])}
 rows=[]
 for kind in ('teacher','mean','raw','fly'):
  r=run(kind,models.get(kind),net);rows.append(r);print(json.dumps(r),flush=True)
  with open('outputs/pherom-prototype/direct-motor-rollout.json','w') as f:json.dump({'results':rows},f,indent=2)
