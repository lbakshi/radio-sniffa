"""Compare offline motor imitation across modeled fly circuit layers."""
import json
import numpy as np
from direct_motor_feasibility import collect
from validate_pathway import actual,control
from validate_descending import D_ORIG,D_CONTROL

def layers(x,mats,dn):
 pn,kc_mb,mb_cx,cx_cx=mats
 drive=np.asarray(pn.T@x.T).T;k=max(1,int(drive.shape[1]*.05));idx=np.argpartition(drive,-k,axis=1)[:,-k:]
 kc=np.zeros_like(drive);np.put_along_axis(kc,idx,1,axis=1);kc*=drive>0
 mb=np.asarray(kc_mb.T@kc.T).T;cx=np.asarray(mb_cx.T@mb.T).T
 for _ in range(2):cx=np.tanh(cx+.35*np.asarray(cx_cx.T@cx.T).T)
 descending=np.tanh(np.asarray(dn.T@cx.T).T)
 return {'kenyon':kc,'mbon':mb,'central_complex':cx,'descending':descending}

def fit(x,y,split):
 mean=x[:split].mean(axis=0);std=np.maximum(x[:split].std(axis=0),1e-5)
 X=(x-mean)/std;Xtr=X[:split];y0=y[:split].mean(axis=0);center=y[:split]-y0
 # Dual ridge handles both small and large layers without an enormous matrix.
 p=X.shape[1];ridge=max(1.,p*.01)
 if p>split:
  pred=(X[split:]@Xtr.T)@np.linalg.solve(Xtr@Xtr.T+ridge*np.eye(split),center)+y0
 else:
  weights=np.linalg.solve(Xtr.T@Xtr+ridge*np.eye(p),Xtr.T@center);pred=X[split:]@weights+y0
 return {'neurons':p,'ridge_alpha':ridge,'rmse':float(np.sqrt(np.mean((pred-y[split:])**2)))}
if __name__=='__main__':
 x,y,t=collect();split=int(len(x)*.6);assert len(x)>=900
 out={'samples':len(x),'train_samples':split,'test_samples':len(x)-split,'train_seconds':[float(t[0]),float(t[split-1])],'test_seconds':[float(t[split]),float(t[-1])], 'results':{}}
 out['results']['mean_action']=fit(np.zeros((len(x),1)),y,split)
 out['results']['raw_inputs']=fit(x,y,split)
 for name,mats,dn in [('fly',actual,D_ORIG),('shuffled',control,D_CONTROL)]:
  for layer,feat in layers(x,mats,dn).items():out['results'][name+'_'+layer]=fit(feat,y,split)
 with open('outputs/pherom-prototype/direct-motor-layers.json','w') as f:json.dump(out,f,indent=2)
 print(json.dumps(out,indent=2),flush=True)
