"""Learn route-local movement from radio scents; no position at inference."""
import json
import numpy as np
from validate_calibration import scene, inputs, Encoder, W, H
from validate_trail import route, starts, goal, similarity

def run(seed,kind,noise,missing):
 src,phase=scene(seed);rr=np.random.default_rng(seed+53000);rng=np.random.default_rng(seed+95000);enc=Encoder(kind,kind!='raw');a=inputs(route,src,phase,noise,rr,missing);enc.fit(a);memory=enc.transform(a)
 # Route tangents come from the leader's recorded motion, not from a target
 # position supplied during follower inference.
 directions=np.diff(route,axis=0);directions/=np.maximum(np.linalg.norm(directions,axis=1,keepdims=True),1e-9);directions=np.vstack((directions,[0.,0.]))
 x=starts.copy();done=np.zeros(len(x),bool)
 for t in range(180):
  reading=inputs(x,src,phase,noise,rng,missing);valid=np.count_nonzero(reading[:,:12],axis=1)>=3;q=enc.transform(reading);scores=similarity(q,memory,kind);idx=np.argpartition(scores,-4,axis=1)[:,-4:];w=np.take_along_axis(scores,idx,axis=1)**8;v=np.sum(directions[idx]*w[:,:,None],axis=1);v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);v*=valid[:,None];x=np.clip(x+.14*v,[0,0],[W,H]);done|=np.linalg.norm(x-goal,axis=1)<.7
 return int(done.sum()),len(done)
if __name__=='__main__':
 for noise,missing in [(0.,0.),(2.,.25)]:
  for kind in ('fly','shuffle','raw'):
   counts=[run(seed,kind,noise,missing) for seed in range(501,511)];a=sum(x for x,y in counts);b=sum(y for x,y in counts);print(json.dumps({'kind':kind,'noise_db':noise,'missing_probability':missing,'success':a,'trials':b,'rate':round(a/b,3),'per_room_success':[x for x,y in counts]}),flush=True)
