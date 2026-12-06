"""Paired synthetic rolling-radio trajectories at different movement speeds."""
import json
import numpy as np
from measure_signal_freshness import collect
from validate_observed_availability import select_masks
from validate_sequence_gradient import run
if __name__=='__main__':
 masks=select_masks(collect());out=[]
 for kind in ('fly_kc','raw'):
  for step in (.05,.1,.2):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,progress_mode='bounded',masks=masks,listen_windows=8,listen_strategy='rolling',step_m=step) for s in range(25101,25121)]
    imp=np.array([v for r in rooms for v in r['improvement']]);near=[v for r in rooms for v in r['near']];travel=np.array([v for r in rooms for v in r['travel']])
    row={'kind':kind,'step_m':step,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'median_travel_m':float(np.median(travel)),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/rolling-speed-results.json','w') as f:json.dump({'mask_windows':len(masks),'results':out},f,indent=2)
