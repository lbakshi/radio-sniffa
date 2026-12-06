"""Paired Kenyon, shuffled, and raw scent-gradient comparisons."""
import json
import numpy as np
from validate_scent_odometry import run
if __name__=='__main__':
 out=[]
 for first in (16101,17101):
  for kind in ('fly_kc','shuffle_kc','raw'):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen) for s in range(first,first+10)]
    v=np.array([x for r in rooms for x in r['improvement']]);row={'first_seed':first,'kind':kind,'frozen':frozen,'n':len(v),'mean_improvement_m':float(v.mean()),'toward':int((v>0).sum()),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/kc-odometry-results.json','w') as f:json.dump(out,f,indent=2)
