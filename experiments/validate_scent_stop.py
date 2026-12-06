"""Active scent probes with held-position, radio-only stop confirmations."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs,train
from validate_pathway import norm
from validate_scent_probe import NETS
from validate_trail_averaging import average,observations
from validate_correlated_gradient import ACTIONS

def score(sample,memory,kind):
 if kind=='raw':
  seen=(sample[:,:12]>0)&(memory[None,:12]>0);count=seen.sum(axis=1)
  v=-np.sum(((sample[:,:12]-memory[None,:12])*seen)**2,axis=1)/np.maximum(count,1)
 else:
  count=np.count_nonzero(sample[:,:12],axis=1)
  target=norm(NETS[kind].transform(memory.reshape(1,54)))[0]
  v=norm(NETS[kind].transform(sample))@target
 return np.where(count>=3,v,-np.inf)

def run(seed,kind,calibration_mode="trail95"):
 rng=np.random.default_rng(seed);src,phase=scene(seed)
 goal=rng.uniform([1,1],[W-1,H-1]);origin=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
 path=np.vstack((np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]));far=path[np.linalg.norm(path-goal,axis=1)>1.5]
 if calibration_mode=='gridmax':
  far=train[np.linalg.norm(train-goal,axis=1)>1.5]
 elif calibration_mode not in ('trail95','trailmax'):
  raise ValueError('unsupported calibration mode')
 starts=rng.uniform([.5,.5],[W-.5,H-.5],(20,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 memory=average(observations(goal.reshape(1,2),src,phase,seed+53000))[0]
 # Leader-labeled far points calibrate the threshold; goal data are disjoint.
 if len(far)<4:return {'calibrated':False,'correct':0,'false':0,'timeout':len(starts),'n':len(starts)}
 calibration=average(observations(far,src,phase,seed+54000,n=4))
 cutoff=float(np.quantile(score(calibration,memory,kind),.95 if calibration_mode=='trail95' else 1.))
 if not np.isfinite(cutoff):return {'calibrated':False,'correct':0,'false':0,'timeout':len(starts),'n':len(starts)}
 pos=starts.copy();active=np.ones(len(pos),bool);correct=np.zeros(len(pos),bool);false=np.zeros(len(pos),bool);streak=np.zeros(len(pos),int);srng=np.random.default_rng(seed+195000)
 for t in range(20):
  here=average(np.stack([inputs(pos,src,phase,2.,srng,.25) for _ in range(4)]))
  matches=score(here,memory,kind)>cutoff;streak=np.where(active&matches,streak+1,0)
  stop=active&(streak>=3);close=np.linalg.norm(pos-goal,axis=1)<.7
  correct|=stop&close;false|=stop&~close;active&=~stop
  # Hold at a potential match while gathering another independent observation.
  moving=active&(streak==0)
  probes=np.clip(pos[:,None,:]+ACTIONS[None,:,:]*.4,[0,0],[W,H])
  samples=average(np.stack([inputs(probes.reshape(-1,2),src,phase,2.,srng,.25) for _ in range(4)]))
  scores=score(samples,memory,kind).reshape(len(pos),4);valid=np.isfinite(scores).any(axis=1)
  nextpos=probes[np.arange(len(pos)),scores.argmax(axis=1)];pos=np.where((moving&valid)[:,None],nextpos,pos)
 return {'calibrated':True,'correct':int(correct.sum()),'false':int(false.sum()),'timeout':int(active.sum()),'n':len(pos)}
if __name__=='__main__':
 out=[]
 for k in ('flywire','shuffled','raw'):
  per=[run(seed,k) for seed in range(10101,10121)]
  entry={'kind':k,'rooms':len(per),'calibrated_rooms':sum(x['calibrated'] for x in per),'per_room':per}
  for key in ('correct','false','timeout','n'):entry[key]=sum(r[key] for r in per)
  assert entry['correct']+entry['false']+entry['timeout']==entry['n'];out.append(entry)
  print(json.dumps({k:v for k,v in entry.items() if k!='per_room'}),flush=True)
 with open('outputs/pherom-prototype/scent-stop-results.json','w') as f:json.dump(out,f,indent=2)
