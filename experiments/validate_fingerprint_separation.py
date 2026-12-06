"""Within-location versus between-location variation for synthetic RF and circuit."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm
from validate_descending import DescendingPathway

def run(seed):
 rng=np.random.default_rng(seed);src,phase=scene(seed)
 loc=rng.uniform([.3,.3],[W-.3,H-.3],(24,2)); repeated=np.repeat(loc,2,axis=0)
 readings=inputs(repeated,src,phase,2.,np.random.default_rng(seed+110000),.25)
 neural=norm(DescendingPathway('flywire').transform(readings))
 # Average both raw radio views over samples where both report a channel.
 raw=readings[:,:12];same=[];different=[];nsame=[];ndifferent=[]
 for i in range(24):
  for j in range(24):
   a,b=raw[2*i],raw[2*j+1];mask=(a>0)&(b>0)
   if mask.sum()<3:continue
   err=float(np.mean((a[mask]-b[mask])**2))
   cosine=float(neural[2*i]@neural[2*j+1])
   (same if i==j else different).append(err)
   (nsame if i==j else ndifferent).append(cosine)
 return {'raw_same_error':float(np.mean(same)),'raw_different_error':float(np.mean(different)),
  'circuit_same_cosine':float(np.mean(nsame)),'circuit_different_cosine':float(np.mean(ndifferent)),
  'same_pairs':len(same),'different_pairs':len(different)}
if __name__=='__main__':
 rooms=[run(i) for i in range(3101,3121)]
 print(json.dumps({'rooms':rooms,'mean':{k:float(np.mean([r[k] for r in rooms])) for k in rooms[0]}},indent=2))
