"""Compare goal-relative trail-memory bearings with wrong-location input."""
import json
from validate_ablation import trial

if __name__=='__main__':
    for kind in ('kc_position','kc_shuffled_position','raw_position','descending'):
        rooms=[trial(seed,kind) for seed in range(4101,4121)]
        n=sum(r['n'] for r in rooms)
        print(json.dumps({'controller':kind,'rooms':len(rooms),'trials':n,
          'summary':{name:{'mean_cosine':round(sum(r[name]['mean']*r['n'] for r in rooms)/n,3),
          'toward':sum(r[name]['toward'] for r in rooms)} for name in ('actual','wrong_location','average_leader')},
          'per_room':rooms}),flush=True)
