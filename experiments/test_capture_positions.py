"""Focused checks for deduplication, session pseudonyms, and durable saves."""
import json,tempfile
from pathlib import Path
from capture_positions import anonymize_window,collect,save,validate_capture

def main():
    ident='BLE:00:11:22:33:44:55';key=b'a'*32
    w={'n':1,'t':101.,'signals':{ident:-55,'WIFI:test-ap':-70}}
    first=anonymize_window(w,key)
    assert ident not in json.dumps(first) and 'test-ap' not in json.dumps(first)
    assert first==anonymize_window(w,key) and first!=anonymize_window(w,b'b'*32)
    clock=[0.]
    def sleep(dt):clock[0]+=dt
    def read():return {'history':[w,w]}
    capture=collect('A','teach',key,duration=.6,read=read,now=lambda:100.,monotonic=lambda:clock[0],sleep=sleep)
    assert len(capture['windows'])==1 and capture['windows'][0]['elapsed_s']==1.
    try:validate_capture(capture)
    except ValueError:pass
    else:raise AssertionError('Incomplete capture was accepted')
    full={'duration_s':8.,'windows':[{'elapsed_s':.5+i*.5,'signals':{'BLE:a':-60,'BLE:b':-65,'BLE:c':-70}} for i in range(12)]}
    validate_capture(full)
    truncated={'duration_s':8.,'windows':full['windows'][:4]}
    try:validate_capture(truncated)
    except ValueError:pass
    else:raise AssertionError('Interrupted scanner stream was accepted')
    hole={'duration_s':8.,'windows':[{'elapsed_s':t,'signals':{'BLE:a':-60,'BLE:b':-65,'BLE:c':-70}}
      for t in [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1,1.2,6.4,7.4]]}
    try:validate_capture(hole)
    except ValueError:pass
    else:raise AssertionError('Middle-of-capture scanner pause was accepted')
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'sample.json';save({'captures':[capture]},path)
        saved=path.read_text();assert ident not in saved and 'test-ap' not in saved
        assert json.loads(saved)['captures'][0]['label']=='A'
        assert path.stat().st_mode & 0o077 == 0
    print('PASS: session pseudonyms, deduplication, incomplete-stream rejection, private atomic save')

if __name__=='__main__':main()
