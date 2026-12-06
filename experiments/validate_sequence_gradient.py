"""Synthetic leader trail recognition and odometry-based scent gradient."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs,signals
from validate_pathway import norm,actual,control
from validate_live_repeatability import kc_codes
from validate_trail_averaging import average,observations

def encode(x,kind):
 if kind=='raw':return x
 matrix=(actual if kind=='fly_kc' else control)[0]
 return norm(kc_codes(x,matrix))

def scores(q,targets,kind):
 # Broadcasting: q and targets share the final feature dimension.
 if kind=='raw':
  seen=(q[...,:12]>0)&(targets[...,:12]>0);n=seen.sum(axis=-1)
  d=np.sum(((q[...,:12]-targets[...,:12])*seen)**2,axis=-1)/np.maximum(n,1)
  return np.where(n>=3,-d,np.nan)
 return np.sum(q*targets,axis=-1)

def partitioned_inputs(x,src,phase,noise,rng,missing=0):
 # Two stationary radio attenuators, not physical collision geometry.
 crossing_x=(x[:,None,0]<W/2)!=(src[None,:,0]<W/2)
 crossing_y=(x[:,None,1]<H/2)!=(src[None,:,1]<H/2)
 value=signals(x,src,phase)-6.*crossing_x-4.*crossing_y+rng.normal(0,noise,size=(len(x),12))
 a=np.zeros((len(x),54));a[:,:12]=np.clip((value+90)/35,0,1);a[:,27:39]=np.clip((value+70)/20,0,1)
 if missing:
  mask=rng.random((len(x),12))<missing;a[:,:12][mask]=0;a[:,27:39][mask]=0
 return a

def radio_blocks(points,src,phase,rng,count,sensor_fn,masks=None):
 if masks is None:return np.stack([sensor_fn(points,src,phase,2.,rng,.25) for _ in range(count)])
 if len(masks)<count:raise ValueError('not enough measured mask windows')
 offsets=rng.integers(0,len(masks)-count+1,len(points));out=[]
 for i in range(count):
  x=sensor_fn(points,src,phase,2.,rng,0.);present=masks[offsets+i]
  x[:,:12]*=present;x[:,27:39]*=present;out.append(x)
 return np.stack(out)

def run(seed,kind,frozen,target_mode="sequence",progress_mode="free",track_index=None,field='standard',masks=None,listen_windows=4,listen_strategy='block',step_m=.2):
 if listen_windows<1:raise ValueError('listen_windows must be positive')
 if not 0<step_m<=.2:raise ValueError('unsupported movement step')
 if listen_strategy not in ('block','rolling'):raise ValueError('unknown listening strategy')
 rng=np.random.default_rng(seed);src,phase=scene(seed);goal=rng.uniform([1,1],[W-1,H-1]);origin=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
 path=np.vstack((np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]))
 starts=rng.uniform([.5,.5],[W-.5,H-.5],(20,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 heading=rng.uniform(-np.pi,np.pi,len(starts));initial_heading=heading.copy();pos=starts.copy();progress=np.zeros(len(pos),int);travel=np.zeros(len(pos));near=np.zeros(len(pos),bool)
 if track_index is not None and not 0<=track_index<len(starts):raise ValueError('invalid start index')
 trace=[starts[track_index].tolist()] if track_index is not None else None;progress_trace=[]
 sensor_fn={'standard':inputs,'partitioned':partitioned_inputs}.get(field)
 if sensor_fn is None:raise ValueError('unknown radio field')
 teachrng=np.random.default_rng(seed+53000)
 taught=average(radio_blocks(path,src,phase,teachrng,8,sensor_fn,masks));memory=encode(taught,kind)
 sensor=np.random.default_rng(seed+195000);positions=[];history=[];valid_history=[];first_progress=None;index_error=np.zeros(len(pos));trail_distance=np.zeros(len(pos));belief=np.full((len(pos),len(path)),1./len(path))
 rolling=[];offsets=None
 if listen_strategy=='rolling':
  if masks is not None:
   if len(masks)<listen_windows+60:raise ValueError('not enough contiguous mask windows')
   offsets=sensor.integers(0,len(masks)-listen_windows-60+1,len(pos))
  for j in range(listen_windows):
   sample=sensor_fn(starts,src,phase,2.,sensor,0. if masks is not None else .25)
   if masks is not None:
    present=masks[offsets+j];sample[:,:12]*=present;sample[:,27:39]*=present
   rolling.append(sample)
 for t in range(60):
  if listen_strategy=='rolling':
   where=starts if frozen else pos;sample=sensor_fn(where,src,phase,2.,sensor,0. if masks is not None else .25)
   if masks is not None:
    present=masks[offsets+listen_windows+t];sample[:,:12]*=present;sample[:,27:39]*=present
   rolling.pop(0);rolling.append(sample);query=average(np.stack(rolling))
  else:query=average(radio_blocks(starts if frozen else pos,src,phase,sensor,listen_windows,sensor_fn,masks))
  q=encode(query,kind)
  valid=np.count_nonzero(query[:,:12],axis=1)>=3
  match=scores(q[:,None,:],memory[None,:,:],kind);match=np.where(valid[:,None]&np.isfinite(match),match,-np.inf)
  any_match=np.isfinite(match).any(axis=1);best=np.argmax(match,axis=1)
  if progress_mode=='free':progress=np.where(any_match,np.maximum(progress,best),progress)
  elif progress_mode=='bounded':
   proposed=best if t==0 else progress+np.clip(best-progress,-1,1)
   progress=np.where(any_match,proposed,progress)
  elif progress_mode=='belief':
   # Engineered HMM-style update: stay .6, adjacent .2 each; edge mass stays.
   prior=.6*belief;prior[:,1:]+=.2*belief[:,:-1];prior[:,:-1]+=.2*belief[:,1:]
   prior[:,0]+=.2*belief[:,0];prior[:,-1]+=.2*belief[:,-1]
   peak=np.max(match,axis=1);peak=np.where(any_match,peak,0.)
   beta=300. if kind=='raw' else 8.
   likelihood=np.exp(np.clip((match-peak[:,None])*beta,-60.,0.))
   likelihood=np.where(any_match[:,None],likelihood,1.)
   belief=prior*likelihood;belief/=np.maximum(belief.sum(axis=1,keepdims=True),1e-300)
   progress=np.argmax(belief,axis=1)
  else:raise ValueError('unknown progress mode')
  if t==0:first_progress=progress.copy()
  if trace is not None:progress_trace.append(int(progress[track_index]))
  # Evaluation only: the controller does not receive these distances or indices.
  distances=np.linalg.norm(pos[:,None,:]-path[None,:,:],axis=2);nearest=np.argmin(distances,axis=1)
  index_error+=np.abs(progress-nearest);trail_distance+=distances.min(axis=1)
  if target_mode=='sequence':chosen=memory[np.minimum(progress+2,len(path)-1)]
  elif target_mode=='goal_only':chosen=np.broadcast_to(memory[-1],(len(pos),memory.shape[-1]))
  else:raise ValueError('unknown target mode')
  positions.append(pos.copy());history.append(q.copy());valid_history.append(valid.copy())
  if len(positions)>12:positions.pop(0);history.pop(0);valid_history.pop(0)
  if t<8:heading=initial_heading+(t//2)*np.pi/2
  else:
   p=np.stack(positions);h=np.stack(history);valid=np.stack(valid_history)
   values=scores(h,chosen[None,:,:],kind);valid &= np.isfinite(values);count=np.maximum(valid.sum(axis=0),1)
   center=(p*valid[:,:,None]).sum(axis=0)/count[:,None];mean=np.where(valid,values,0).sum(axis=0)/count
   X=(p-center[None,:,:])*valid[:,:,None];z=np.where(valid,values-mean[None,:],0);z=z/np.maximum(np.sqrt(np.sum(z*z,axis=0)/count),1e-9)[None,:]
   A=np.einsum('tni,tnj->nij',X,X)+.1*np.eye(2)[None,:,:];b=np.einsum('tni,tn->ni',X,z);g=np.linalg.solve(A,b[...,None])[...,0]
   heading=np.where(valid.sum(axis=0)>=4,np.arctan2(g[:,1],g[:,0])+((1 if t%2 else -1)*np.pi/6),heading)
  proposal=pos+step_m*np.column_stack((np.cos(heading),np.sin(heading)));hitx=(proposal[:,0]<0)|(proposal[:,0]>W);hity=(proposal[:,1]<0)|(proposal[:,1]>H)
  heading=np.where(hitx,np.pi-heading,heading);heading=np.where(hity,-heading,heading)
  proposal=np.clip(pos+step_m*np.column_stack((np.cos(heading),np.sin(heading))),[0,0],[W,H]);travel+=np.linalg.norm(proposal-pos,axis=1);pos=proposal;near |= np.linalg.norm(pos-goal,axis=1)<.7
  if trace is not None:trace.append(pos[track_index].tolist())
 initial=np.linalg.norm(starts-goal,axis=1);final=np.linalg.norm(pos-goal,axis=1)
 result={'n':len(pos),'improvement':(initial-final).tolist(),'travel':travel.tolist(),'near':near.tolist(),'progress':progress.tolist(),'first_progress':first_progress.tolist(),'mean_index_error':(index_error/60).tolist(),'mean_trail_distance':(trail_distance/60).tolist(),'starts':starts.tolist()}
 if trace is not None:result.update({'trace':trace,'progress_trace':progress_trace,'goal':goal.tolist(),'sources':src.tolist(),'leader':path.tolist()})
 return result
if __name__=='__main__':
 out=[]
 for kind in ('fly_kc','shuffle_kc','raw'):
  for frozen in (False,True):
   rooms=[run(s,kind,frozen) for s in range(18101,18121)];imp=np.array([v for r in rooms for v in r['improvement']]);near=[v for r in rooms for v in r['near']]
   row={'kind':kind,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'ever_near':sum(near),'rooms':rooms};out.append(row)
   print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/sequence-gradient-results.json','w') as f:json.dump(out,f,indent=2)
