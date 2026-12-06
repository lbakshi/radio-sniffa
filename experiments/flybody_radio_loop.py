"""Synthetic stationary radio -> FlyWire-derived direction -> Flybody flight.

The published non-connectome flight policy tracks an engineered reference.
No physical receiver data, phone identity, or real drone is used here.
"""
import json
import numpy as np
import tensorflow as tf
import tensorflow_probability as tfp
from dm_control import composer
from dm_control.locomotion.arenas import floors
from flybody.fruitfly import fruitfly
from flybody.tasks.flight_imitation import FlightImitationWBPG
from flybody.tasks.pattern_generators import WingBeatPatternGenerator
from flybody.tasks.trajectory_loaders import InferenceFlightTrajectoryLoader
from flybody.tasks.synthetic_trajectories import constant_speed_trajectory
from flybody.tasks.task_utils import root2com,com2root
from validate_calibration import inputs,W,H,train
from validate_grid_bearing import average_scans
from validate_beacon import environment
from validate_trail import route,goal
from validate_pathway import norm
from validate_descending import DescendingPathway

_ = tfp.distributions.Independent(tfp.distributions.Normal([0.],[1.]),1)
POLICY=tf.saved_model.load('work/flybody-policy/flight')

def flight_environment(duration):
    # The upstream convenience factory fixes its episode at 0.6 seconds.
    # Construct the same task with a longer explicit limit.
    limit = duration + 1.0
    task = FlightImitationWBPG(walker=fruitfly.FruitFly, arena=floors.Floor(),
        wbpg=WingBeatPatternGenerator(base_pattern_path='work/flybody-data/wing_pattern_fmech.npy'),
        traj_generator=InferenceFlightTrajectoryLoader(), terminal_com_dist=float('inf'),
        initialize_qvel=True, force_actuators=False, disable_legs=True,
        time_limit=limit, joint_filter=0., future_steps=5)
    return composer.Environment(time_limit=limit, task=task,
        random_state=np.random.RandomState(7), strip_singleton_obs_buffer_dim=True)

def trial(frozen=False, start=(3.5, 2.5), duration=0.5, teaching="trail", frame_dir=None):
    seed=1101;source,phase=environment(seed);network=DescendingPathway('flywire')
    if teaching=='grid':
        samples=average_scans(train,source,phase,np.random.default_rng(seed+53000),count=8)
        labels=norm(goal-train)
    elif teaching=='trail':
        samples=inputs(route,source,phase,2.,np.random.default_rng(seed+53000),.25)
        labels=norm(np.diff(route,axis=0));labels=np.vstack((labels,[0.,0.]))
    else:raise ValueError('Unknown teaching mode')
    training=norm(network.transform(samples))
    weights=np.linalg.solve(training@training.T+.05*np.eye(len(training)),labels)
    env=flight_environment(duration)
    dt=env.control_timestep();assert abs(dt-.0002)<1e-12
    qpos,qvel=constant_speed_trajectory(n_steps=int(duration / dt) + 501,speed=20,init_pos=(0,0,1),
        body_rot_angle_y=-47.5,control_timestep=dt)
    env.task._traj_generator.set_next_trajectory(qpos,qvel)
    timestep=env.reset();spec=env.action_spec();initial=env.task._walker.get_pose(env.physics)[0].copy()
    radio_start=np.array(start,dtype=float);scale=.1 # RF meters per Flybody model unit (centimeter)
    sensor=np.random.default_rng(seed+105000);reading0=None;records=[];heading=0.;action_norm=[];exit_room=False
    # Update decisions every 0.2 simulated seconds.
    for step in range(round(duration / dt)):
        if step%1000==0:
            position=env.task._walker.get_pose(env.physics)[0]
            radio_position=radio_start+(position[:2]-initial[:2])*scale
            if np.any(radio_position < [0,0]) or np.any(radio_position > [W,H]):
                exit_room=True
                break
            reading=inputs(radio_position.reshape(1,2),source,phase,2.,sensor,.25)
            if reading0 is None:reading0=reading.copy()
            if frozen:reading=reading0
            desired=norm(norm(network.transform(reading))@training.T@weights)[0]
            target_heading=float(np.arctan2(desired[1],desired[0]))
            error=float(np.arctan2(np.sin(target_heading-heading),np.cos(target_heading-heading)))
            yaw_rate=float(np.clip(error/.2,-2.,2.))
            # Reference remains continuous at the last reference pose. The
            # model has ideal orientation and a bounded artificial steering adapter.
            current_root=env.task._ref_qpos[step].copy();current_com=root2com(current_root)
            future_pos,future_vel=constant_speed_trajectory(
                n_steps=len(env.task._ref_qpos)-step,speed=20,yaw_speed=yaw_rate,
                init_pos=current_com,init_heading=heading,body_rot_angle_y=-47.5,control_timestep=dt)
            future_root=com2root(future_pos[:,:3],future_pos[:,3:])
            env.task._ref_qpos[step:,:3]=future_root
            env.task._ref_qpos[step:,3:]=future_pos[:,3:]
            env.task._ref_qvel[step:]=future_vel
            records.append({'time_s':round(env.physics.time(),4),'radio_position_m':radio_position.round(4).tolist(),
                'desired':desired.round(4).tolist(),'reference_yaw_rate':round(yaw_rate,4),
                'reference_preview_200ms_model_units':future_pos[min(1000,len(future_pos)-1),:3].round(4).tolist()})
            heading+=yaw_rate*.2
        ob=tf.nest.map_structure(lambda v:tf.convert_to_tensor(np.asarray(v,dtype=np.float32)[None,...]),timestep.observation)
        canonical=POLICY(ob).mean()[0].numpy()
        if not np.isfinite(canonical).all():raise RuntimeError('Non-finite flight action')
        action=spec.minimum+(np.clip(canonical,-1,1)+1)*.5*(spec.maximum-spec.minimum)
        timestep=env.step(action.copy());action_norm.append(float(np.linalg.norm(canonical)))
        if frame_dir is not None and step%200==0:
            from PIL import Image
            from pathlib import Path
            frame_path=Path(frame_dir);frame_path.mkdir(parents=True,exist_ok=True)
            Image.fromarray(env.physics.render(height=480,width=640,camera_id=1)).save(frame_path/f'{step//200:04d}.png')
        if timestep.last():break
    final=env.task._walker.get_pose(env.physics)[0].copy()
    if not np.isfinite(final).all():raise RuntimeError('Non-finite simulated body position')
    end=radio_start+(final[:2]-initial[:2])*scale
    result={'teaching':teaching,'frozen_radio':frozen,'start_radio_position_m':radio_start.tolist(),'simulated_seconds':round(env.physics.time(),4),
        'terminated':bool(timestep.last()),'outside_radio_map':exit_room,'decisions':records,'end_radio_position_m':end.round(4).tolist(),
        'start_goal_distance_m':round(float(np.linalg.norm(radio_start-goal)),4),
        'end_goal_distance_m':round(float(np.linalg.norm(end-goal)),4),
        'flight_root_displacement_model_units':(final-initial).round(4).tolist(),
        'mean_policy_action_norm':round(float(np.mean(action_norm)),4)}
    env.close();return result

if __name__=='__main__':
    print(json.dumps({'results':[trial(False),trial(True)],'note':'Synthetic planar radio; flight policy is not connectome-derived; no stop or physical navigation.'},indent=2))
