"""Paired synthetic trail tests with and without radio-attenuating partitions."""
import json
import numpy as np
from validate_sequence_gradient import run
if __name__=='__main__':
 out=[]
 for kind in ('fly_kc','shuffle_kc','raw'):
  for field in ('standard','partitioned'):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,progress_mode='bounded',field=field) for s in range(21101,21121)]
    imp=np.array([v for r in rooms for v in r['improvement']]);dist=np.array([v for r in rooms for v in r['mean_trail_distance']]);near=[v for r in rooms for v in r['near']]
    row={'kind':kind,'field':field,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'mean_trail_distance_m':float(dist.mean()),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-partition-results.json','w') as f:json.dump(out,f,indent=2)
