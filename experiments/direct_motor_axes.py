"""Teacher controls all actions except one bilateral wing axis."""
import json
from direct_motor_feasibility import collect
from direct_motor_rollout import fit,run
from validate_descending import DescendingPathway
if __name__=='__main__':
 x,y,_=collect('wing');net=DescendingPathway('flywire');model=fit(net.transform(x[:600]),y[:600]);rows=[]
 for axis,learner in [('yaw',[3,6]),('roll',[4,7]),('pitch',[5,8])]:
  teacher=[i for i in range(12) if i not in learner]
  r=run('fly',model,net,'wing',teacher);r['learner_axis']=axis;r['learner_action_indices']=learner;rows.append(r);print(json.dumps(r),flush=True)
  with open('outputs/pherom-prototype/direct-motor-axes.json','w') as f:json.dump({'results':rows},f,indent=2)
