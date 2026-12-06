"""Exercise capture page server with a synthetic scanner and isolated file."""
import http.client,json,tempfile,threading,time
from pathlib import Path
import capture_page_server as app

def request(port,method,path,body=None,headers=None):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
    c.request(method,path,body=body,headers=headers or {});r=c.getresponse();data=r.read();c.close()
    return r.status,json.loads(data)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        app.DEST=Path(d);session_id='a'*32;app.PATH=app.DEST/(session_id+'.json');app.scanner=lambda:True
        app.collect=lambda label,split,key:{'label':label,'split':split,'duration_s':8.,'windows':[
            {'elapsed_s':.5+i*.5,'signals':{'BLE:'+label+str(j):-60 for j in range(3)}} for i in range(12)]}
        server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start();port=server.server_port
        payload=json.dumps({'label':'A','split':'teach'})
        assert request(port,'POST','/capture',payload,{'Content-Type':'application/json','Origin':'https://example.org'})[0]==403
        status,_=request(port,'POST','/capture',payload,{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})
        assert status==202
        for _ in range(100):
            _,state=request(port,'GET','/state')
            if state['phase']=='ready' and state['samples']:break
            time.sleep(.01)
        assert state['samples']==[{'label':'A','split':'teach','windows':12}]
        assert json.loads(app.PATH.read_text())['captures'][0]['label']=='A'
        assert request(port,'GET','/analysis')[0]==400
        for label,split in [('B','teach'),('A','test')]:
            payload=json.dumps({'label':label,'split':split})
            assert request(port,'POST','/capture',payload,{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})[0]==202
            for _ in range(100):
                _,state=request(port,'GET','/state')
                if state['phase']=='ready' and len(state['samples'])==({'B':2,'A':3}[label]):break
                time.sleep(.01)
        code,result=request(port,'GET','/analysis')
        assert code==200 and result['results']['raw']['correct']==1 and result['held_out_captures']==1
        code,listing=request(port,'GET','/sessions')
        assert code==200 and [entry['id'] for entry in listing['sessions']]==[session_id]
        code,saved=request(port,'GET','/analysis?session='+session_id)
        assert code==200 and saved==result
        assert request(port,'GET','/analysis?session=../../secret')[0]==400
        payload=json.dumps({'label':'B','split':'test'})
        assert request(port,'POST','/capture',payload,{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})[0]==202
        for _ in range(100):
            _,state=request(port,'GET','/state')
            if state['phase']=='ready' and len(state['samples'])==4:break
            time.sleep(.01)
        code,result=request(port,'GET','/analysis?session='+session_id)
        assert code==200 and result['label_shuffle']['raw']=={'arrangements':2,'at_least_observed':1,'fraction':.5}
        geometry=json.dumps({'goal':'B','positions':{'A':[0,0],'B':[1,0]}})
        assert request(port,'POST','/bearing',geometry,{'Content-Type':'application/json','Origin':'https://example.org'})[0]==403
        code,bearing=request(port,'POST','/bearing',geometry,{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})
        assert code==200 and bearing['results']['raw']['actual']['count']==1 and bearing['results']['raw']['actual']['mean_cosine']==1
        assert 'BLE:' not in json.dumps(bearing) and 'positions' not in bearing
        assert request(port,'POST','/bearing','[]',{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})[0]==400
        assert len(json.loads(app.PATH.read_text())['captures'])==4
        app.collect=lambda label,split,key:{'label':label,'split':split,'duration_s':8.,'windows':[{'elapsed_s':.5,'signals':{'BLE:a':-60}}]}
        assert request(port,'POST','/capture',payload,{'Content-Type':'application/json','Origin':'http://127.0.0.1:8768'})[0]==202
        for _ in range(100):
            _,state=request(port,'GET','/state')
            if state['phase']=='error':break
            time.sleep(.01)
        assert state['phase']=='error' and len(state['samples'])==4
        assert len(json.loads(app.PATH.read_text())['captures'])==4
        server.shutdown();server.server_close()
    print('PASS: capture, interrupted-scan rejection, saved-session comparison, path and origin checks')
