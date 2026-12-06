"""Compare single-window vs multi-window grid navigation in new rooms."""
import json
from validate_grid_runs import run

if __name__=='__main__':
    for mode in ('single','multi'):
        for kind in ('fly','shuffled','raw','average'):
            rooms=[run(seed,kind,mode) for seed in range(7101,7111)]
            print(json.dumps({'mode':mode,'kind':kind,'rooms':len(rooms),**{k:sum(r[k] for r in rooms) for k in
              ('trials','correct_stop','false_stop','timeout','near_without_correct_stop','calibrated')},'per_room':rooms}),flush=True)
