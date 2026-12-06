"""Goal recognition and sensor-triggered stopping in a synthetic stationary room.
Coordinates label calibration data and score outcomes only, not runtime decisions.
"""
import json
import numpy as np
from validate_calibration import scene, inputs, W, H
from validate_trail import route, starts, goal
from validate_pathway import Pathway, norm

def score(q,targets,kind):
 if kind=='raw':
  # Missing-aware overlap; strength at the input floor is treated as missing.
  obs=(q[:,None,:12]>0)&(targets[None,:,:12]>0);n=obs.sum(axis=2)
  d=np.sum(((q[:,None,:12]-targets[None,:,:12])*obs)**2,axis=2)*12/np.maximum(n,1)
  return np.mean(np.where(n>=3,np.exp(-12*d),0),axis=1)
 a=norm(q);b=norm(targets);return np.mean(a@b.T,axis=1)

def scan(position,src,phase,noise,missing,rng,net,kind,targets):
 values=[];valid=[]
 # Three samples at each position; one vote per sample avoids concatenating
 # target, negative and test sets into the same observation.
 for _ in range(3):
  r=inputs(position,src,phase,noise,rng,missing);valid.append(np.count_nonzero(r[:,:12],axis=1)>=3)
  values.append(np.where(valid[-1],score(net.transform(r),targets,kind),-np.inf))
 return np.median(values,axis=0),np.sum(valid,axis=0)>=2

def prepare(seed,kind,noise,missing):
 src,phase=scene(seed);rng=np.random.default_rng(seed+72000);net=Pathway(kind)
 target_raw=inputs(np.repeat(goal[None,:],6,axis=0),src,phase,noise,rng,missing);target_raw=target_raw[np.count_nonzero(target_raw[:,:12],axis=1)>=3]
 if len(target_raw)<3:return None
 target=net.transform(target_raw)
 neg=route[np.linalg.norm(route-goal,axis=1)>1.5];negative,valid=scan(neg,src,phase,noise,missing,rng,net,kind,target)
 if not np.any(valid):return None
 # The only threshold fitting uses the leader's labeled non-goal trail.
 threshold=float(np.quantile(negative[valid],.95))
 return src,phase,net,target,threshold

def evaluate(seed,kind,noise,missing):
 made=prepare(seed,kind,noise,missing)
 if made is None:raise RuntimeError('No valid calibration observations')
 src,phase,net,target,threshold=made;rng=np.random.default_rng(seed+73000)
 # Independent near and far positions within the simulated room.
 points_rng=np.random.default_rng(seed+74000);theta=points_rng.uniform(0,2*np.pi,40);radius=np.sqrt(points_rng.uniform(0,.6**2,40));near=goal+np.column_stack((np.cos(theta)*radius,np.sin(theta)*radius));near=np.clip(near,[0,0],[W,H]);far=[]
 while len(far)<120:
  q=points_rng.uniform([0,0],[W,H]);
  if np.linalg.norm(q-goal)>1.5:far.append(q)
 allpos=np.vstack((near,far));s,valid=scan(allpos,src,phase,noise,missing,rng,net,kind,target);pred=(s>threshold)&valid
 return int(pred[:len(near)].sum()),len(near),int(pred[len(near):].sum()),len(far),threshold

if __name__=='__main__':
 for noise,missing in [(0.,0.),(2.,.25)]:
  for kind in ('flywire','shuffled','raw'):
   res=[evaluate(seed,kind,noise,missing) for seed in range(701,711)];tp=sum(r[0] for r in res);near=sum(r[1] for r in res);fp=sum(r[2] for r in res);far=sum(r[3] for r in res)
   print(json.dumps({'mode':kind,'noise_db':noise,'missing_probability':missing,'near_detected':tp,'near_total':near,'false_alarms':fp,'far_total':far,'recall':round(tp/near,3),'false_alarm_rate':round(fp/far,3),'per_room':[[r[0],r[2]] for r in res]}),flush=True)
