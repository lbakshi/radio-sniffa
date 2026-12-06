"""Compare trail follower with actual Seeed presence masks vs ideal availability."""
import json
import numpy as np
from measure_signal_freshness import collect
from validate_observed_availability import select_masks
from validate_sequence_gradient import run
if __name__=='__main__':
 masks=select_masks(collect());out=[]
 for kind in ('fly_kc','shuffle_kc','raw'):
  for availability in ('ideal','observed'):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,progress_mode='bounded',masks=masks if availability=='observed' else None) for s in range(22101,22121)]
    imp=np.array([v for r in rooms for v in r['improvement']]);err=np.array([v for r in rooms for v in r['mean_index_error']]);near=[v for r in rooms for v in r['near']]
    row={'kind':kind,'availability':availability,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'mean_index_error':float(err.mean()),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-availability-results.json','w') as f:json.dump({'mask_windows':len(masks),'results':out},f,indent=2)
