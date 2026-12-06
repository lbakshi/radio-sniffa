"""Measure recent scanner window timing without storing signal identifiers."""
import argparse,json,statistics,time,urllib.request

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--duration',type=float,default=15.)
    duration=parser.parse_args().duration
    if not 5<=duration<=120:parser.error('Duration must be between 5 and 120 seconds.')
    started=time.time();deadline=time.monotonic()+duration;seen=set();windows=[]
    while time.monotonic()<deadline:
        with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=2) as r:data=json.load(r)
        for w in data.get('history',[]):
            if w['t']<started or w['n'] in seen:continue
            seen.add(w['n'])
            windows.append({'t':w['t'],'n':w['n'],'ble':sum(k.startswith('BLE:') for k in w['signals']),
                            'wifi':sum(k.startswith('WIFI:') for k in w['signals']),
                            'device_period_ms':w.get('device_period_ms'),'device_duration_ms':w.get('device_duration_ms'),
                            'scan_ms':w.get('scan_ms'),'output_ms':w.get('output_ms')})
        time.sleep(.1)
    windows.sort(key=lambda w:w['n'])
    if len(windows)<10:raise RuntimeError('Too few new scanner windows')
    intervals=[b['t']-a['t'] for a,b in zip(windows,windows[1:]) if b['n']==a['n']+1]
    def device_stats(key):
        values=[w[key] for w in windows if isinstance(w[key],(int,float))]
        return {'count':len(values),'median_ms':statistics.median(values),'min_ms':min(values),'max_ms':max(values)} if values else None
    result={'duration_seconds':duration,'windows':len(windows),'consecutive_intervals':len(intervals),
      'median_interval_seconds':round(statistics.median(intervals),4),
      'min_interval_seconds':round(min(intervals),4),'max_interval_seconds':round(max(intervals),4),
      'intervals_over_250ms':sum(x>.25 for x in intervals),
      'missed_sequence_numbers':sum(max(0,b['n']-a['n']-1) for a,b in zip(windows,windows[1:])),
      'median_ble_per_window':statistics.median(w['ble'] for w in windows),
      'median_wifi_per_window':statistics.median(w['wifi'] for w in windows),
      'total_ble_observations':sum(w['ble'] for w in windows),
      'total_wifi_observations':sum(w['wifi'] for w in windows),
      'ble_observations_per_second':round(sum(w['ble'] for w in windows)/duration,2),
      'wifi_observations_per_second':round(sum(w['wifi'] for w in windows)/duration,2),
      'device_start_to_start':device_stats('device_period_ms'),'device_loop':device_stats('device_duration_ms'),
      'synchronous_wifi_scan':device_stats('scan_ms'),'post_scan_processing_output':device_stats('output_ms'),
      'note':'Host receipt and device millis timestamps; no individual signal identifiers saved.'}
    print(json.dumps(result,indent=2))
