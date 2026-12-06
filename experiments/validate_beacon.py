"""Stationary, identified target-emitter stop cue with fly-wired steering.
This is synthetic: receiver knows the simulated emitter's stable channel index.
"""
import json
import numpy as np
from validate_calibration import scene,signals,inputs,W,H
from validate_trail import route,starts,goal
from validate_pathway import Pathway,norm
from validate_descending import DescendingPathway

def environment(seed):
 sources,phase=scene(seed);sources[0]=goal # only simulator knows true source position
 return sources,phase

def target_sample(positions,sources,phase,noise,missing,rng):
 # Direct target RSSI in dBm; zero/None is not used as a missing sentinel.
 value=signals(positions,sources,phase)[:,0]+rng.normal(0,noise,size=len(positions))
 if missing:value=np.where(rng.random(len(positions))<missing,np.nan,value)
 return value

def threshold_from_leader(sources,phase,noise,missing,rng):
 # Leader is assumed to label a near-destination point and a point about
 # 0.89 m before it. 12 samples at each are calibration data, not test data.
 p=np.vstack((np.repeat(route[-1][None,:],12,axis=0),np.repeat(route[-3][None,:],12,axis=0)))
 v=target_sample(p,sources,phase,noise,missing,rng);near=v[:12];far=v[12:];near=near[np.isfinite(near)];far=far[np.isfinite(far)]
 if len(near)<4 or len(far)<4:return None
 n=float(np.median(near));f=float(np.median(far))
 # If the observed direction is ambiguous, do not pretend it is calibrated.
 if n<=f+.35:return None
 return (n+f)/2

def run(seed,kind,noise,missing,confirmations=3):
 src,phase=environment(seed);cal_rng=np.random.default_rng(seed+80000);train_rng=np.random.default_rng(seed+53000);rng=np.random.default_rng(seed+95000)
 threshold=threshold_from_leader(src,phase,noise,missing,cal_rng);net=DescendingPathway('flywire' if kind=='descending' else 'shuffled') if kind in ('descending','shuffled_descending') else Pathway(kind)
 X=norm(net.transform(inputs(route,src,phase,noise,train_rng,missing)))
 labels=np.diff(route,axis=0);labels/=np.maximum(np.linalg.norm(labels,axis=1,keepdims=True),1e-9);labels=np.vstack((labels,[0.,0.]));coeff=np.linalg.solve(X@X.T+.05*np.eye(len(X)),labels)
 pos=starts.copy();active=np.ones(len(pos),bool);correct=np.zeros(len(pos),bool);false=np.zeros(len(pos),bool);near_seen=np.zeros(len(pos),bool);streak=np.zeros(len(pos),int)
 for t in range(180):
  if not np.any(active):break
  values=[];valid=[]
  for _ in range(3):
   one=target_sample(pos,src,phase,noise,missing,rng);valid.append(np.isfinite(one));values.append(one)
  valid=np.sum(valid,axis=0)>=2;values=np.array(values);v=np.sort(np.where(np.isnan(values),-np.inf,values),axis=0)[1];eligible=active&valid&(v>threshold) if threshold is not None else np.zeros(len(pos),bool)
  streak=np.where(eligible,streak+1,0);stop=active&(streak>=confirmations)
  close=np.linalg.norm(pos-goal,axis=1)<.7 # evaluation only
  correct|=stop&close;false|=stop&~close;active&=~stop;near_seen|=active&close
  obs=inputs(pos,src,phase,noise,rng,missing);enough=np.count_nonzero(obs[:,:12],axis=1)>=3
  features=norm(net.transform(obs));u=(features@X.T)@coeff;u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-9);u*=(active&enough)[:,None]
  pos=np.clip(pos+.14*u,[0,0],[W,H]);near_seen|=active&(np.linalg.norm(pos-goal,axis=1)<.7)
 return {'success':int(correct.sum()),'false_stop':int(false.sum()),'timeout':int(active.sum()),'passed_near_without_stop':int((near_seen&~correct).sum()),'trials':len(pos),'calibration_ok':threshold is not None}
if __name__=='__main__':
 for noise,missing in ((0.,0.),(2.,.25)):
  for kind in ('flywire','shuffled','raw'):
   for confirmations in (1,3):
    per=[run(seed,kind,noise,missing,confirmations) for seed in range(801,811)];out={'mode':kind,'noise_db':noise,'missing_probability':missing,'confirmations':confirmations}
    for k in ('success','false_stop','timeout','passed_near_without_stop','trials'):out[k]=sum(r[k] for r in per)
    out['calibrated_rooms']=sum(r['calibration_ok'] for r in per);out['per_room']=[[r['success'],r['false_stop'],r['timeout']] for r in per]
    print(json.dumps(out),flush=True)
