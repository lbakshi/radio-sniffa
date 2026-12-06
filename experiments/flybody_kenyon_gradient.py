"""Synthetic Kenyon scent gradient -> engineered Flybody flight reference.

The separate pretrained flight policy controls motor actions. Sources stay fixed.
No physical Seeed input, phone identity, landing or drone control is used.
"""
import json
import numpy as np
import tensorflow as tf
from flybody_radio_loop import flight_environment,POLICY
from flybody.tasks.synthetic_trajectories import constant_speed_trajectory
from flybody.tasks.task_utils import root2com,com2root
from validate_calibration import W,H,inputs
from validate_beacon import environment
from validate_grid_bearing import average_scans
from validate_trail import goal
from validate_pathway import actual,norm
from validate_live_repeatability import kc_codes

def trial(frozen=False):
 seed=1101;src,phase=environment(seed)
 memory=average_scans(goal.reshape(1,2),src,phase,np.random.default_rng(seed+53000),count=8)
 target=norm(kc_codes(memory,actual[0]))[0]
 duration=2.;env=flight_environment(duration);dt=env.control_timestep()
 q,v=constant_speed_trajectory(n_steps=int(duration/dt)+501,speed=20,init_pos=(0,0,1),body_rot_angle_y=-47.5,control_timestep=dt)
 env.task._traj_generator.set_next_trajectory(q,v);t=env.reset();spec=env.action_spec();origin=env.task._walker.get_pose(env.physics)[0].copy()
 start=np.array([3.5,2.5]);scale=.1;reference_heading=0.;sensor=np.random.default_rng(seed+105000)
 previous_reading=None;positions=[];values=[];records=[];outside=False
 for step in range(round(duration/dt)):
  if step%1000==0:
   position=start+(env.task._walker.get_pose(env.physics)[0][:2]-origin[:2])*scale
   if np.any(position<[0,0]) or np.any(position>[W,H]):outside=True;break
   reading=inputs(position.reshape(1,2),src,phase,2.,sensor,.25)
   if previous_reading is None:previous_reading=reading.copy()
   if frozen:reading=previous_reading
   valid=np.count_nonzero(reading[0,:12])>=3
   score=float((norm(kc_codes(reading,actual[0]))@target)[0]) if valid else None
   positions.append(position.copy());values.append(score)
   if len(positions)>12:positions.pop(0);values.pop(0)
   decision=len(records)
   # Four initial exploration references; bounded yaw limits realized motion.
   if decision<4:desired_heading=decision*np.pi/2;mode='explore'
   else:
    good=np.array([v is not None for v in values]);desired_heading=reference_heading;mode='hold'
    if good.sum()>=4:
     P=np.asarray(positions)[good];S=np.asarray([v for v in values if v is not None]);X=P-P.mean(axis=0);z=S-S.mean()
     z=z/max(float(np.sqrt(np.mean(z*z))),1e-9);gradient=np.linalg.solve(X.T@X+.1*np.eye(2),X.T@z)
     if np.linalg.norm(gradient)>1e-8:
      desired_heading=float(np.arctan2(gradient[1],gradient[0])+((-1 if decision%2==0 else 1)*np.pi/6));mode='gradient'
   error=float(np.arctan2(np.sin(desired_heading-reference_heading),np.cos(desired_heading-reference_heading)))
   yaw_rate=float(np.clip(error/.2,-2.,2.));root=env.task._ref_qpos[step].copy();com=root2com(root)
   future,futurevel=constant_speed_trajectory(n_steps=len(env.task._ref_qpos)-step,speed=20,yaw_speed=yaw_rate,
    init_pos=com,init_heading=reference_heading,body_rot_angle_y=-47.5,control_timestep=dt)
   env.task._ref_qpos[step:,:3]=com2root(future[:,:3],future[:,3:]);env.task._ref_qpos[step:,3:]=future[:,3:];env.task._ref_qvel[step:]=futurevel
   records.append({'time_s':round(float(env.physics.time()),4),'radio_position_m':position.round(4).tolist(),
    'score':round(score,6) if score is not None else None,'mode':mode,'desired_heading_rad':round(float(desired_heading),4),'reference_yaw_rate_rad_s':round(yaw_rate,4)})
   reference_heading+=yaw_rate*.2
  observation=tf.nest.map_structure(lambda x:tf.convert_to_tensor(np.asarray(x,dtype=np.float32)[None,...]),t.observation)
  canonical=np.asarray(POLICY(observation).mean()[0].numpy())
  if not np.isfinite(canonical).all():raise RuntimeError('Non-finite motor action')
  action=spec.minimum+(np.clip(canonical,-1,1)+1)*.5*(spec.maximum-spec.minimum);t=env.step(action.copy())
  if t.last():break
 end=start+(env.task._walker.get_pose(env.physics)[0][:2]-origin[:2])*scale
 result={'frozen':frozen,'simulated_seconds':round(float(env.physics.time()),4),'terminated':bool(t.last()),'outside_map':outside,
  'initial_goal_distance_m':round(float(np.linalg.norm(start-goal)),4),'final_goal_distance_m':round(float(np.linalg.norm(end-goal)),4),
  'end_radio_position_m':end.round(4).tolist(),'decisions':records}
 env.close();return result
if __name__=='__main__':
 out=[]
 for frozen in (False,True):
  row=trial(frozen);out.append(row);print(json.dumps(row),flush=True)
  with open('outputs/pherom-prototype/flybody-kenyon-gradient.json','w') as f:json.dump({'results':out},f,indent=2)
