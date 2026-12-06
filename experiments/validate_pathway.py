"""FlyWire same-release PN->KC->MBON->CX route-imitation experiment.

The observable is radio, the mapping to 54 ALPNs is engineered. Output is an
engineered two-axis supervised readout of CX activations, not real fly flight.
"""
from pathlib import Path
import json
import numpy as np
from scipy import sparse
from validate_calibration import scene, inputs, W, H
from validate_trail import route, starts, goal
from validate_imitation import run as raw_nearest_run

ROOT=Path(__file__).resolve().parent/'flywire'

def shuffle_edges(matrix,seed):
 """Degree-preserving bipartite edge swaps; retain each presynaptic weight."""
 c=matrix.tocoo();rows=c.row.copy();cols=c.col.copy();w=c.data.copy();occupied=set(zip(rows.tolist(),cols.tolist()));rng=np.random.default_rng(seed);accepted=0
 for _ in range(len(rows)*5):
  i,j=rng.integers(0,len(rows),2);a,b=rows[i],rows[j];x,y=cols[i],cols[j]
  if a==b or x==y or (a,y) in occupied or (b,x) in occupied:continue
  occupied.remove((a,x));occupied.remove((b,y));occupied.add((a,y));occupied.add((b,x));cols[i],cols[j]=y,x;accepted+=1
 result=sparse.coo_matrix((w,(rows,cols)),shape=matrix.shape).tocsr()
 assert result.nnz==matrix.nnz
 assert np.array_equal(np.diff(result.indptr),np.diff(matrix.indptr))
 assert np.array_equal(np.bincount(result.indices,minlength=matrix.shape[1]),np.bincount(matrix.indices,minlength=matrix.shape[1]))
 return result,accepted

def normalize(m):
 # Mean incoming count per target neuron; a computational convention, not
 # measured synaptic efficacy or transmitter sign.
 d=np.asarray(m.sum(axis=0)).ravel();d[d==0]=1
 return (m@sparse.diags(1/d)).tocsr()

original=[sparse.load_npz(ROOT/(name+'.npz')).tocsr() for name in ('pn_kc','kc_mbon','mbon_cx','cx_cx')]
shuffled=[];swap_counts=[]
for i,m in enumerate(original):
 a,n=shuffle_edges(m,1024+i);shuffled.append(a);swap_counts.append(n)
actual=[normalize(m) for m in original];control=[normalize(m) for m in shuffled]

class Pathway:
 def __init__(self,kind):self.kind=kind;self.layers=actual if kind=='flywire' else control
 def transform(self,features):
  if self.kind=='raw':return features
  pn_kc,kc_mb,mb_cx,cx_cx=self.layers
  kc=np.asarray(pn_kc.T@features.T).T
  # Fly-inspired sparse population; exact top 5%. Our choice of activation is
  # not supplied by the anatomical connectome.
  k=max(1,int(kc.shape[1]*.05));idx=np.argpartition(kc,-k,axis=1)[:,-k:];active=np.zeros_like(kc);np.put_along_axis(active,idx,1,axis=1);active*=kc>0
  mb=np.asarray(kc_mb.T@active.T).T;cx=np.asarray(mb_cx.T@mb.T).T
  # Two unsigned, decaying recurrent CX steps: explicitly a model assumption.
  cx=np.tanh(cx+0.35*np.asarray(cx_cx.T@cx.T).T)
  cx=np.tanh(cx+0.35*np.asarray(cx_cx.T@cx.T).T)
  return cx

def norm(x):
 n=np.linalg.norm(x,axis=1,keepdims=True);return x/np.maximum(n,1e-10)

def run(seed,kind,noise,missing):
 src,phase=scene(seed);r_train=np.random.default_rng(seed+53000);r_test=np.random.default_rng(seed+95000)
 p=Pathway(kind);leader_inputs=inputs(route,src,phase,noise,r_train,missing);X=norm(p.transform(leader_inputs))
 desired=np.diff(route,axis=0);desired/=np.maximum(np.linalg.norm(desired,axis=1,keepdims=True),1e-9);desired=np.vstack((desired,[0.,0.]))
 # A trained readout converts neural CX features into movement. The learned
 # labels come from leader actions; it is not an anatomical descending circuit.
 coeff=np.linalg.solve(X@X.T+.05*np.eye(len(X)),desired)
 pos=starts.copy();reached=np.zeros(len(pos),bool)
 for t in range(180):
  reading=inputs(pos,src,phase,noise,r_test,missing);enough=np.count_nonzero(reading[:,:12],axis=1)>=3
  neural=norm(p.transform(reading));v=(neural@X.T)@coeff;v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);v*=enough[:,None]
  pos=np.clip(pos+.14*v,[0,0],[W,H]);reached|=np.linalg.norm(pos-goal,axis=1)<.7
 return int(reached.sum()),len(pos)

if __name__=='__main__':
 print(json.dumps({'layer_shapes':[list(x.shape) for x in original],'layer_edges':[x.nnz for x in original],'successful_edge_swaps':swap_counts}),flush=True)
 for noise,missing in [(0.,0.),(2.,.25)]:
  for kind in ('flywire','shuffled','raw','raw_nearest'):
   per=[(raw_nearest_run(seed,'raw',noise,missing) if kind=='raw_nearest' else run(seed,kind,noise,missing)) for seed in range(601,611)];n=sum(t for s,t in per);hits=sum(s for s,t in per)
   print(json.dumps({'controller':kind,'noise_db':noise,'missing_probability':missing,'success':hits,'trials':n,'rate':round(hits/n,3),'per_room_success':[s for s,t in per]}),flush=True)
