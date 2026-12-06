"""Paired longer flight, synthetic stationary radio; stops on map exit."""
import json
from flybody_radio_loop import trial

if __name__ == '__main__':
    runs=[]
    for frozen in (False, True):
        run=trial(frozen=frozen, start=(3.5,2.5), duration=1.5)
        runs.append(run)
        print(json.dumps(run), flush=True)
    with open('outputs/pherom-prototype/flybody-long-comparison.json','w') as f:
        json.dump({'results':runs},f,indent=2)
