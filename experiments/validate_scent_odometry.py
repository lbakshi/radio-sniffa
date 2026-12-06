"""Local regression of radio-scent change against own simulated movement."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm,actual,control
from validate_live_repeatability import kc_codes
from validate_scent_probe import NETS
from validate_scent_casting import similarity
from validate_trail_averaging import average,observations

def run(seed,kind,frozen,track_index=None):
 rng=np.random.default_rng(seed);src,phase=scene(seed);goal=rng.uniform([1,1],[W-1,H-1]);src[0]=goal
 starts=rng.uniform([.5,.5],[W-.5,H-.5],(20,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
 initial_angle=rng.uniform(-np.pi,np.pi,len(starts));heading=initial_angle.copy();pos=starts.copy();distance=np.zeros(len(pos))
 memory=average(observations(goal.reshape(1,2),src,phase,seed+53000))[0]
 if kind in ('fly_kc','shuffle_kc'):
  matrix=(actual if kind=='fly_kc' else control)[0];target=norm(kc_codes(memory.reshape(1,54),matrix))[0]
 else:target=norm(NETS[kind].transform(memory.reshape(1,54)))[0] if kind!='raw' else None
 if track_index is not None and not 0<=track_index<len(starts):raise ValueError('invalid start index')
 trace=[starts[track_index].tolist()] if track_index is not None else None;tracked_scores=[]
 sensor=np.random.default_rng(seed+195000);positions=[];scores=[]
 for t in range(60):
  query=average(np.stack([inputs(starts if frozen else pos,src,phase,2.,sensor,.25) for _ in range(4)]))
  if kind in ('fly_kc','shuffle_kc'):
   score=norm(kc_codes(query,matrix))@target;score=np.where(np.count_nonzero(query[:,:12],axis=1)>=3,score,np.nan)
  else:score=similarity(query,memory,target,kind)
  if track_index is not None:tracked_scores.append(float(score[track_index]) if np.isfinite(score[track_index]) else None)
  # Samples with too few channels are skipped from the local estimate.
  positions.append(pos.copy());scores.append(score.copy())
  if len(positions)>12:positions.pop(0);scores.pop(0)
  if t<8:heading=initial_angle+(t//2)*np.pi/2
  else:
   p=np.stack(positions);s=np.stack(scores);valid=np.isfinite(s);count=np.maximum(valid.sum(axis=0),1)
   center=(p*valid[:,:,None]).sum(axis=0)/count[:,None];mean=np.where(valid,s,0).sum(axis=0)/count
   X=(p-center[None,:,:])*valid[:,:,None];z=np.where(valid,s-mean[None,:],0)
   z=z/np.maximum(np.sqrt(np.sum(z*z,axis=0)/count),1e-9)[None,:]
   A=np.einsum('tni,tnj->nij',X,X)+.1*np.eye(2)[None,:,:];b=np.einsum('tni,tn->ni',X,z)
   g=np.linalg.solve(A,b[...,None])[...,0];has=valid.sum(axis=0)>=4
   direction=np.arctan2(g[:,1],g[:,0])+((1 if t%2 else -1)*np.pi/6)
   heading=np.where(has,direction,heading)
  proposal=pos+.2*np.column_stack((np.cos(heading),np.sin(heading)))
  hitx=(proposal[:,0]<0)|(proposal[:,0]>W);hity=(proposal[:,1]<0)|(proposal[:,1]>H)
  heading=np.where(hitx,np.pi-heading,heading);heading=np.where(hity,-heading,heading)
  proposal=np.clip(pos+.2*np.column_stack((np.cos(heading),np.sin(heading))),[0,0],[W,H])
  distance+=np.linalg.norm(proposal-pos,axis=1);pos=proposal
  if trace is not None:trace.append(pos[track_index].tolist())
 initial=np.linalg.norm(starts-goal,axis=1);final=np.linalg.norm(pos-goal,axis=1)
 result={'n':len(pos),'improvement':(initial-final).tolist(),'travel':distance.tolist(),'starts':starts.tolist()}
 if trace is not None:result.update({'trace':trace,'similarities':tracked_scores,'goal':goal.tolist(),'sources':src.tolist()})
 return result
if __name__=='__main__':
 out=[]
 for kind in ('flywire','shuffled','raw'):
  for frozen in (False,True):
   rooms=[run(seed,kind,frozen) for seed in range(16101,16121)]
   imp=np.array([x for r in rooms for x in r['improvement']]);travel=np.array([x for r in rooms for x in r['travel']])
   row={'kind':kind,'frozen':frozen,'n':len(imp),'mean_improvement_m':float(imp.mean()),'toward':int((imp>0).sum()),'median_travel_m':float(np.median(travel)),'rooms':rooms};out.append(row)
   print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/scent-odometry-results.json','w') as f:json.dump(out,f,indent=2)
