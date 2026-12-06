import numpy as np,csv
from pathlib import Path
M=np.genfromtxt(Path(__file__).with_name('fly_matrix.csv'),delimiter=',',skip_header=1)[:,1:]; M=M/(M.sum(axis=1,keepdims=True)+1e-9)
rng=np.random.default_rng(82); shuffled=np.array([rng.permutation(row) for row in M]); W,H=10.,6.5

def makefield(seed):
 r=np.random.default_rng(seed); return r.uniform([0,0],[W,H],size=(12,2)),r.uniform(0,2*np.pi,12)
def sense(x,src,phase):
 d=np.linalg.norm(x[...,None,:]-src,axis=-1); return -43-18*np.log10(1+d)+3*np.sin(x[...,0,None]*(np.arange(12)%3+1)*1.7+x[...,1,None]*(np.arange(12)%4+1)*1.3+phase)
def features(x,src,phase,method):
 v=sense(x,src,phase); a=np.zeros((len(x),54));
 if method=='standard':a[:,:12]=np.clip((v+100)/65,0,1);a[:,27:39]=1
 elif method=='contrast':a[:,:12]=np.clip((v+90)/35,0,1);a[:,27:39]=np.clip((v+70)/20,0,1)
 return a
def enc(a,mode):
 if mode=='raw':return a
 mat=M if mode=='fly' else shuffled; act=a@mat.T; k=22; ix=np.argpartition(act,-k,axis=1)[:,-k:]; out=np.zeros_like(act);np.put_along_axis(out,ix,1,axis=1); return out

def calc(seed,method,mode,readout):
 src,phase=makefield(seed); goal=np.array([8.7,5.2]);train=np.array([(x,y) for y in np.arange(.6,6,.9) for x in np.arange(.5,9.6,.9)]);D=goal-train;D/=np.maximum(np.linalg.norm(D,axis=1,keepdims=True),1e-6);X=enc(features(train,src,phase,method),mode)
 if readout=='ridge':
  K=X@X.T; coeff=np.linalg.solve(K+np.eye(len(K))*.1,D)
 test=np.array([(x,y) for y in np.linspace(.35,6.05,7) for x in np.linspace(.3,9.65,10) if np.linalg.norm(np.array([x,y])-goal)>1]);success=np.zeros(len(test),bool)
 for step in range(180):
  q=enc(features(test,src,phase,method),mode)
  if readout=='ridge': direction=(q@X.T)@coeff
  else:
   if mode=='raw': scores=np.exp(-12*((q[:,None,:]-X[None,:,:])**2).sum(axis=2))
   else: scores=((q@X.T)/(np.linalg.norm(q,axis=1)[:,None]*np.linalg.norm(X,axis=1)[None,:]+1e-9))**8
   idx=np.argpartition(scores,-4,axis=1)[:,-4:]; w=np.take_along_axis(scores,idx,axis=1)**3; direction=np.sum(D[idx]*w[:,:,None],axis=1)
  direction/=np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),1e-9);test=np.clip(test+.14*direction,[0,0],[W,H]);success|=np.linalg.norm(test-goal,axis=1)<.7
 return success.mean()
print('Ten stationary synthetic rooms; 67 starts each; no sensor noise; goal-adjacent starts excluded',flush=True)
for method in ['standard','contrast']:
 for readout in ['knn','ridge']:
  print(method,readout,{mode:round(float(np.mean([calc(seed,method,mode,readout) for seed in range(101,111)])),3) for mode in ['fly','shuffle','raw']},flush=True)
