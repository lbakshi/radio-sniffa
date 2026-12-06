"""Paired continuous scent-search tests with and without noise calibration."""
import json
import numpy as np
from validate_scent_casting import run
if __name__=='__main__':
 out=[]
 for kind in ('flywire','shuffled','raw'):
  for mode in ('none','calibrated'):
   for frozen in (False,True):
    rooms=[run(seed,kind,frozen,mode) for seed in range(15101,15121)]
    imp=np.array([x for r in rooms for x in r['improvement']]);turns=np.array([x for r in rooms for x in r['turns']])
    row={'kind':kind,'threshold':mode,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'median_turns':float(np.median(turns)),'rooms':rooms};out.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/casting-threshold-results.json','w') as f:json.dump(out,f,indent=2)
