"""Evaluate an engineered reference-plus-feedback input mapping."""
import json
from direct_motor_feasibility import collect,assess
from direct_motor_rollout import fit,run
from validate_descending import DescendingPathway
if __name__=='__main__':
 x,y,t=collect('reference');assert len(x)>=1000
 net=DescendingPathway('flywire');z=net.transform(x);split=600
 offline={'raw':assess(x,y,split),'fly':assess(z,y,split)}
 models={'raw':fit(x[:split],y[:split]),'fly':fit(z[:split],y[:split])}
 results=[]
 for kind in ('raw','fly'):
  row=run(kind,models[kind],net,'reference');results.append(row);print(json.dumps(row),flush=True)
  with open('outputs/pherom-prototype/direct-motor-reference.json','w') as f:json.dump({'offline':offline,'results':results},f,indent=2)
