"""Synthetic grid bearings using live Seeed visibility masks, kept in memory."""
import json
from collections import Counter
import numpy as np
from measure_signal_freshness import collect
from validate_calibration import W,H,scene,inputs,train
from validate_pathway import norm
from validate_descending import DescendingPathway
from validate_trail_averaging import average

def select_masks(rows):
 warm,test=rows[:20],rows[20:];counts=Counter(k for row in warm for k in row['signals']);chosen=[]
 for typ in ('BLE','WIFI'):
  ranked=sorted((k for k in counts if k.startswith(typ+':')),key=lambda k:(-counts[k],k))[:6]
  if len(ranked)<6:raise RuntimeError('Not enough observed channels for this split')
  chosen.extend(ranked)
 masks=np.array([[k in row['signals'] for k in chosen] for row in test],dtype=bool)
 if len(masks)<16:raise RuntimeError('Not enough test windows')
 return masks

def sampling(points,src,phase,rng,availability,masks,count=8):
 # Start a contiguous, observed mask segment independently at each test point.
 starts=rng.integers(0,len(masks)-count+1,len(points)) if availability=='observed' else None
 scans=[]
 for t in range(count):
  x=inputs(points,src,phase,2.,rng,0.)
  mask=masks[starts+t] if availability=='observed' else rng.random((len(points),12))<.75
  x[:,:12]*=mask;x[:,27:39]*=mask;scans.append(x)
 return np.stack(scans)

def room(seed,availability,kind,window_count,masks):
 rng=np.random.default_rng(seed);src,phase=scene(seed);goal=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 candidates=rng.uniform([.3,.3],[W-.3,H-.3],(200,2));distance=np.linalg.norm(candidates[:,None,:]-train[None,:,:],axis=2).min(axis=1)
 starts=candidates[(distance>=.35)&(np.linalg.norm(candidates-goal,axis=1)>1)][:35]
 a=average(sampling(train,src,phase,np.random.default_rng(seed+53000),availability,masks))
 scan=sampling(starts,src,phase,np.random.default_rng(seed+95000),availability,masks)
 q=average(scan[:window_count]);labels=norm(goal-train);truth=norm(goal-starts);perm=np.roll(np.arange(len(starts)),1)
 if kind=='fly':
  net=DescendingPathway('flywire');mem=norm(net.transform(a));weights=np.linalg.solve(mem@mem.T+.05*np.eye(len(mem)),labels)
  pred=norm(norm(net.transform(q))@mem.T@weights);valid=np.count_nonzero(q[:,:12],axis=1)>=3
 else:
  shared=(q[:,None,:12]>0)&(a[None,:,:12]>0);number=shared.sum(axis=2)
  diff=np.sum(((q[:,None,:12]-a[None,:,:12])*shared)**2,axis=2)/np.maximum(number,1)
  diff=np.where(number>=3,diff,np.inf);ix=np.argsort(diff,axis=1)[:,:4];ok=np.isfinite(np.take_along_axis(diff,ix,axis=1))
  pred=norm((labels[ix]*ok[:,:,None]).sum(axis=1));valid=ok.any(axis=1)&(np.count_nonzero(q[:,:12],axis=1)>=3)
 valid &= np.linalg.norm(pred,axis=1)>1e-8
 paired=valid&valid[perm];c=(pred*truth).sum(axis=1);w=(pred[perm]*truth).sum(axis=1)
 return {'total':len(starts),'valid':int(valid.sum()),'paired':int(paired.sum()),'cosine_sum':float(c[paired].sum()),'wrong_cosine_sum':float(w[paired].sum())}

if __name__=='__main__':
 masks=select_masks(collect());results=[]
 for availability in ('observed','ideal'):
  for count in (1,8):
   for kind in ('fly','raw'):
    data=[room(seed,availability,kind,count,masks) for seed in range(12101,12111)]
    r={'availability':availability,'decision_windows':count,'controller':kind,'rooms':len(data),'per_room':data}
    for k in ('total','valid','paired','cosine_sum','wrong_cosine_sum'):r[k]=sum(x[k] for x in data)
    r['mean_cosine_paired']=r['cosine_sum']/max(r['paired'],1);r['mean_wrong_cosine_paired']=r['wrong_cosine_sum']/max(r['paired'],1)
    results.append(r);print(json.dumps({k:v for k,v in r.items() if k!='per_room'}),flush=True)
 with open('outputs/pherom-prototype/observed-availability-results.json','w') as f:json.dump({'results':results,'mask_windows':len(masks)},f,indent=2)
