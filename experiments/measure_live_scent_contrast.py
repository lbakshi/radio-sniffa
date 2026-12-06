"""Measure sequential live-memory comparisons without retaining individual blocks."""
import json,time,urllib.request,statistics

def measure(count=20):
 deadline=time.monotonic()+60;records=[];generation=None;last=None;start=None
 while len(records)<count and time.monotonic()<deadline:
  with urllib.request.urlopen('http://127.0.0.1:8770/state',timeout=3) as r:d=json.load(r)
  if d.get('status')=='comparing':
   if generation is None:generation=d['generation'];start=time.time()
   if d['generation']!=generation:raise RuntimeError('Memory restarted during measurement')
   window=d['window']
   if last is None or window!=last:
    if last is not None and window-last!=8:raise RuntimeError('Missed a comparison block')
    records.append(d);last=window
  time.sleep(.3)
 if len(records)!=count:raise RuntimeError(f'Only {len(records)} of {count} blocks available')
 result={'blocks':count,'elapsed_seconds':round(time.time()-start,2),'channels_median':statistics.median(r['observed_channels'] for r in records),'representations':{}}
 for name in ('raw','kenyon','descending'):
  a=[r[name+'_similarity'] for r in records];b=[r[name+'_control'] for r in records];delta=[x-y for x,y in zip(a,b)]
  result['representations'][name]={'mean_actual':round(statistics.mean(a),4),'mean_scrambled':round(statistics.mean(b),4),'mean_difference':round(statistics.mean(delta),4),
   'actual_above_scrambled':sum(x>y for x,y in zip(a,b)),'ties':sum(x==y for x,y in zip(a,b))}
 result['limitations']='One short uncontrolled receiver session and one shared memory. Scrambles are artificial controls, not other physical locations. Scores are rounded by the live service; individual blocks are not saved.'
 return result
if __name__=='__main__':print(json.dumps(measure(),indent=2))
