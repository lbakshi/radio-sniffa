"""Local synthetic viewer; no camera, device data or actual flight."""
import json, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import numpy as np
from validate_calibration import inputs, W, H
from validate_trail import route, starts, goal
from validate_beacon import environment,target_sample,threshold_from_leader
from validate_pathway import Pathway, norm
from validate_descending import DescendingPathway
from live_circuit import LiveMonitor

ROOT=Path(__file__).resolve().parent
LIVE=None

def episode(seed,start_index,kind,noisy):
 sources,phase=environment(seed);cal_rng=np.random.default_rng(seed+80000);train_rng=np.random.default_rng(seed+53000);test_rng=np.random.default_rng(seed+95000)
 noise,missing=(2.,.25) if noisy else (0.,0.)
 threshold=threshold_from_leader(sources,phase,noise,missing,cal_rng)
 network=DescendingPathway('flywire' if kind=='descending' else 'shuffled') if kind in ('descending','shuffled_descending') else Pathway(kind)
 trained=norm(network.transform(inputs(route,sources,phase,noise,train_rng,missing)))
 direction=np.diff(route,axis=0);direction/=np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),1e-9);direction=np.vstack((direction,[0.,0.]));weights=np.linalg.solve(trained@trained.T+.05*np.eye(len(trained)),direction)
 pos=starts[start_index].copy().reshape(1,2);path=[pos[0].tolist()];metrics=[];first_hit=None;streak=0;stop_step=None;stop_signal=None
 for step in range(180):
  # The target cue is the known simulated transmitter's RSSI, not position.
  target=np.array([target_sample(pos,sources,phase,noise,missing,test_rng)[0] for _ in range(3)])
  observed=target[np.isfinite(target)];target_dbm=float(np.sort(observed)[0 if len(observed)==2 else 1]) if len(observed)>=2 else None
  candidate=threshold is not None and target_dbm is not None and target_dbm>threshold;streak=streak+1 if candidate else 0
  if streak>=3:stop_step=len(path)-1;stop_signal=target_dbm;break
  readings=inputs(pos,sources,phase,noise,test_rng,missing);usable=int(np.count_nonzero(readings[0,:12]));neural=norm(network.transform(readings));movement=(neural@trained.T)@weights;movement/=np.maximum(np.linalg.norm(movement,axis=1,keepdims=True),1e-9)
  if usable<3:movement[:]=0
  pos=np.clip(pos+.14*movement,[0,0],[W,H]);path.append(pos[0].tolist());metrics.append({'signals':usable,'target_dbm':round(target_dbm,1) if target_dbm is not None else None,'streak':streak})
  if first_hit is None and np.linalg.norm(pos[0]-goal)<.7:first_hit=len(path)-1
 # Ground-truth coordinates are used here only to evaluate the already-made stop.
 if stop_step is None:outcome='timeout'
 else:outcome='correct_stop' if np.linalg.norm(pos[0]-goal)<.7 else 'false_stop'
 return {'scene':seed,'controller':kind,'noisy':noisy,'trail':route.tolist(),'sources':sources.tolist(),'target_index':0,'goal':goal.tolist(),'start':starts[start_index].tolist(),'trajectory':path,'metrics':metrics,'first_hit':first_hit,'steps':len(path)-1,'outcome':outcome,'stop_step':stop_step,'stop_signal':round(stop_signal,1) if stop_signal is not None else None,'threshold':round(threshold,1) if threshold is not None else None,'assumptions':'Simulated fixed target, known signal identity, idealized motion; stop uses RSSI, position only evaluates outcome.'}

class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kw):super().__init__(*args,directory=str(ROOT),**kw)
 def do_GET(self):
  u=urllib.parse.urlsplit(self.path)
  if u.path=='/api/live':
   state=LIVE.snapshot() if LIVE is not None else {'status':'waiting','message':'Live monitor not started'}
   data=json.dumps(state,allow_nan=False).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
  elif u.path=='/api/episode':
   try:
    q=urllib.parse.parse_qs(u.query);seed=int(q.get('scene',['1101'])[0]);start=int(q.get('start',['0'])[0]);kind=q.get('controller',['descending'])[0];noisy=q.get('noisy',['1'])[0]=='1'
    if not 1101<=seed<=1110 or not 0<=start<len(starts) or kind not in ('descending','shuffled_descending','flywire','shuffled','raw'):raise ValueError('Unsupported simulation settings')
    data=json.dumps(episode(seed,start,kind,noisy),allow_nan=False).encode();status=200
   except Exception as e:data=json.dumps({'error':str(e)}).encode();status=400
   self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
  elif u.path=='/':self.path='/demo.html';super().do_GET()
  else:super().do_GET()
 def log_message(self,*args):pass
if __name__=='__main__':
 LIVE=LiveMonitor();LIVE.start();print('Simulation: http://127.0.0.1:8767',flush=True);ThreadingHTTPServer(('127.0.0.1',8767),Handler).serve_forever()
