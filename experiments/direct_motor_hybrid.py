"""No-teacher-after-warmup hybrid of bounded raw and fly motor readouts."""
import json
from direct_motor_feasibility import collect
from direct_motor_bounded import fit_bounded
from direct_motor_rollout import run
from validate_descending import DescendingPathway
if __name__=='__main__':
 x,y,_=collect('wing');net=DescendingPathway('flywire');raw=fit_bounded(x[:600],y[:600]);fly=fit_bounded(net.transform(x[:600]),y[:600]);rows=[]
 for name,indices in [('raw_roll',[4,7]),('raw_wings',[3,4,5,6,7,8])]:
  result=run('fly',fly,net,'wing',secondary_model=raw,secondary_indices=indices);result['condition']=name;result['raw_action_indices']=indices;rows.append(result);print(json.dumps(result),flush=True)
  with open('outputs/pherom-prototype/direct-motor-hybrid.json','w') as f:json.dump({'results':rows},f,indent=2)
