"""Paired flight starts in one synthetic, coordinate-taught radio room."""
import json
from pathlib import Path
from flybody_radio_loop import trial

if __name__=='__main__':
    runs=[];out=Path('outputs/pherom-prototype/flybody-grid-starts.json')
    for start in ((1.5,2.5),(3.5,4.5),(5.5,2.5)):
        for frozen in (False,True):
            result=trial(frozen=frozen,start=start,duration=1.0,teaching='grid')
            runs.append(result)
            # Keep each completed flight even if a later trial fails.
            out.write_text(json.dumps({'results':runs},indent=2))
            print(json.dumps({k:result[k] for k in ('start_radio_position_m','frozen_radio','simulated_seconds','terminated','outside_radio_map','start_goal_distance_m','end_goal_distance_m')}),flush=True)
