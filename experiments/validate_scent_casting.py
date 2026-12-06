"""Synthetic continuous scent-change navigation with frozen-signal controls."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm
from validate_scent_probe import NETS
from validate_trail_averaging import average,observations

def similarity(query,memory,target,kind):
 if kind=='raw':
  seen=(query[:,:12]>0)&(memory[None,:12]>0);n=seen.sum(axis=1)
  score=-np.sum(((query[:,:12]-memory[None,:12])*seen)**2,axis=1)/np.maximum(n,1)
  return np.where(n>=3,score,np.nan)
 score=norm(NETS[kind].transform(query))@target
 return np.where(np.count_nonzero(query[:,:12],axis=1)>=3,score,np.nan)

def run(seed,kind,frozen,threshold='none'):
 rng=np.random.default_rng(seed);src,phase=scene(seed)
 goal=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 starts=rng.uniform([.5,.5],[W-.5,H-.5],(20,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 heading=rng.uniform(-np.pi,np.pi,len(starts));pos=starts.copy();travel=np.zeros(len(pos));turns=np.zeros(len(pos),int)
 memory=average(observations(goal.reshape(1,2),src,phase,seed+53000))[0]
 target=norm(NETS[kind].transform(memory.reshape(1,54)))[0] if kind!='raw' else None
 if threshold=='calibrated':
  calrng=np.random.default_rng(seed+66000);points=np.repeat(goal.reshape(1,2),32,axis=0)
  calibration=average(np.stack([inputs(points,src,phase,2.,calrng,.25) for _ in range(4)]))
  scores=similarity(calibration,memory,target,kind);changes=np.abs(np.diff(scores));changes=changes[np.isfinite(changes)]
  if len(changes)<8:raise RuntimeError('Insufficient calibration data')
  margin=float(np.quantile(changes,.75))
 elif threshold=='none':margin=0.
 else:raise ValueError('unknown threshold')
 sensor=np.random.default_rng(seed+195000);previous=np.full(len(pos),np.nan)
 for t in range(60):
  where=starts if frozen else pos
  query=average(np.stack([inputs(where,src,phase,2.,sensor,.25) for _ in range(4)]))
  score=similarity(query,memory,target,kind)
  worse=np.isfinite(previous)&np.isfinite(score)&(score<previous-margin)
  # Alternate left and right on each worsening event; no target position used.
  direction=np.where(turns%2==0,1.,-1.);heading=np.where(worse,heading+direction*np.pi/2,heading);turns+=worse
  previous=np.where(np.isfinite(score),score,previous)
  movement=.2*np.column_stack((np.cos(heading),np.sin(heading)));proposal=pos+movement
  # Perfect wall sensing and reflection are assumptions, not radio-derived.
  hit_x=(proposal[:,0]<0)|(proposal[:,0]>W);hit_y=(proposal[:,1]<0)|(proposal[:,1]>H)
  heading=np.where(hit_x,np.pi-heading,heading);heading=np.where(hit_y,-heading,heading)
  proposal=pos+.2*np.column_stack((np.cos(heading),np.sin(heading)));proposal=np.clip(proposal,[0,0],[W,H])
  travel+=np.linalg.norm(proposal-pos,axis=1);pos=proposal
 initial=np.linalg.norm(starts-goal,axis=1);final=np.linalg.norm(pos-goal,axis=1)
 return {'n':len(pos),'improvement':(initial-final).tolist(),'travel':travel.tolist(),'turns':turns.tolist(),'starts':starts.tolist(),'margin':margin}
if __name__=='__main__':
 output=[]
 for kind in ('flywire','shuffled','raw'):
  for frozen in (False,True):
   rooms=[run(seed,kind,frozen) for seed in range(14101,14121)]
   imp=np.array([x for r in rooms for x in r['improvement']]);travel=np.array([x for r in rooms for x in r['travel']]);turn=np.array([x for r in rooms for x in r['turns']])
   row={'kind':kind,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'median_travel_m':float(np.median(travel)),'median_turns':float(np.median(turn)),'rooms':rooms};output.append(row)
   print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/scent-casting-results.json','w') as f:json.dump(output,f,indent=2)
