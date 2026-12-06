"""Check chronology, counts and identifier omission using synthetic input."""
import json
import validate_live_repeatability as v
rows=[]
for i in range(v.WINDOWS):
 signals={f'BLE:private-{j}':-45-j-i%3 for j in range(8) if (i+j)%5}
 rows.append({'n':i,'t':i*.24,'signals':signals})
out=v.report(rows);payload=json.dumps(out)
assert 'private-' not in payload and 'BLE:' not in payload and 'WIFI:' not in payload
assert out['training_blocks']==6 and out['heldout_later_blocks']==6
for value in out['results'].values():
 assert value['later_blocks']==6 and value['synthetic_mismatches']==120
 assert 0<=value['later_blocks_accepted']<=6 and 0<=value['synthetic_mismatches_accepted']<=120
print('PASS: chronological split, synthetic control counts, and no identifiers in report')
