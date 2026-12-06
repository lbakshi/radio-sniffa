"""Synthetic static RF field → fly-wired model → simulated fly body.

This uses an engineered action readout and ideal orientation measurement.
"""
import json,sys
import numpy as np
from flygym import Simulation
from flygym.anatomy import BodySegment,ContactBodiesPreset
from flygym.compose import FlatGroundWorld
from flygym.utils.math import Rotation3D
from flygym_demo.complex_terrain import (HybridTurningController,HybridControllerObservation,
    LocomotionAction,PreprogrammedSteps,apply_locomotion_action,make_locomotion_fly)
from validate_calibration import inputs,W,H
from validate_beacon import environment
from validate_trail import route,goal
from validate_pathway import norm
from validate_descending import DescendingPathway

def motor_command(error, method='linear'):
    # Saturating signed heading error keeps the turn command at 180 degrees.
    turn=.35*(np.sin(error) if method=='sine' else np.clip(error/(np.pi/2),-1.,1.))
    return np.array([1.-turn,1.+turn])

def trial(freeze=False,video_path=None,seed=1101,start_point=(3.5,2.5),turn_method='linear'):
    src,phase=environment(seed);network=DescendingPathway('flywire')
    train=norm(network.transform(inputs(route,src,phase,2.,np.random.default_rng(seed+53000),.25)))
    labels=norm(np.diff(route,axis=0));labels=np.vstack((labels,[0.,0.]))
    weights=np.linalg.solve(train@train.T+.05*np.eye(len(train)),labels)
    fly=make_locomotion_fly(name='follower',add_adhesion=True,colorize=False)
    if video_path:
        camera=fly.add_tracking_camera(name='body_cam',pos_offset=(-.5,-7.5,0.),rotation=Rotation3D('euler',(1.57,0.,0.)),fovy=35.)
    world=FlatGroundWorld();world.add_fly(fly,[0,0,.8],Rotation3D('quat',[1,0,0,0]),
        bodysegs_with_ground_contact=ContactBodiesPreset.TIBIA_TARSUS_ONLY,add_ground_contact_sensors=False)
    sim=Simulation(world);steps=PreprogrammedSteps();order=fly.get_actuated_jointdofs_order('position')
    if video_path:renderer=sim.set_renderer([camera],camera_res=(480,640),playback_speed=.2,output_fps=25)
    controller=HybridTurningController(timestep=sim.timestep,preprogrammed_steps=steps,output_dof_order=order)
    sim.reset();controller.reset(seed=0)
    apply_locomotion_action(sim,fly.name,LocomotionAction(joint_angles=steps.default_pose_by_dof_order(order),adhesion_onoff=np.ones(6,dtype=bool)))
    sim.warmup();thorax=fly.get_bodysegs_order().index(BodySegment('c_thorax'));sim.forward()
    origin=sim.get_body_positions(fly.name)[thorax].copy();start=np.array(start_point,dtype=float);rng=np.random.default_rng(seed+105000)
    scale=.2 # assumed meters of RF world per mm of simulated fly displacement
    observations=[];frozen=None;stride=round(.2/sim.timestep);command=np.ones(2)
    for i in range(round(1./sim.timestep)):
        if i%stride==0:
            sim.forward();p=sim.get_body_positions(fly.name)[thorax]
            world_p=np.clip(start+(p[:2]-origin[:2])*scale,[0,0],[W,H])
            reading=inputs(world_p.reshape(1,2),src,phase,2.,rng,.25)
            if frozen is None:frozen=reading.copy()
            if freeze:reading=frozen
            neural=norm(network.transform(reading));desired=norm(neural@train.T@weights)[0]
            # Quaternion orientation is supplied by the simulator, not inferred from RF.
            w,x,y,z=sim.get_body_rotations(fly.name)[thorax]
            heading=np.arctan2(2*(w*z+x*y),1-2*(y*y+z*z))
            error=np.arctan2(np.sin(np.arctan2(desired[1],desired[0])-heading),np.cos(np.arctan2(desired[1],desired[0])-heading))
            command=motor_command(error,turn_method)
            observations.append({'point_m':world_p.round(4).tolist(),'desired':desired.round(4).tolist(),
                'heading_rad':round(float(heading),4),'command':command.round(4).tolist()})
        body=HybridControllerObservation.from_sim(sim,fly.name)
        action=controller.step(command,body);apply_locomotion_action(sim,fly.name,action);sim.step()
        if video_path:sim.render_as_needed()
    sim.forward();p=sim.get_body_positions(fly.name)[thorax];end=np.clip(start+(p[:2]-origin[:2])*scale,[0,0],[W,H])
    if video_path:renderer.save_video(video_path)
    sim.close()
    assert np.isfinite(end).all()
    return {'frozen_input':freeze,'positions_and_decisions':observations,'end_m':end.round(4).tolist(),
        'start_goal_distance_m':round(float(np.linalg.norm(start-goal)),4),
        'end_goal_distance_m':round(float(np.linalg.norm(end-goal)),4)}

if __name__=='__main__':
    args=sys.argv[1:];method='sine' if '--legacy' in args else 'linear'
    args=[a for a in args if a!='--legacy'];video=args[0] if args else None
    print(json.dumps({'seconds':1.,'decision_interval_seconds':.2,
        'scale_m_per_fly_mm':.2,'results':[trial(False,video,turn_method=method),trial(True,turn_method=method)]},indent=2))
