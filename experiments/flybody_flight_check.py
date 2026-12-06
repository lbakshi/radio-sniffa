"""Published Flybody flight policy vs zero policy action on one reference.

This validates a low-level pretrained motor controller, not FlyWire or RF.
Run from the project root with work/flybody-venv/bin/python.
"""
import json
import numpy as np
import tensorflow as tf
import tensorflow_probability as tfp
from flybody.fly_envs import flight_imitation

# Register the old distribution TypeSpec before loading the saved model.
_ = tfp.distributions.Independent(tfp.distributions.Normal([0.],[1.]),1)
policy=tf.saved_model.load('work/flybody-policy/flight')

def run(use_policy):
    env=flight_imitation('work/flybody-data/flight-dataset_saccade-evasion_augmented.hdf5',
        'work/flybody-data/wing_pattern_fmech.npy',randomize_start_step=False,
        terminal_com_dist=float('inf'),random_state=np.random.RandomState(7))
    env.task.set_next_trajectory_index(0)
    step=env.reset();spec=env.action_spec();initial=env.task._walker.get_pose(env.physics)[0].copy()
    errors=[];actions=[]
    for _ in range(500):
        if use_policy:
            obs=tf.nest.map_structure(lambda v:tf.convert_to_tensor(np.asarray(v,dtype=np.float32)[None,...]),step.observation)
            canonical=np.asarray(policy(obs).mean()[0].numpy())
        else:canonical=np.zeros(spec.shape)
        assert np.isfinite(canonical).all()
        action=spec.minimum+(np.clip(canonical,-1,1)+1)*.5*(spec.maximum-spec.minimum)
        step=env.step(action.copy())
        actual=env.task._walker.get_pose(env.physics)[0]
        ref=env.task._ghost.get_pose(env.physics)[0]-env.task._ghost_offset
        assert np.isfinite(actual).all() and np.isfinite(ref).all()
        errors.append(float(np.linalg.norm(actual-ref)));actions.append(float(np.linalg.norm(canonical)))
        if step.last():break
    end=env.task._walker.get_pose(env.physics)[0].copy()
    result={'policy':use_policy,'steps':len(errors),'simulated_seconds':round(env.physics.time(),6),
        'mean_reference_root_error_model_units':round(float(np.mean(errors)),6),
        'final_reference_root_error_model_units':round(errors[-1],6),
        'root_displacement_model_units':np.round(end-initial,6).tolist(),
        'mean_policy_action_norm':round(float(np.mean(actions)),6),'terminated':bool(step.last())}
    env.close()
    return result

if __name__=='__main__':
    print(json.dumps({'reference_trajectory':0,'results':[run(True),run(False)],
        'note':'Published low-level policy vs zero action, both with wingbeat generator; no RF or fly connectome.'},indent=2))
