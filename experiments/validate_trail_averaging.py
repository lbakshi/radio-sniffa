"""Do repeated synthetic scans improve a learned single-trail bearing?"""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm
from validate_descending import DescendingPathway

def observations(points,src,phase,seed,n=8):
 rng=np.random.default_rng(seed)
 return np.stack([inputs(points,src,phase,2.,rng,.25) for _ in range(n)])
def average(s):
 present=s[:,:,:12]>0;counts=present.sum(axis=0);out=np.zeros((s.shape[1],54))
 out[:,:12]=s[:,:,:12].sum(axis=0)/np.maximum(counts,1)
 out[:,27:39]=s[:,:,27:39].sum(axis=0)/np.maximum(counts,1)
 return out

def run(seed):
 rng=np.random.default_rng(seed);src,phase=scene(seed)
 goal=rng.uniform([1,1],[W-1,H-1]); origin=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
 path=np.vstack((np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]))
 starts=rng.uniform([.3,.3],[W-.3,H-.3],(32,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 truth=norm(goal-starts);labels=norm(np.diff(path,axis=0));labels=np.vstack((labels,[0,0]));perm=np.roll(np.arange(len(starts)),1)
 tr=observations(path,src,phase,seed+53000);te=observations(starts,src,phase,seed+95000)
 net=DescendingPathway('flywire');result={}
 # Both models see the same data in each condition; n=1 uses first scan of n=8.
 for n in (1,8):
  train=average(tr[:n]);query=average(te[:n]);eligible=(np.count_nonzero(query[:,:12],axis=1)>=3);eligible &= eligible[perm]
  x=norm(net.transform(train));q=norm(net.transform(query));coef=np.linalg.solve(x@x.T+.05*np.eye(len(x)),labels)
  fly=norm(q@x.T@coef)
  shared=(query[:,None,:12]>0)&(train[None,:,:12]>0);count=shared.sum(axis=2)
  dist=np.sum(((query[:,None,:12]-train[None,:,:12])*shared)**2,axis=2)/np.maximum(count,1)
  dist=np.where(count>=3,dist,np.inf);idx=np.argsort(dist,axis=1)[:,:4];weights=np.isfinite(np.take_along_axis(dist,idx,axis=1));raw=norm((labels[idx]*weights[:,:,None]).sum(axis=1))
  for kind,v in [('fly',fly),('raw',raw)]:
   for name,cmd in [('actual',v),('wrong',v[perm])]:
    result[f'{n}_{kind}_{name}']=float((cmd*truth).sum(axis=1)[eligible].mean())
  result[f'{n}_n']=int(eligible.sum())
 return result

if __name__=='__main__':
 rooms=[run(seed) for seed in range(4101,4121)]
 output={'room_count':len(rooms),'rooms':rooms,'means':{}}
 for n in (1,8):
  total=sum(r[f'{n}_n'] for r in rooms);output['means'][f'{n}_n']=total
  for kind in ('fly','raw'):
   for name in ('actual','wrong'):
    k=f'{n}_{kind}_{name}';output['means'][k]=sum(r[k]*r[f'{n}_n'] for r in rooms)/total
 print(json.dumps(output,indent=2))
