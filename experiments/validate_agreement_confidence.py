"""Can repeated scan agreement flag misleading single-trail bearings?"""
import json
import sys
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm
from validate_descending import DescendingPathway
from validate_trail_averaging import observations,average

def room(seed):
 rng=np.random.default_rng(seed);src,phase=scene(seed)
 goal=rng.uniform([1,1],[W-1,H-1]);origin=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
 path=np.vstack((np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]))
 starts=rng.uniform([.3,.3],[W-.3,H-.3],(32,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 labels=norm(np.diff(path,axis=0));labels=np.vstack((labels,[0,0]));truth=norm(goal-starts)
 train=average(observations(path,src,phase,seed+53000)); scans=observations(starts,src,phase,seed+95000)
 net=DescendingPathway('flywire');x=norm(net.transform(train));coef=np.linalg.solve(x@x.T+.05*np.eye(len(x)),labels)
 collected={'fly':[],'raw':[]}
 for query in scans:
  enough=np.count_nonzero(query[:,:12],axis=1)>=3
  fly=norm(norm(net.transform(query))@x.T@coef)
  shared=(query[:,None,:12]>0)&(train[None,:,:12]>0);count=shared.sum(axis=2)
  d=np.sum(((query[:,None,:12]-train[None,:,:12])*shared)**2,axis=2)/np.maximum(count,1)
  d=np.where(count>=3,d,np.inf);idx=np.argsort(d,axis=1)[:,:4];ok=np.isfinite(np.take_along_axis(d,idx,axis=1));raw=norm((labels[idx]*ok[:,:,None]).sum(axis=1))
  for k,v in [('fly',fly),('raw',raw)]:
   v[~enough]=0;collected[k].append(v)
 result={}
 for k,arr in collected.items():
  arr=np.array(arr);valid=(np.linalg.norm(arr,axis=2)>.5);count=valid.sum(axis=0)
  mean=arr.sum(axis=0)/np.maximum(count[:,None],1);agreement=np.linalg.norm(mean,axis=1);bearing=norm(mean)
  cosine=(bearing*truth).sum(axis=1);eligible=count>=4
  result[k]=[]
  for t in (0,.9,.98,.995):
   accept=eligible&(agreement>=t);result[k].append({'threshold':t,'eligible':int(eligible.sum()),'accepted':int(accept.sum()),'toward':int(((cosine>0)&accept).sum()),'away':int(((cosine<-.5)&accept).sum()),'sum_cosine':float(cosine[accept].sum()),'sum_agreement':float(agreement[accept].sum())})
 return result
if __name__=='__main__':
 first=int(sys.argv[1]) if len(sys.argv)>1 else 5101
 rooms=[room(s) for s in range(first,first+20)];out={'first_seed':first,'rooms':rooms,'aggregate':{}}
 for kind in ('fly','raw'):
  out['aggregate'][kind]=[]
  for i in range(4):
   values=[r[kind][i] for r in rooms];d={'threshold':values[0]['threshold']}
   for key in ('eligible','accepted','toward','away','sum_cosine','sum_agreement'):d[key]=sum(x[key] for x in values)
   out['aggregate'][kind].append(d)
 print(json.dumps(out,indent=2))
