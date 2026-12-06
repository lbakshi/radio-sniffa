"""Ridge motor readouts with standardized features clipped at train/test."""
import json
import numpy as np
from direct_motor_feasibility import collect
from direct_motor_rollout import run
from validate_descending import DescendingPathway

def fit_bounded(x,y,limit=3.):
 mean=x.mean(axis=0);scale=np.maximum(x.std(axis=0),1e-5);z=np.clip((x-mean)/scale,-limit,limit);ym=y.mean(axis=0)
 weights=np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@(y-ym))
 def predict(v):return np.clip((v-mean)/scale,-limit,limit)@weights+ym
 return predict
if __name__=='__main__':
 x,y,_=collect('wing');net=DescendingPathway('flywire');z=net.transform(x);out={'results':[]}
 for kind,features in [('raw',x),('fly',z)]:
  model=fit_bounded(features[:600],y[:600]);pred=np.stack([model(v) for v in features[600:]])
  err=float(np.sqrt(np.mean((pred-y[600:])**2)));flight=run(kind,model,net,'wing')
  row={'kind':kind,'feature_clip_standard_deviations':3,'offline_rmse':err,'flight':flight};out['results'].append(row);print(json.dumps(row),flush=True)
  with open('outputs/pherom-prototype/direct-motor-bounded.json','w') as f:json.dump(out,f,indent=2)
