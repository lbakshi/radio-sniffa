"""Graded KC model: connectome weights, engineered activations and motor readout."""
import json
import numpy as np
from direct_motor_feasibility import collect,assess
from direct_motor_rollout import fit,run
from validate_pathway import actual
from validate_descending import D_ORIG

class GradedDescending:
 def transform(self,features):
  pn,kc_mb,mb_cx,cx_cx=actual
  drive=np.asarray(pn.T@features.T).T
  k=max(1,int(drive.shape[1]*.05));idx=np.argpartition(drive,-k,axis=1)[:,-k:]
  active=np.zeros_like(drive);np.put_along_axis(active,idx,np.take_along_axis(np.maximum(drive,0),idx,axis=1),axis=1)
  mb=np.asarray(kc_mb.T@active.T).T;cx=np.asarray(mb_cx.T@mb.T).T
  for _ in range(2):cx=np.tanh(cx+.35*np.asarray(cx_cx.T@cx.T).T)
  return np.tanh(np.asarray(D_ORIG.T@cx.T).T)

if __name__=='__main__':
 x,y,_=collect('wing');net=GradedDescending();z=net.transform(x);model=fit(z[:600],y[:600]);offline=assess(z,y,600)
 results=[];roll=[4,7];teacher_except_roll=[i for i in range(12) if i not in roll]
 for label,teacher in [('all_actions',None),('roll_only',teacher_except_roll)]:
  result=run('fly',model,net,'wing',teacher);result['condition']=label;results.append(result);print(json.dumps(result),flush=True)
  with open('outputs/pherom-prototype/direct-motor-graded.json','w') as f:json.dump({'offline':offline,'results':results},f,indent=2)
