"""Verify a reverse desired heading requests a turn and affects body motion."""
import json
import numpy as np
from flygym_closed_loop import motor_command
from flygym_radio_bridge import run

if __name__=='__main__':
    forward=motor_command(0.)
    reverse_left=motor_command(np.pi)
    reverse_right=motor_command(-np.pi)
    legacy=motor_command(np.pi,'sine')
    assert np.allclose(forward,[1.,1.]) and np.allclose(legacy,forward)
    assert np.allclose(reverse_left,[.65,1.35]) and np.allclose(reverse_right,[1.35,.65])
    outcomes={'forward':run(forward),'reverse_left':run(reverse_left),'reverse_right':run(reverse_right)}
    assert not np.allclose(outcomes['forward'],outcomes['reverse_left'])
    assert not np.allclose(outcomes['forward'],outcomes['reverse_right'])
    print(json.dumps({'commands':{'forward':forward.tolist(),'reverse_left':reverse_left.tolist(),
        'reverse_right':reverse_right.tolist(),'old_reverse':legacy.tolist()},'displacements_mm':outcomes,
        'duration_seconds':.25,'note':'Fixed heading commands, not a navigation or completed-turn test.'}))
