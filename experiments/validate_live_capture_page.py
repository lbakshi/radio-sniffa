"""One real stationary Seeed capture through an isolated temporary page server."""
import json,re,tempfile,threading,time
from pathlib import Path
import capture_page_server as app
from test_capture_page import request

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory:
        app.DEST=Path(directory);app.PATH=app.DEST/('a'*32+'.json')
        server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start();port=server.server_port
        try:
            _,state=request(port,'GET','/state')
            if not state['scanner_live']:raise RuntimeError('Seeed scanner has no recent samples')
            body=json.dumps({'label':'control','split':'teach'})
            code,_=request(port,'POST','/capture',body,{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})
            if code!=202:raise RuntimeError('Capture did not start')
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                _,state=request(port,'GET','/state')
                if state['phase']=='error':raise RuntimeError(state['message'])
                if state['phase']=='ready' and state['samples']:break
                time.sleep(.25)
            else:raise RuntimeError('Capture did not finish')
            data=json.loads(app.PATH.read_text());windows=data['captures'][0]['windows']
            assert len(windows)>0 and app.PATH.stat().st_mode & 0o077 == 0
            identities=[key for window in windows for key in window['signals']]
            assert identities and all(re.fullmatch(r'(BLE|WIFI):[0-9a-f]{24}',key) for key in identities)
            assert state['samples'][0]['windows']==len(windows)
            print(json.dumps({'capture_seconds':8,'windows':len(windows),
                'observations':len(identities),'identifiers':'pseudonymized',
                'storage':'temporary file deleted after validation'}))
        finally:server.shutdown();server.server_close()
