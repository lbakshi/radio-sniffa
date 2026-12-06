"""Compare unconstrained and rate-limited scent-sequence matching."""
import json
import numpy as np
from validate_sequence_gradient import run
if __name__=='__main__':
 out=[]
 for kind in ('fly_kc','shuffle_kc','raw'):
  for mode in ('free','bounded'):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,'sequence',mode) for s in range(19101,19121)]
    imp=np.array([v for r in rooms for v in r['improvement']]);err=np.array([v for r in rooms for v in r['mean_index_error']]);dist=np.array([v for r in rooms for v in r['mean_trail_distance']]);near=[v for r in rooms for v in r['near']]
    row={'kind':kind,'mode':mode,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'mean_index_error':float(err.mean()),'mean_trail_distance_m':float(dist.mean()),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-tracking-results.json','w') as f:json.dump(out,f,indent=2)
