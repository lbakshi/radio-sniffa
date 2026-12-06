"""Compare listening duration with Seeed availability masks in synthetic trails."""
import json
import numpy as np
from measure_signal_freshness import collect
from validate_observed_availability import select_masks
from validate_sequence_gradient import run
if __name__=='__main__':
 masks=select_masks(collect());out=[]
 for kind in ('fly_kc','raw'):
  for windows in (4,8,16):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,progress_mode='bounded',masks=masks,listen_windows=windows) for s in range(23101,23121)]
    imp=np.array([v for r in rooms for v in r['improvement']]);near=[v for r in rooms for v in r['near']];distance=np.array([v for r in rooms for v in r['mean_trail_distance']])
    row={'kind':kind,'windows_per_decision':windows,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'mean_trail_distance_m':float(distance.mean()),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-listening-results.json','w') as f:json.dump({'mask_windows':len(masks),'results':out},f,indent=2)
