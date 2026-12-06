"""Compare stored trail sequence with destination-only memory on paired starts."""
import json
import numpy as np
from validate_sequence_gradient import run
if __name__=='__main__':
 out=[]
 for kind in ('fly_kc','shuffle_kc','raw'):
  for mode in ('sequence','goal_only'):
   for frozen in (False,True):
    rooms=[run(s,kind,frozen,mode) for s in range(18101,18121)];v=np.array([x for r in rooms for x in r['improvement']]);near=[x for r in rooms for x in r['near']]
    row={'kind':kind,'mode':mode,'frozen':frozen,'n':len(v),'mean_improvement_m':float(v.mean()),'toward':int((v>0).sum()),'ever_near':sum(near),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-ablation-results.json','w') as f:json.dump(out,f,indent=2)
