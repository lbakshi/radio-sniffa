"""Interactive synthetic scent-gradient episodes; binds only to localhost."""
import json,urllib.parse
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from validate_scent_odometry import run
from validate_sequence_gradient import run as run_sequence
ROOT=Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT),**kw)
 def do_GET(self):
  u=urllib.parse.urlsplit(self.path)
  if u.path=='/episode':
   try:
    q=urllib.parse.parse_qs(u.query);seed=int(q.get('room',['16101'])[0]);index=int(q.get('start',['0'])[0]);kind=q.get('method',['fly_kc'])[0];scenario=q.get('scenario',['destination'])[0]
    if not 16101<=seed<=16120 or not 0<=index<15 or kind not in ('fly_kc','shuffle_kc','raw') or scenario not in ('destination','trail','trail_goal_only'):raise ValueError('Invalid selection')
    if scenario=='destination':
     actual=run(seed,kind,False,track_index=index);frozen=run(seed,kind,True,track_index=index)
    else:
     mode='sequence' if scenario=='trail' else 'goal_only'
     actual=run_sequence(seed,kind,False,target_mode=mode,progress_mode='bounded',track_index=index)
     frozen=run_sequence(seed,kind,True,target_mode=mode,progress_mode='bounded',track_index=index)
    if actual['starts']!=frozen['starts']:raise RuntimeError('Mismatched control starts')
    result={'goal':actual['goal'],'sources':actual['sources'],'actual':actual['trace'],'frozen':frozen['trace'],
     'leader':actual.get('leader',[]),'actual_progress':actual.get('progress_trace',[]),'scenario':scenario,'method':kind,'room':seed,'start':index}
    payload=json.dumps(result,allow_nan=False).encode();status=200
   except Exception as e:payload=json.dumps({'error':str(e)}).encode();status=400
   self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(payload)
  else:
   if u.path=='/':self.path='/scent_gradient.html'
   super().do_GET()
 def log_message(self,*args):pass
if __name__=='__main__':
 print('Scent gradient: http://127.0.0.1:8771',flush=True);ThreadingHTTPServer(('127.0.0.1',8771),Handler).serve_forever()
