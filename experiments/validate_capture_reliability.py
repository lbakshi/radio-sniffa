"""Repeated live capture timing; report aggregate timing only, save no samples."""
import json,secrets,sys
from capture_positions import collect,validate_capture

if __name__=='__main__':
    key=secrets.token_bytes(32);results=[]
    for i in range(5):
        print('Checking capture',i+1,'of 5',file=sys.stderr,flush=True)
        events=[]
        sample=collect('control','teach',key,diagnostics=lambda n,t:events.append((n,t)))
        try:validate_capture(sample);passed=True;reason=None
        except ValueError as e:passed=False;reason=str(e)
        events.sort();times=[t for _,t in events]
        results.append({'windows':len(events),'first_s':min(times) if times else None,
          'last_s':max(times) if times else None,
          'max_gap_s':round(max((b[1]-a[1] for a,b in zip(events,events[1:])),default=0.),3),
          'missing_sequence_numbers':sum(max(0,b[0]-a[0]-1) for a,b in zip(events,events[1:])),
          'passed':passed,'failure':reason})
    print(json.dumps({'condition':'Five consecutive 8-second live captures; physical stationarity unverified',
      'results':results,'note':'Only aggregate timing saved; individual identifiers and readings stayed in memory.'},indent=2))
