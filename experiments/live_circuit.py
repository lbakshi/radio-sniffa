"""Feed live Seeed scan windows into the matched FlyWire graph.

Identifiers are held only in memory and are never returned by this module.
This is a sensory activity diagnostic, not a trained location or motion model.
"""
from collections import Counter,defaultdict
import math,statistics,threading,time,urllib.request,json
import numpy as np
from validate_pathway import actual
from validate_descending import D_ORIG

class LiveEncoder:
 def __init__(self):self.mapping=None
 def encode(self,history):
  counts=Counter();values=defaultdict(list)
  for window in history:
   for key,value in window.get('signals',{}).items():
    if isinstance(key,str) and (key.startswith('BLE:') or key.startswith('WIFI:')) and isinstance(value,(int,float)) and math.isfinite(value) and -120<=value<=0:
     counts[key]+=1;values[key].append(float(value))
  if self.mapping is None:
   # Freeze feature→neuron assignments for the lifetime of this process.
   ranked=sorted(counts,key=lambda k:(-counts[k],k))[:27]
   if len(ranked)<3:return None,{'mapped':0,'present':0,'ble':0,'wifi':0}
   self.mapping=ranked
  f=np.zeros((1,54));present=0
  for i,key in enumerate(self.mapping):
   vals=values.get(key,[])
   if vals:
    present+=1;f[0,i]=np.clip((statistics.median(vals)+100)/75,0,1)
    f[0,i+27]=len(vals)/max(len(history),1)
  meta={'mapped':len(self.mapping),'present':present,'ble':sum(x.startswith('BLE:') for x in self.mapping),'wifi':sum(x.startswith('WIFI:') for x in self.mapping)}
  return f,meta

def forward(features):
 """Equivalent graph operations to Pathway + DescendingPathway, with trace."""
 x=np.asarray(features,dtype=float)
 if x.shape!=(1,54) or not np.isfinite(x).all():raise ValueError('Expected 54 finite radio features')
 if not np.any(x):return {'pn_nonzero':0,'kc_active':0,'mbon_nonzero':0,'cx_nonzero':0,'dn_nonzero':0,'dn_values':[0.]*30}
 pn_kc,kc_mb,mb_cx,cx_cx=actual;kc=np.asarray(pn_kc.T@x.T).T
 k=max(1,int(kc.shape[1]*.05));idx=np.argpartition(kc,-k,axis=1)[:,-k:];active=np.zeros_like(kc);np.put_along_axis(active,idx,1,axis=1);active*=kc>0
 mb=np.asarray(kc_mb.T@active.T).T;cx=np.asarray(mb_cx.T@mb.T).T
 cx=np.tanh(cx+.35*np.asarray(cx_cx.T@cx.T).T);cx=np.tanh(cx+.35*np.asarray(cx_cx.T@cx.T).T)
 dn=np.tanh(np.asarray(D_ORIG.T@cx.T).T)
 return {'pn_nonzero':int(np.count_nonzero(x)),'kc_active':int(np.count_nonzero(active)),'mbon_nonzero':int(np.count_nonzero(mb)),'cx_nonzero':int(np.count_nonzero(cx)),'dn_nonzero':int(np.count_nonzero(dn)),'dn_values':[round(float(z),8) for z in dn[0]]}

class LiveMonitor:
 def __init__(self):self.encoder=LiveEncoder();self.lock=threading.Lock();self.state={'status':'waiting','message':'Waiting for the Seeed scanner'};self.last_cycle=None
 def snapshot(self):
  with self.lock:return dict(self.state)
 def poll(self):
  while True:
   try:
    with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=2) as r:data=json.load(r)
    now=time.time();updated=data.get('updated');history=data.get('history',[])
    if not updated or now-updated>2.5 or not history:
     state={'status':'waiting','message':'No recent Seeed readings'}
    elif data.get('cycle')==self.last_cycle:
     time.sleep(.25);continue
    else:
     features,meta=self.encoder.encode(history);self.last_cycle=data.get('cycle')
     if features is None or meta['present']<3:state={'status':'waiting','message':'Waiting for at least three mapped signals',**meta}
     else:
      start=time.perf_counter();trace=forward(features);elapsed=(time.perf_counter()-start)*1000
      state={'status':'live','message':'Real Seeed readings','windows':len(history),'cycle':self.last_cycle,'inference_ms':round(elapsed,2),**meta,**trace}
    with self.lock:self.state=state
   except Exception:
    with self.lock:self.state={'status':'waiting','message':'Seeed scanner unavailable'}
   time.sleep(.25)
 def start(self):threading.Thread(target=self.poll,daemon=True).start()
