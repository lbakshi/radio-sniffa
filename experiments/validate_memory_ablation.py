"""Fixed nearest-memory controller evaluated on a separate synthetic seed set."""
import json
from validate_ablation import trial

if __name__=='__main__':
    for kind in ('kc_nearest','kc_shuffled_nearest','raw_nearest','descending'):
        rooms=[trial(seed,kind) for seed in range(3101,3121)]
        n=sum(r['n'] for r in rooms)
        print(json.dumps({'controller':kind,'rooms':len(rooms),'trials':n,
          'summary':{name:{'mean_cosine':round(sum(r[name]['mean']*r['n'] for r in rooms)/n,3),
          'toward':sum(r[name]['toward'] for r in rooms)} for name in ('actual','wrong_location','average_leader')},
          'per_room':rooms}),flush=True)
