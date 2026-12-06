"""Check that visualized episodes and sensor-triggered stops match benchmark."""
import math
from demo_server import episode, starts
from validate_beacon import run

for controller in ('descending','shuffled_descending','flywire','shuffled','raw'):
 shown={'success':0,'false_stop':0,'timeout':0}
 for index in range(len(starts)):
  case=episode(1101,index,controller,False)
  assert case['sources'][case['target_index']]==case['goal']
  assert len(case['trajectory'])==case['steps']+1 and len(case['metrics'])==case['steps']
  assert all(0<=x<=10 and 0<=y<=6.5 and math.isfinite(x+y) for x,y in case['trajectory'])
  last=case['trajectory'][-1];close=math.hypot(last[0]-case['goal'][0],last[1]-case['goal'][1])<.7
  if case['outcome']=='timeout':assert case['stop_step'] is None and case['steps']==180
  else:
   assert case['stop_step']==case['steps'] and case['stop_signal']>case['threshold']
   assert (case['outcome']=='correct_stop')==close
  shown[{'correct_stop':'success','false_stop':'false_stop','timeout':'timeout'}[case['outcome']]]+=1
 expected=run(1101,controller,0.,0.,3)
 for key in shown:assert shown[key]==expected[key],(controller,key,shown[key],expected[key])
 print(f'{controller}: {shown} match batch benchmark')
