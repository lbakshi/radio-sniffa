"""A paired synthetic test of radio encodings and three-scan integration.
Both motion and stopping see the same three physical observations per decision.
"""
import json,sys
import numpy as np
from validate_calibration import signals,W,H
from validate_trail import route,starts,goal
from validate_beacon import environment,threshold_from_leader
from validate_descending import DescendingPathway
from validate_pathway import Pathway,norm

KINDS=('descending','shuffled_descending','raw')
ENCODINGS=('contrast_single','wide_single','contrast_three','wide_three')

def samples(pos,src,phase,noise,missing,rng):
 base=signals(pos,src,phase);v=base[None,:,:]+rng.normal(0,noise,(3,len(pos),12));
 if missing:v=np.where(rng.random(v.shape)<missing,np.nan,v)
 return v

def encode(v,method):
 present=np.isfinite(v);count=present.sum(axis=0)
 if method.endswith('single'):
  measurement=v[-1];availability=present[-1].astype(float);valid=present[-1]
 else:
  ordered=np.sort(np.where(present,v,np.inf),axis=0);measurement=np.where(count==3,ordered[1],np.where(count==2,(ordered[0]+ordered[1])/2,ordered[0]));valid=count>0;availability=count/3.
 measurement=np.where(valid,measurement,-100.);out=np.zeros((v.shape[1],54))
 if method.startswith('wide'):
  out[:,:12]=np.where(valid,np.clip((measurement+100)/75,0,1),0);out[:,27:39]=availability
 else:
  out[:,:12]=np.where(valid,np.clip((measurement+90)/35,0,1),0);out[:,27:39]=np.where(valid,np.clip((measurement+70)/20,0,1),0)
 return out

def target_reading(v):
 present=np.isfinite(v[:,:,0]);valid=present.sum(axis=0)>=2;ordered=np.sort(np.where(present,v[:,:,0],-np.inf),axis=0)
 return ordered[1],valid

def run(seed,kind,encoding,noise=2.,missing=.25):
 src,phase=environment(seed);cal=np.random.default_rng(seed+80000);train=np.random.default_rng(seed+53000);rng=np.random.default_rng(seed+95000)
 threshold=threshold_from_leader(src,phase,noise,missing,cal);network=DescendingPathway('flywire' if kind=='descending' else 'shuffled') if kind!='raw' else Pathway('raw')
 X=norm(network.transform(encode(samples(route,src,phase,noise,missing,train),encoding)))
 label=np.diff(route,axis=0);label/=np.maximum(np.linalg.norm(label,axis=1,keepdims=True),1e-9);label=np.vstack((label,[0.,0.]));coef=np.linalg.solve(X@X.T+.05*np.eye(len(X)),label)
 pos=starts.copy();active=np.ones(len(pos),bool);correct=np.zeros(len(pos),bool);false=np.zeros(len(pos),bool);near_seen=np.zeros(len(pos),bool);streak=np.zeros(len(pos),int);waiting=np.zeros(len(pos),int)
 for t in range(180):
  if not np.any(active):break
  raw=samples(pos,src,phase,noise,missing,rng);beacon,valid=target_reading(raw);candidate=active&valid&(beacon>threshold) if threshold is not None else np.zeros(len(pos),bool);streak=np.where(candidate,streak+1,0);stop=active&(streak>=3)
  close=np.linalg.norm(pos-goal,axis=1)<.7 # evaluation only
  correct|=stop&close;false|=stop&~close;active&=~stop;near_seen|=active&close
  obs=encode(raw,encoding);enough=np.count_nonzero(obs[:,:12],axis=1)>=3;waiting+=active&~enough
  z=norm(network.transform(obs));u=(z@X.T)@coef;u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-9);u*=(active&enough)[:,None];pos=np.clip(pos+.14*u,[0,0],[W,H]);near_seen|=active&(np.linalg.norm(pos-goal,axis=1)<.7)
 return {'success':int(correct.sum()),'false_stop':int(false.sum()),'timeout':int(active.sum()),'passed_near_without_stop':int((near_seen&~correct).sum()),'no_signal_steps':int(waiting.sum()),'trials':len(pos),'calibration_ok':threshold is not None}
if __name__=='__main__':
 first,last=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)==3 else (1301,1311)
 for kind in KINDS:
  for encoding in ENCODINGS:
   per=[run(seed,kind,encoding) for seed in range(first,last)];out={'mode':kind,'encoding':encoding,'noise_db':2.,'missing_probability':.25,'scans_per_decision':3,'confirmations':3,'room_seeds':[first,last-1]}
   for k in ('success','false_stop','timeout','passed_near_without_stop','no_signal_steps','trials'):out[k]=sum(r[k] for r in per)
   out['calibrated_rooms']=sum(r['calibration_ok'] for r in per);out['per_room']=[[r['success'],r['false_stop'],r['timeout']] for r in per];print(json.dumps(out),flush=True)
