"""Destination fingerprint as synthetic scent; active probes and frozen control."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm
from validate_descending import DescendingPathway
from validate_trail_averaging import average,observations
from validate_correlated_gradient import ACTIONS

NETS={k:DescendingPathway(k) for k in ('flywire','shuffled')}
def run(seed,kind,frozen):
 rng=np.random.default_rng(seed);src,phase=scene(seed)
 goal=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 starts=rng.uniform([.5,.5],[W-.5,H-.5],(20,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 # Leader supplies a noisy destination fingerprint, but no source identity.
 memory=average(observations(goal.reshape(1,2),src,phase,seed+53000))[0]
 if kind!='raw': target=norm(NETS[kind].transform(memory.reshape(1,54)))[0]
 pos=starts.copy();travel=np.zeros(len(pos));srng=np.random.default_rng(seed+195000)
 for step in range(20):
  probes=np.clip(pos[:,None,:]+ACTIONS[None,:,:]*.4,[0,0],[W,H]);travel+=2*np.linalg.norm(probes-pos[:,None,:],axis=2).sum(axis=1)
  sensed=np.broadcast_to(starts[:,None,:],probes.shape) if frozen else probes
  sample=average(np.stack([inputs(sensed.reshape(-1,2),src,phase,2.,srng,.25) for _ in range(4)]))
  if kind=='raw':
   seen=(sample[:,:12]>0)&(memory[None,:12]>0);counts=seen.sum(axis=1)
   score=-np.sum(((sample[:,:12]-memory[None,:12])*seen)**2,axis=1)/np.maximum(counts,1)
   score=np.where(counts>=3,score,-np.inf)
  else:
   score=norm(NETS[kind].transform(sample))@target
   score=np.where(np.count_nonzero(sample[:,:12],axis=1)>=3,score,-np.inf)
  score=score.reshape(len(pos),4);valid=np.isfinite(score).any(axis=1)
  chosen=probes[np.arange(len(pos)),np.argmax(score,axis=1)];chosen=np.where(valid[:,None],chosen,pos)
  travel+=np.linalg.norm(chosen-pos,axis=1);pos=chosen
 initial=np.linalg.norm(starts-goal,axis=1);final=np.linalg.norm(pos-goal,axis=1)
 return {'n':len(pos),'improvement':(initial-final).tolist(),'travel':travel.tolist(),'starts':starts.tolist()}
if __name__=='__main__':
 all=[]
 for kind in ('flywire','shuffled','raw'):
  for frozen in (False,True):
   rooms=[run(i,kind,frozen) for i in range(9101,9111)]
   imp=np.array([v for r in rooms for v in r['improvement']]);travel=np.array([v for r in rooms for v in r['travel']])
   row={'kind':kind,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'median_travel_m':float(np.median(travel)),'rooms':rooms};all.append(row)
   print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/scent-probe-results.json','w') as f:json.dump(all,f,indent=2)
