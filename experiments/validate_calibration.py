import numpy as np, json
from pathlib import Path
M=np.genfromtxt(Path(__file__).with_name('fly_matrix.csv'),delimiter=',',skip_header=1)[:,1:]; M=M/(M.sum(axis=1,keepdims=True)+1e-9)
R=np.random.default_rng(82); SH=np.array([R.permutation(row) for row in M]);W,H=10.,6.5
train=np.array([(x,y) for y in np.arange(.6,6,.9) for x in np.arange(.5,9.6,.9)])
starts=np.array([(x,y) for y in np.linspace(.35,6.05,7) for x in np.linspace(.3,9.65,10) if np.linalg.norm(np.array([x,y])-[8.7,5.2])>1]); goal=np.array([8.7,5.2]); teach=goal-train;teach/=np.linalg.norm(teach,axis=1,keepdims=True)

def scene(seed):
 r=np.random.default_rng(seed);return r.uniform([0,0],[W,H],size=(12,2)),r.uniform(0,2*np.pi,12)
def signals(x,src,phase):
 d=np.linalg.norm(x[:,None,:]-src,axis=-1);j=np.arange(12);return -43-18*np.log10(1+d)+3*np.sin(x[:,0,None]*(j%3+1)*1.7+x[:,1,None]*(j%4+1)*1.3+phase)
def inputs(x,src,phase,noise,rng,missing=0):
 v=signals(x,src,phase)+rng.normal(0,noise,size=(len(x),12));a=np.zeros((len(x),54));a[:,:12]=np.clip((v+90)/35,0,1);a[:,27:39]=np.clip((v+70)/20,0,1);
 if missing:
  mask=rng.random((len(x),12))<missing;a[:,:12][mask]=0;a[:,27:39][mask]=0
 return a
class Encoder:
 def __init__(self,kind,calibrated):self.kind=kind;self.matrix=M if kind=='fly' else SH;self.calibrated=calibrated
 def fit(self,a):
  if self.kind=='raw':return
  z=a@self.matrix.T;self.mean=z.mean(axis=0);self.std=np.maximum(z.std(axis=0),.003)
 def transform(self,a):
  if self.kind=='raw':return a
  z=a@self.matrix.T
  if self.calibrated:z=(z-self.mean)/self.std
  idx=np.argpartition(z,-22,axis=1)[:,-22:];o=np.zeros_like(z);np.put_along_axis(o,idx,1,axis=1);return o

def evaluate(seed,kind,calibrated,noise,readout,missing):
 src,phase=scene(seed);trainrng=np.random.default_rng(seed+50000);senrng=np.random.default_rng(seed+100000);f=inputs(train,src,phase,noise,trainrng,missing);e=Encoder(kind,calibrated);e.fit(f);X=e.transform(f)
 if readout=='ridge':coef=np.linalg.solve(X@X.T+.1*np.eye(len(X)),teach)
 x=starts.copy();done=np.zeros(len(x),bool);steps=np.zeros(len(x),int)
 for t in range(180):
  q=e.transform(inputs(x,src,phase,noise,senrng,missing))
  if readout=='ridge':v=q@X.T@coef
  else:
   if kind=='raw' and readout=='maskknn':
    obs=(q[:,None,:12]>0)&(X[None,:,:12]>0);n=obs.sum(axis=2);diff=np.sum(((q[:,None,:12]-X[None,:,:12])*obs)**2,axis=2);score=np.where(n>=3,np.exp(-12*diff*12/np.maximum(n,1)),0)
   elif kind=='raw':score=np.exp(-12*np.sum((q[:,None,:]-X[None,:,:])**2,axis=2))
   else:score=((q@X.T)/(np.linalg.norm(q,axis=1)[:,None]*np.linalg.norm(X,axis=1)[None,:]+1e-10))**8
   ix=np.argpartition(score,-4,axis=1)[:,-4:];w=np.take_along_axis(score,ix,axis=1)**3;v=np.sum(teach[ix]*w[:,:,None],axis=1)
  v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-10);x=np.clip(x+.14*v,[0,0],[W,H]);new=(~done)&(np.linalg.norm(x-goal,axis=1)<.7);steps[new]=t+1;done|=new
 return int(done.sum()),len(done)
if __name__=='__main__':
 results=[]
 for noise,missing in ((0.,0.),(2.,0.),(2.,.25)):
  for mode,cal in [('fly',False),('fly',True),('shuffle',False),('shuffle',True),('raw',False)]:
   for ro in (('knn','ridge','maskknn') if mode=='raw' else ('knn','ridge')):
    counts=[evaluate(seed,mode,cal,noise,ro,missing) for seed in range(301,311)];ok=sum(x for x,n in counts);total=sum(n for x,n in counts);r={'noise_db':noise,'missing_probability':missing,'mode':mode,'calibrated':cal,'readout':ro,'success':ok,'trials':total,'rate':round(ok/total,3),'per_room_success':[x for x,n in counts]};results.append(r);print(json.dumps(r),flush=True)
