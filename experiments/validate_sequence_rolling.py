"""Compare 8-window stationary blocks with rolling 8-window moving input."""
import json
import numpy as np
from measure_signal_freshness import collect
from validate_observed_availability import select_masks
from validate_sequence_gradient import run
if __name__=='__main__':
 masks=select_masks(collect());out=[]
 for kind in ('fly_kc','raw'):
  for strategy in ('block','rolling'):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,progress_mode='bounded',masks=masks,listen_windows=8,listen_strategy=strategy) for s in range(24101,24121)]
    imp=np.array([v for r in rooms for v in r['improvement']]);near=[v for r in rooms for v in r['near']];dist=np.array([v for r in rooms for v in r['mean_trail_distance']])
    row={'kind':kind,'strategy':strategy,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'mean_trail_distance_m':float(dist.mean()),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-rolling-results.json','w') as f:json.dump({'mask_windows':len(masks),'results':out},f,indent=2)
