"""Same-release FlyWire path through direct central-complex → descending edges.
The output neuron → motor mapping is a learned engineered readout.
"""
import json
from pathlib import Path
import numpy as np
from scipy import sparse
from validate_calibration import scene,inputs,W,H
from validate_trail import route,starts,goal
from validate_pathway import Pathway,norm,normalize,shuffle_edges

D=sparse.load_npz(Path(__file__).resolve().parent/'flywire/cx_descending.npz').tocsr()
D_SHUFFLED,swaps=shuffle_edges(D,5001)
D_ORIG=normalize(D);D_CONTROL=normalize(D_SHUFFLED)
class DescendingPathway:
 def __init__(self,kind):self.kind=kind;self.brain=Pathway('flywire' if kind=='flywire' else 'shuffled')
 def transform(self,x):
  cx=self.brain.transform(x);weights=D_ORIG if self.kind=='flywire' else D_CONTROL
  return np.tanh(np.asarray(weights.T@cx.T).T)

def run(seed,kind,noise,missing):
 src,phase=scene(seed);rr=np.random.default_rng(seed+53000);rng=np.random.default_rng(seed+95000)
 if kind in ('flywire','shuffled'):net=DescendingPathway(kind)
 elif kind=='cx':net=Pathway('flywire')
 elif kind=='raw':net=Pathway('raw')
 else:raise ValueError('unknown controller')
 features=inputs(route,src,phase,noise,rr,missing);X=norm(net.transform(features));direction=np.diff(route,axis=0);direction/=np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),1e-9);direction=np.vstack((direction,[0.,0.]));coeff=np.linalg.solve(X@X.T+.05*np.eye(len(X)),direction)
 pos=starts.copy();reached=np.zeros(len(pos),bool)
 for t in range(180):
  observation=inputs(pos,src,phase,noise,rng,missing);enough=np.count_nonzero(observation[:,:12],axis=1)>=3;q=norm(net.transform(observation));v=(q@X.T)@coeff;v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);v*=enough[:,None];pos=np.clip(pos+.14*v,[0,0],[W,H]);reached|=np.linalg.norm(pos-goal,axis=1)<.7
 return int(reached.sum()),len(pos)

if __name__=='__main__':
 print(json.dumps({'descending_matrix_shape':list(D.shape),'edges':D.nnz,'successful_edge_swaps':swaps}),flush=True)
 for noise,missing in ((0.,0.),(2.,.25)):
  for kind in ('flywire','shuffled','cx','raw'):
   per=[run(seed,kind,noise,missing) for seed in range(901,911)];n=sum(t for s,t in per);ok=sum(s for s,t in per)
   print(json.dumps({'controller':kind,'noise_db':noise,'missing_probability':missing,'success':ok,'trials':n,'rate':round(ok/n,3),'per_room_success':[s for s,t in per]}),flush=True)
