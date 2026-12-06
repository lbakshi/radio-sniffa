"""Aggregate presence and RSSI repeatability; never persist radio identifiers."""
import json,time,urllib.request
import numpy as np

def collect(duration=25):
 start=time.time();end=time.monotonic()+duration;seen={}
 while time.monotonic()<end:
  with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=3) as response:data=json.load(response)
  if str(data.get('status','')).lower()!='live':raise RuntimeError('Scanner stream is not live')
  for row in data['history']:
   if row['t']>=start:seen[row['n']]=row
  time.sleep(.15)
 rows=sorted(seen.values(),key=lambda x:x['n'])
 if len(rows)<30:raise RuntimeError('Too few fresh windows')
 gaps=sum(max(0,b['n']-a['n']-1) for a,b in zip(rows,rows[1:]))
 if gaps:raise RuntimeError(f'{gaps} missing host windows; sample incomplete')
 return rows

def aggregate(rows):
 identifiers=set().union(*(r['signals'].keys() for r in rows));kinds={}
 for typ in ('BLE','WIFI'):
  group=[]
  for key in identifiers:
   if not key.startswith(typ+':'):continue
   detected=np.array([key in r['signals'] for r in rows]);ix=np.flatnonzero(detected)
   if len(ix)<8:continue
   pairs=np.flatnonzero(detected[:-1]&detected[1:]);diff=[abs(rows[j+1]['signals'][key]-rows[j]['signals'][key]) for j in pairs]
   group.append({'presence':float(detected.mean()),'next_after_seen':float((detected[:-1]&detected[1:]).sum()/max(1,detected[:-1].sum())),
                 'gap':float(np.median(np.diff(ix))*.2), 'diff':float(np.median(diff)) if diff else None})
  if group:
   def median(field):
    vals=[x[field] for x in group if x[field] is not None]
    return round(float(np.median(vals)),3) if vals else None
   kinds[typ]={'eligible_signals':len(group),'median_fraction_windows_observed':median('presence'),
     'median_probability_seen_in_next_window_after_seen':median('next_after_seen'),
     'median_interobservation_seconds_approx':median('gap'),
     'median_abs_rssi_change_db_when_seen_consecutively':median('diff')}
 return {'window_count':len(rows),'elapsed_seconds':round(rows[-1]['t']-rows[0]['t'],2),
   'median_window_interval_seconds':round(float(np.median(np.diff([r['t'] for r in rows]))),4),
   'types':kinds,'limitations':'One uncontrolled fixed-receiver sample. Signals with fewer than 8 observations are excluded. Wi-Fi scan results may refer to earlier time windows; repeated identifiers are not verified physical devices. Per-signal metrics and identifiers are not saved.'}
if __name__=='__main__':print(json.dumps(aggregate(collect()),indent=2))
