"""Active RF probes with temporally correlated noise; paired frozen-field control.

The simulated receiver moves out and back to four probes, then moves once toward
highest median RSSI. The controller receives target RSSI and displacement only.
The fixed-field control keeps sampling the starting location while motion is
simulated; source and observation noise sequence are paired with the active run.
"""
import json
import numpy as np
from validate_calibration import W,H,scene,signals

ACTIONS=np.array([[1.,0.],[0.,1.],[-1.,0.],[0.,-1.]])

def run(seed,rho,frozen):
 r=np.random.default_rng(seed);src,phase=scene(seed)
 goal=r.uniform([1.,1.],[W-1,H-1]);src[0]=goal
 starts=r.uniform([.5,.5],[W-.5,H-.5],(20,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 data=[]
 for index,start in enumerate(starts):
  rng=np.random.default_rng(seed*1000+index);pos=start.copy();latent=0.;length=0.;heard=0
  for step in range(20):
   scores=[];probes=np.clip(pos[None,:]+ACTIONS*.4,[0,0],[W,H])
   for probe in probes:
    length+=2*float(np.linalg.norm(probe-pos));samples=[]
    for _ in range(4):
     latent=rho*latent+np.sqrt(1-rho*rho)*rng.normal(0,2.)
     missing=rng.random()<.25
     # A frozen field is a negative control. The same temporal noise and
     # missing-sample draws are used as in the paired active run.
     actual=start if frozen else probe
     val=signals(actual.reshape(1,2),src,phase)[0,0]+latent
     if not missing:samples.append(val);heard+=1
    scores.append(float(np.median(samples)) if len(samples)>=2 else -np.inf)
   if np.isfinite(scores).any():
    nxt=probes[int(np.argmax(scores))];length+=float(np.linalg.norm(nxt-pos));pos=nxt.copy()
  initial=float(np.linalg.norm(start-goal));final=float(np.linalg.norm(pos-goal))
  data.append({'start':start.tolist(),'initial_m':initial,'final_m':final,'improvement_m':initial-final,'travel_m':length,'heard':heard})
 return data
if __name__=='__main__':
 out={'trials':[],'summary':[]}
 for rho in (0.,.9):
  for frozen in (False,True):
   per=[run(seed,rho,frozen) for seed in range(8101,8121)];flat=[x for room in per for x in room]
   out['trials'].append({'rho':rho,'frozen':frozen,'rooms':per})
   out['summary'].append({'rho':rho,'frozen':frozen,'n':len(flat),'mean_improvement_m':float(np.mean([x['improvement_m'] for x in flat])),
    'median_improvement_m':float(np.median([x['improvement_m'] for x in flat])),
    'toward':sum(x['improvement_m']>0 for x in flat),'median_travel_m':float(np.median([x['travel_m'] for x in flat])),
    'median_heard':float(np.median([x['heard'] for x in flat]))})
 print(json.dumps(out,indent=2))
