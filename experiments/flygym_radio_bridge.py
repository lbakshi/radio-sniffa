"""Single live-radio snapshot drives a simulated fly through an arbitrary adapter.

The stationary Seeed and moving fly are not in a closed spatial feedback loop.
"""
import json,urllib.request
import numpy as np
from flygym import Simulation
from flygym.anatomy import BodySegment,ContactBodiesPreset
from flygym.compose import FlatGroundWorld
from flygym.utils.math import Rotation3D
from flygym_demo.complex_terrain import (HybridTurningController,HybridControllerObservation,
    LocomotionAction,PreprogrammedSteps,apply_locomotion_action,make_locomotion_fly)

def adapt(values):
    x=np.asarray(values,dtype=float)
    if x.shape!=(30,) or not np.isfinite(x).all() or np.max(x)<=0:raise ValueError('No usable circuit activity')
    # Explicitly arbitrary grouping, not a biological descending-neuron map.
    imbalance=(x[::2].mean()-x[1::2].mean())/max(x.mean(),1e-12)
    turn=float(np.clip(.1*imbalance,-.35,.35))
    return np.array([1.+turn,1.-turn])

def run(command):
    fly=make_locomotion_fly(name='radio_concept',add_adhesion=True,colorize=False)
    world=FlatGroundWorld();world.add_fly(fly,[0,0,.8],Rotation3D('quat',[1,0,0,0]),
       bodysegs_with_ground_contact=ContactBodiesPreset.TIBIA_TARSUS_ONLY,add_ground_contact_sensors=False)
    sim=Simulation(world);steps=PreprogrammedSteps();order=fly.get_actuated_jointdofs_order('position')
    controller=HybridTurningController(timestep=sim.timestep,preprogrammed_steps=steps,output_dof_order=order)
    sim.reset();controller.reset(seed=0)
    apply_locomotion_action(sim,fly.name,LocomotionAction(joint_angles=steps.default_pose_by_dof_order(order),adhesion_onoff=np.ones(6,dtype=bool)))
    sim.warmup();thorax=fly.get_bodysegs_order().index(BodySegment('c_thorax'))
    sim.forward();start=sim.get_body_positions(fly.name)[thorax].copy()
    for _ in range(int(.25/sim.timestep)):
        obs=HybridControllerObservation.from_sim(sim,fly.name)
        action=controller.step(command,obs);apply_locomotion_action(sim,fly.name,action);sim.step()
    sim.forward();end=sim.get_body_positions(fly.name)[thorax].copy();sim.close()
    assert np.isfinite(end).all()
    return np.round(end-start,6).tolist()

if __name__=='__main__':
    with urllib.request.urlopen('http://127.0.0.1:8767/api/live',timeout=5) as response:state=json.load(response)
    if state.get('status')!='live':raise RuntimeError('Seeed live input unavailable')
    command=adapt(state['dn_values'])
    result={'input':'one live Seeed circuit snapshot','mapped_signals':state['mapped'],'present_signals':state['present'],
      'command':command.round(6).tolist(),'baseline_displacement_mm':run(np.ones(2)),
      'live_command_displacement_mm':run(command),'test_turn_displacement_mm':run(np.array([1.35,.65])),
      'seconds_per_run':.25,'note':'Stationary receiver; synthetic fly has no RF spatial feedback.'}
    print(json.dumps(result))
