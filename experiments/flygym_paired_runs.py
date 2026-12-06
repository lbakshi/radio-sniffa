"""Small paired embodied comparison; stationary simulated sources."""
import json
from flygym_closed_loop import trial

if __name__=='__main__':
    for seed in (1101,1102):
        for point in ((1.5,2.5),(3.5,4.5),(5.5,3.5)):
            changing=trial(False,seed=seed,start_point=point,turn_method='sine')
            frozen=trial(True,seed=seed,start_point=point,turn_method='sine')
            assert changing['positions_and_decisions'][0]['desired']==frozen['positions_and_decisions'][0]['desired']
            print(json.dumps({'scene':seed,'start':point,'changing_end_m':changing['end_m'],
                'frozen_end_m':frozen['end_m'],'initial_goal_distance_m':changing['start_goal_distance_m'],
                'changing_goal_distance_m':changing['end_goal_distance_m'],
                'frozen_goal_distance_m':frozen['end_goal_distance_m']}),flush=True)
