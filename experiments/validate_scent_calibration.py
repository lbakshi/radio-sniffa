"""Compare destination stop thresholds on new, paired simulated rooms."""
import json
from validate_scent_stop import run
if __name__=='__main__':
 out=[]
 for kind in ('flywire','raw'):
  for mode in ('trail95','trailmax','gridmax'):
   rooms=[run(seed,kind,mode) for seed in range(11101,11121)]
   row={'kind':kind,'mode':mode,'rooms':rooms,'calibrated':sum(r['calibrated'] for r in rooms)}
   for key in ('correct','false','timeout','n'):row[key]=sum(r[key] for r in rooms)
   assert row['correct']+row['false']+row['timeout']==row['n']
   out.append(row);print(json.dumps({k:v for k,v in row.items() if k!='rooms'}),flush=True)
 with open('outputs/pherom-prototype/scent-calibration-results.json','w') as f:json.dump(out,f,indent=2)
