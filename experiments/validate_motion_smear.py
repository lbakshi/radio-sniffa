"""Synthetic moving receiver plus real visibility masks; no saved device identifiers."""
import json
import numpy as np
from measure_signal_freshness import collect
from validate_observed_availability import select_masks,sampling
from validate_calibration import W,H,scene,inputs,train
from validate_pathway import norm
from validate_descending import DescendingPathway
from validate_trail_averaging import average

def moving_scans(points,vel,src,phase,rng,masks,delay):
 start=rng.integers(0,len(masks)-7,len(points));frames=[]
 for i in range(8):
  age=(7-i)*.2
  # Clip at room boundaries; position is the end of the listening block.
  ble=np.clip(points-vel*age,[0,0],[W,H]);wifi=np.clip(points-vel*(age+delay),[0,0],[W,H])
  x=inputs(ble,src,phase,2.,rng,0.);w=inputs(wifi,src,phase,2.,rng,0.)
  x[:,6:12]=w[:,6:12];x[:,33:39]=w[:,33:39]
  mask=masks[start+i];x[:,:12]*=mask;x[:,27:39]*=mask;frames.append(x)
 return average(np.stack(frames))

def run(seed,mode,kind,masks):
 rng=np.random.default_rng(seed);src,phase=scene(seed);goal=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 candidates=rng.uniform([.3,.3],[W-.3,H-.3],(200,2));d=np.linalg.norm(candidates[:,None,:]-train[None,:,:],axis=2).min(axis=1)
 points=candidates[(d>=.35)&(np.linalg.norm(candidates-goal,axis=1)>1)][:35]
 angles=rng.uniform(0,2*np.pi,len(points));vel=np.column_stack((np.cos(angles),np.sin(angles)))*(.0 if mode=='stationary' else .5)
 a=average(sampling(train,src,phase,np.random.default_rng(seed+53000),'observed',masks))
 q=moving_scans(points,vel,src,phase,np.random.default_rng(seed+95000),masks,.8 if mode=='moving_delayed' else 0.)
 labels=norm(goal-train);truth=norm(goal-points);perm=np.roll(np.arange(len(points)),1)
 if kind=='fly':
  net=DescendingPathway('flywire');mem=norm(net.transform(a));weight=np.linalg.solve(mem@mem.T+.05*np.eye(len(mem)),labels)
  pred=norm(norm(net.transform(q))@mem.T@weight);valid=np.count_nonzero(q[:,:12],axis=1)>=3
 else:
  common=(q[:,None,:12]>0)&(a[None,:,:12]>0);n=common.sum(axis=2)
  d=np.sum(((q[:,None,:12]-a[None,:,:12])*common)**2,axis=2)/np.maximum(n,1);d=np.where(n>=3,d,np.inf)
  ix=np.argsort(d,axis=1)[:,:4];good=np.isfinite(np.take_along_axis(d,ix,axis=1));pred=norm((labels[ix]*good[:,:,None]).sum(axis=1));valid=good.any(axis=1)&(np.count_nonzero(q[:,:12],axis=1)>=3)
 valid &= np.linalg.norm(pred,axis=1)>1e-8;paired=valid&valid[perm]
 return {'n':len(points),'valid':int(valid.sum()),'paired':int(paired.sum()),'sum_actual':float((pred*truth).sum(axis=1)[paired].sum()),'sum_wrong':float((pred[perm]*truth).sum(axis=1)[paired].sum())}
if __name__=='__main__':
 masks=select_masks(collect());out=[]
 for mode in ('stationary','moving','moving_delayed'):
  for kind in ('fly','raw'):
   rooms=[run(seed,mode,kind,masks) for seed in range(13101,13111)]
   row={'mode':mode,'kind':kind,'rooms':rooms}
   for k in ('n','valid','paired','sum_actual','sum_wrong'):row[k]=sum(r[k] for r in rooms)
   row['mean_actual']=row['sum_actual']/max(row['paired'],1);row['mean_wrong']=row['sum_wrong']/max(row['paired'],1)
   out.append(row);print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/motion-smear-results.json','w') as f:json.dump({'results':out,'mask_windows':len(masks)},f,indent=2)
