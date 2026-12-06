"""End-to-end synthetic route imitation with a radio-triggered stop rule."""
import json
import numpy as np
from validate_calibration import scene,inputs,W,H
from validate_trail import route,starts,goal
from validate_pathway import norm
from validate_stop import prepare,scan

def run(seed,kind,noise,missing,confirmations=1):
 src,phase,net,target,threshold=prepare(seed,kind,noise,missing)
 train_rng=np.random.default_rng(seed+53000);rng=np.random.default_rng(seed+95000)
 train=inputs(route,src,phase,noise,train_rng,missing);X=norm(net.transform(train))
 desired=np.diff(route,axis=0);desired/=np.maximum(np.linalg.norm(desired,axis=1,keepdims=True),1e-9);desired=np.vstack((desired,[0.,0.]))
 coeff=np.linalg.solve(X@X.T+.05*np.eye(len(X)),desired)
 pos=starts.copy();active=np.ones(len(pos),bool);correct=np.zeros(len(pos),bool);false=np.zeros(len(pos),bool);near_seen=np.zeros(len(pos),bool);streak=np.zeros(len(pos),dtype=int)
 for step in range(180):
  if not np.any(active):break
  scent,valid=scan(pos,src,phase,noise,missing,rng,net,kind,target)
  candidate=active&valid&(scent>threshold);streak=np.where(candidate,streak+1,0);decision=active&(streak>=confirmations)
  # Coordinates are used here only to score the already-made stop decision.
  near=np.linalg.norm(pos-goal,axis=1)<.7
  correct|=decision&near;false|=decision&~near;active&=~decision;near_seen|=active&near
  reading=inputs(pos,src,phase,noise,rng,missing);enough=np.count_nonzero(reading[:,:12],axis=1)>=3
  neural=norm(net.transform(reading));v=(neural@X.T)@coeff;v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);v*=(enough&active)[:,None]
  pos=np.clip(pos+.14*v,[0,0],[W,H]);near_seen|=active&(np.linalg.norm(pos-goal,axis=1)<.7)
 return {'success':int(correct.sum()),'false_stop':int(false.sum()),'timeout':int(active.sum()),'passed_near_without_stop':int((near_seen&~correct).sum()),'trials':len(pos)}

if __name__=='__main__':
 for noise,missing in ((0.,0.),(2.,.25)):
  for kind in ('flywire','shuffled','raw'):
   for confirmations in (1,3):
    per=[run(seed,kind,noise,missing,confirmations) for seed in range(701,711)]
    out={'mode':kind,'noise_db':noise,'missing_probability':missing,'confirmations':confirmations}
    for k in ('success','false_stop','timeout','passed_near_without_stop','trials'):out[k]=sum(r[k] for r in per)
    out['per_room']=[[r['success'],r['false_stop'],r['timeout']] for r in per]
    print(json.dumps(out),flush=True)
