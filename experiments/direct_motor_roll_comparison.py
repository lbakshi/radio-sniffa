"""Compare raw vs fly roll commands and isolate teacher roll assistance."""
import json
from direct_motor_feasibility import collect
from direct_motor_rollout import fit,run
from validate_descending import DescendingPathway
if __name__=='__main__':
 x,y,_=collect('wing');net=DescendingPathway('flywire')
 models={'raw':fit(x[:600],y[:600]),'fly':fit(net.transform(x[:600]),y[:600])}
 rows=[];roll=[4,7];teacher_except_roll=[i for i in range(12) if i not in roll]
 for label,kind,teacher in [('raw_roll_only','raw',teacher_except_roll),('raw_all_wings','raw',[0,1,2,9,10,11]),('teacher_roll_only','fly',roll)]:
  r=run(kind,models[kind],net,'wing',teacher);r['condition']=label;rows.append(r);print(json.dumps(r),flush=True)
  with open('outputs/pherom-prototype/direct-motor-roll-comparison.json','w') as f:json.dump({'results':rows},f,indent=2)
