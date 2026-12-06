"""Active radio-gradient trail experiment. Simulator has privileged physics;
controller sees only scan similarity and its own intended movements.
"""
import json
import numpy as np
from validate_calibration import scene, inputs, Encoder, W, H

# The leader records along an L-shaped route, ending at the goal.
route=np.vstack((np.column_stack((np.linspace(1,8.5,16),np.full(16,1.5))),np.column_stack((np.full(9,8.5),np.linspace(1.5,5.5,10)[1:]))))
goal=route[-1]
starts=np.array([(x,y) for x in (1.5,3.5,5.5,7.5) for y in (2.5,3.5,4.5,5.5) if np.linalg.norm([x-goal[0],y-goal[1]])>1])
actions=np.array([[1,0],[0,1],[-1,0],[0,-1]])

def similarity(query,memory,kind):
 if kind=='raw':
  seen=(query[:,None,:12]>0)&(memory[None,:,:12]>0); count=seen.sum(axis=2)
  dist=np.sum(((query[:,None,:12]-memory[None,:,:12])*seen)**2,axis=2)*12/np.maximum(count,1)
  return np.where(count>=3,np.exp(-12*dist),0)
 return (query@memory.T)/(np.linalg.norm(query,axis=1)[:,None]*np.linalg.norm(memory,axis=1)[None,:]+1e-10)

def run(seed,kind,noise,missing,cycles=80):
 source,phase=scene(seed);rr=np.random.default_rng(seed+52000);rng=np.random.default_rng(seed+94000)
 enc=Encoder(kind,kind!='raw');record=inputs(route,source,phase,noise,rr,missing);enc.fit(record);memory=enc.transform(record)
 position=starts.copy();n=len(position);progress=np.zeros(n,dtype=int);done=np.zeros(n,bool);probe_distance=.3;advance=.25;traces=0
 for i in range(cycles):
  # These positions belong to the physical simulator, not the controller.
  current=inputs(position,source,phase,noise,rng,missing);valid=np.count_nonzero(current[:,:12],axis=1)>=3;readings=enc.transform(current)
  scores=similarity(readings,memory,kind)
  # Matching the route is a sensory inference and can be wrong. The monotone
  # estimate is a simple progress memory; it is not a biological reconstruction.
  predicted=np.argmax(scores,axis=1);progress=np.where(valid,np.maximum(progress,predicted),progress)
  target=np.minimum(progress+2,len(route)-1)
  # Sample 4 outward-and-back excursions; exact return & heading are assumed.
  all_probes=np.clip(position[:,None,:]+actions[None,:,:]*probe_distance,[0,0],[W,H]);traces+=8
  probe_readings=inputs(all_probes.reshape(-1,2),source,phase,noise,rng,missing);probe_valid=(np.count_nonzero(probe_readings[:,:12],axis=1)>=3).reshape(n,4);p=enc.transform(probe_readings);ps=similarity(p,memory,kind).reshape(n,4,len(route));val=np.take_along_axis(ps,np.broadcast_to(target[:,None,None],(n,4,1)),axis=2)[:,:,0]
  val=np.where(probe_valid,val,-1);chosen=val.argmax(axis=1);can_move=valid & probe_valid.any(axis=1);position=np.clip(position+actions[chosen]*advance*can_move[:,None],[0,0],[W,H]);done|=np.linalg.norm(position-goal,axis=1)<.7
 return int(done.sum()),n

if __name__=='__main__':
 for noise,missing in [(0.,0.),(2.,.25)]:
  for kind in ('fly','shuffle','raw'):
   counts=[run(seed,kind,noise,missing) for seed in range(501,511)];a=sum(x for x,y in counts);b=sum(y for x,y in counts)
   print(json.dumps({'kind':kind,'noise_db':noise,'missing_probability':missing,'success':a,'trials':b,'rate':round(a/b,3),'per_room_success':[x for x,y in counts]}),flush=True)
