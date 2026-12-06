"""Render a 1-second synthetic radio-driven grid-trained Flybody run."""
import json
from flybody_radio_loop import trial
if __name__=='__main__':
 result=trial(start=(3.5,4.5),duration=1.0,teaching='grid',frame_dir='work/radio-flight-frames')
 with open('outputs/pherom-prototype/rendered-flight-result.json','w') as f:json.dump(result,f,indent=2)
 print(json.dumps({'simulated_seconds':result['simulated_seconds'],'terminated':result['terminated'],'outside_radio_map':result['outside_radio_map']}),flush=True)
