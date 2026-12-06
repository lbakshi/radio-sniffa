"""Grid-trained descending pathway paired flight with changing/frozen RF."""
import json
from flybody_radio_loop import trial
if __name__=='__main__':
 runs=[]
 for frozen in (False,True):
  run=trial(frozen=frozen,start=(3.5,4.5),duration=1.5,teaching='grid')
  runs.append(run);print(json.dumps(run),flush=True)
 with open('outputs/pherom-prototype/flybody-grid-result.json','w') as f:json.dump({'results':runs},f,indent=2)
