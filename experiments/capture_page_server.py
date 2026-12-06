"""Local-only UI for durable manual position captures; never starts one automatically."""
import json,re,secrets,threading,time,urllib.parse,urllib.request,uuid
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from capture_positions import collect,validate_capture,save,DEST,SOURCE

PAGE=Path(__file__).with_name('capture_page.html').read_bytes()
KEY=secrets.token_bytes(32)
PATH=DEST/(uuid.uuid4().hex+'.json')
SESSION={'version':1,'note':'Anonymous IDs consistent only within this session; labels are user-supplied.','captures':[]}
LOCK=threading.Lock()
STATE={'phase':'ready','message':'Choose a position and sample type.','started':None,'samples':[]}

def scanner():
    try:
        with urllib.request.urlopen(SOURCE,timeout=1) as r:state=json.load(r)
        return bool(state.get('updated') and time.time()-state['updated']<3)
    except (OSError,ValueError):return False

def record(label,split):
    try:
        result=collect(label,split,KEY)
        validate_capture(result)
        with LOCK:
            SESSION['captures'].append(result)
            try:save(SESSION,PATH)
            except Exception:
                SESSION['captures'].pop();raise
            STATE.update(phase='ready',message='Sample saved on this Mac.',started=None)
            STATE['samples'].append({'label':label,'split':split,'windows':len(result['windows'])})
    except Exception as e:
        with LOCK:STATE.update(phase='error',message='Sample was not saved: '+str(e),started=None)

class Handler(BaseHTTPRequestHandler):
    def answer(self,status,body,kind='application/json'):
        data=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/':return self.answer(200,PAGE,'text/html; charset=utf-8')
        url=urllib.parse.urlsplit(self.path)
        if self.path=='/state':
            with LOCK:
                state=dict(STATE);state['samples']=list(STATE['samples'])
            state['scanner_live']=scanner()
            state['elapsed']=round(time.monotonic()-state['started'],1) if state['started'] is not None else 0
            state.pop('started');return self.answer(200,state)
        if url.path=='/sessions':
            entries=[]
            if DEST.exists():
                for path in DEST.glob('*.json'):
                    if not re.fullmatch(r'[a-f0-9]{32}',path.stem) or path.is_symlink():continue
                    try:entries.append({'id':path.stem,'modified':path.stat().st_mtime})
                    except OSError:continue
            entries.sort(key=lambda x:x['modified'],reverse=True)
            return self.answer(200,{'sessions':entries[:30]})
        if url.path=='/analysis':
            try:
                query=urllib.parse.parse_qs(url.query)
                if 'session' in query:
                    name=query['session'][0]
                    if not re.fullmatch(r'[a-f0-9]{32}',name):raise ValueError('Invalid saved session.')
                    path=DEST/(name+'.json')
                    if path.is_symlink() or path.stat().st_size>16*1024*1024:raise ValueError('Saved session unavailable.')
                    with path.open() as f:session=json.load(f)
                else:
                    with LOCK:session=json.loads(json.dumps(SESSION))
                from evaluate_positions import evaluate
                return self.answer(200,evaluate(session))
            except (OSError,ValueError,KeyError,TypeError):return self.answer(400,{'error':'This session cannot be compared. It needs two teaching positions and at least one test visit.'})
        self.answer(404,{'error':'Not found'})
    def do_POST(self):
        if self.path not in ('/capture','/bearing'):return self.answer(404,{'error':'Not found'})
        origin=self.headers.get('Origin','')
        if origin!='http://127.0.0.1:8768' or self.headers.get('Content-Type','').split(';')[0]!='application/json':
            # Drain only a small declared body before replying; otherwise some
            # clients see a TCP reset instead of the intended 403 response.
            try:
                length=int(self.headers.get('Content-Length','0'))
                if 0<length<=16384:self.rfile.read(length)
            except ValueError:pass
            return self.answer(403,{'error':'Request must come from the local capture page.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            limit=16384 if self.path=='/bearing' else 256
            if n<1 or n>limit:raise ValueError('Invalid request')
            data=json.loads(self.rfile.read(n))
            if self.path=='/bearing':
                if not isinstance(data,dict):raise ValueError('Invalid geometry')
                with LOCK:session=json.loads(json.dumps(SESSION))
                from evaluate_capture_bearing import evaluate
                return self.answer(200,evaluate(session,data))
            label=data['label'];split=data['split']
            if not isinstance(label,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,24}',label) or split not in ('teach','test'):
                raise ValueError('Choose a valid position and sample type.')
        except (ValueError,KeyError,TypeError,OverflowError):
            if self.path=='/bearing':return self.answer(400,{'error':'Need valid coordinates, a taught goal, another taught position, and a held-out test.'})
            return self.answer(400,{'error':'Choose a valid position and sample type.'})
        if not scanner():return self.answer(409,{'error':'No recent readings from the Seeed. Check the USB connection.'})
        with LOCK:
            if STATE['phase']=='recording':return self.answer(409,{'error':'A sample is already recording.'})
            STATE.update(phase='recording',message='Keep the Seeed still until the sample is saved.',started=time.monotonic())
        threading.Thread(target=record,args=(label,split),daemon=True).start()
        self.answer(202,{'status':'recording'})
    def log_message(self,*args):pass

if __name__=='__main__':
    print('Position capture: http://127.0.0.1:8768',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8768),Handler).serve_forever()
