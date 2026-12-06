"""Train/test split on live windows; output only aggregate feature counts."""
import json
import numpy as np
from collections import Counter
from measure_signal_freshness import collect

def report(rows):
 warm=rows[:20];test=rows[20:]
 counts=Counter(k for r in warm for k in r['signals'])
 # Selection uses only the first four seconds; identities never leave memory.
 chosen=[];types={}
 for typ in ('BLE','WIFI'):
  ranked=sorted((k for k in counts if k.startswith(typ+':')),key=lambda k:(-counts[k],k))[:6]
  chosen.extend(ranked);types[typ]=len(ranked)
 results=[]
 for block in (1,4,8):
  # Nonoverlapping blocks avoid counting one window multiple times.
  sizes=[]
  for start in range(0,len(test)-block+1,block):
   present=set().union(*(r['signals'].keys() for r in test[start:start+block]));sizes.append(sum(k in present for k in chosen))
  results.append({'windows_per_block':block,'nominal_listening_seconds':round(block*.2,1),'blocks':len(sizes),
   'median_distinct_signals':float(np.median(sizes)) if sizes else None,
   'at_least_3_signals':sum(x>=3 for x in sizes),'at_least_6_signals':sum(x>=6 for x in sizes)})
 return {'total_windows':len(rows),'warmup_windows':len(warm),'test_windows':len(test),'selected_counts':types,'results':results,
 'limitations':'Best-observed channels chosen only in initial windows; stationary single stream, not spatial recognition. Wi-Fi results can be delayed; blocks do not guarantee fresh simultaneous observations. IDs, per-signal counts and raw data not saved.'}
if __name__=='__main__':print(json.dumps(report(collect()),indent=2))
