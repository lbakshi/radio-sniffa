"""Swap teacher-controlled action subsets to diagnose learned flight failure."""
import json
from direct_motor_feasibility import collect
from direct_motor_rollout import fit,run
from validate_descending import DescendingPathway
if __name__=='__main__':
 x,y,_=collect('wing');net=DescendingPathway('flywire');model=fit(net.transform(x[:600]),y[:600]);rows=[]
 wing=[3,4,5,6,7,8];frequency=[11];other=[0,1,2,9,10]
 for label,indices in [('teacher_wings',wing),('teacher_wings_and_frequency',wing+frequency),('teacher_non_wing',other)]:
  r=run('fly',model,net,'wing',indices);r['condition']=label;rows.append(r);print(json.dumps(r),flush=True)
  with open('outputs/pherom-prototype/direct-motor-channels.json','w') as f:json.dump({'results':rows},f,indent=2)
