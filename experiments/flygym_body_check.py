"""Headless FlyGym body sanity check, using FlyGym's walking controller.

This does not connect the radio model or FlyWire to the body.
"""
import json
import numpy as np
from flygym import Simulation
from flygym.anatomy import BodySegment, ContactBodiesPreset
from flygym.compose import FlatGroundWorld
from flygym.utils.math import Rotation3D
from flygym_demo.complex_terrain import (HybridTurningController,
    HybridControllerObservation, LocomotionAction, PreprogrammedSteps,
    apply_locomotion_action, make_locomotion_fly)

fly=make_locomotion_fly(name='radio_concept',add_adhesion=True,colorize=False)
world=FlatGroundWorld()
world.add_fly(fly,[0,0,.8],Rotation3D('quat',[1,0,0,0]),
    bodysegs_with_ground_contact=ContactBodiesPreset.TIBIA_TARSUS_ONLY,
    add_ground_contact_sensors=False)
sim=Simulation(world)
steps=PreprogrammedSteps()
order=fly.get_actuated_jointdofs_order('position')
controller=HybridTurningController(timestep=sim.timestep,preprogrammed_steps=steps,output_dof_order=order)
sim.reset();controller.reset(seed=0)
apply_locomotion_action(sim,fly.name,LocomotionAction(
    joint_angles=steps.default_pose_by_dof_order(order),adhesion_onoff=np.ones(6,dtype=bool)))
sim.warmup();thorax=fly.get_bodysegs_order().index(BodySegment('c_thorax'))
sim.forward();start=sim.get_body_positions(fly.name)[thorax].copy()
for _ in range(int(.25/sim.timestep)):
    obs=HybridControllerObservation.from_sim(sim,fly.name)
    action=controller.step(np.array([1.,1.]),obs)
    apply_locomotion_action(sim,fly.name,action);sim.step()
sim.forward();end=sim.get_body_positions(fly.name)[thorax].copy()
assert np.isfinite(end).all()
print(json.dumps({'seconds':.25,'timestep':sim.timestep,'actuated_dofs':len(order),
    'thorax_displacement_mm':np.round(end-start,4).tolist(),
    'controller':'FlyGym hybrid walking; no FlyWire or radio input'}))
sim.close()
