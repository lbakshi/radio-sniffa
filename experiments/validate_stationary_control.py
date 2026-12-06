"""Uncontrolled same-receiver-stream false-position-label control.

No radio identifiers or individual readings are saved or printed.
"""
import json,secrets,sys
from capture_positions import collect
from evaluate_positions import evaluate

if __name__=='__main__':
    key=secrets.token_bytes(32)
    captures=[]
    for label,split in (('A','teach'),('B','teach'),('A','test'),('B','test')):
        print('Collecting',split,'block',len(captures)+1,'of 4',file=sys.stderr,flush=True)
        c=collect(label,split,key)
        if not c['windows']:raise RuntimeError('No fresh scanner windows; control is invalid.')
        captures.append(c)
    aggregate=evaluate({'captures':captures})
    print(json.dumps({'condition':'same receiver stream, arbitrary labels; physical stationarity unverified',
      'window_counts':[len(c['windows']) for c in captures], 'aggregate':aggregate},indent=2))
