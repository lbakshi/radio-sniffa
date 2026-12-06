"""Record termination conditions on paired learned-controller rollouts."""
import json
from direct_motor_feasibility import collect
from direct_motor_rollout import fit,run
from validate_descending import DescendingPathway
if __name__=='__main__':
 x,y,_=collect('wing');net=DescendingPathway('flywire');models={'raw':fit(x[:600],y[:600]),'fly':fit(net.transform(x[:600]),y[:600])}
 rows=[]
 for kind in ('raw','fly'):
  r=run(kind,models[kind],net,'wing');rows.append(r);print(json.dumps(r),flush=True)
  with open('outputs/pherom-prototype/direct-motor-termination.json','w') as f:json.dump({'results':rows},f,indent=2)
