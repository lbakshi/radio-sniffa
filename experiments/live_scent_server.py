"""Temporary stationary radio memory; raw identifiers never leave this process."""
import json,threading,time,urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import numpy as np
from live_circuit import LiveEncoder
from validate_live_repeatability import kc_codes
from validate_pathway import actual,norm
from validate_descending import DescendingPathway

class Memory:
 def __init__(self):
  self.encoder=LiveEncoder();self.network=DescendingPathway('flywire');self.warm=[];self.block=[];self.memory=[];self.last=None;self.last_time=0.;self.phase='learning';self.latest=None;self.generation=0;self.rng=np.random.default_rng(714)
 def restart(self):
  self.encoder=LiveEncoder();self.warm=[];self.block=[];self.memory=[];self.last=None;self.phase='learning';self.latest=None;self.generation+=1
 def add(self,row):
  n=row['n']
  if self.last is not None and n<=self.last:return
  if self.last is not None and n!=self.last+1:self.restart()
  self.last=n;self.last_time=row['t']
  if len(self.warm)<16:
   self.warm.append(row)
   if len(self.warm)==16:
    features,_=self.encoder.encode(self.warm)
    if features is None:self.restart()
   return
  self.block.append(row)
  if len(self.block)<8:return
  features,meta=self.encoder.encode(self.block);self.block=[]
  if features is None or meta['present']<3:self.latest=None;return
  raw=norm(features);kc=norm(kc_codes(features,actual[0]));dn=norm(self.network.transform(features))
  vec=(raw,kc,dn)
  if len(self.memory)<6:
   self.memory.append(vec);self.phase='ready' if len(self.memory)==6 else 'learning';return
  self.latest={name:round(float(max((query@mem[i].T)[0,0] for mem in self.memory)),4) for i,(name,query) in enumerate(zip(('raw_similarity','kenyon_similarity','descending_similarity'),vec))}
  # Permute paired strength/presence channels as an artificial mismatch.
  order=self.rng.permutation(27);scrambled=np.concatenate((features[:,:27][:,order],features[:,27:][:,order]),axis=1)
  controls=(norm(scrambled),norm(kc_codes(scrambled,actual[0])),norm(self.network.transform(scrambled)))
  self.latest.update({name:round(float(max((query@mem[i].T)[0,0] for mem in self.memory)),4) for i,(name,query) in enumerate(zip(('raw_control','kenyon_control','descending_control'),controls))})
  self.latest.update({'observed_channels':meta['present'],'mapped_channels':meta['mapped'],'window':n});self.phase='comparing'
 def state(self,now=None):
  now=time.time() if now is None else now
  if not self.last_time or now-self.last_time>2.5:return {'status':'waiting','message':'No recent scanner windows','generation':self.generation}
  if len(self.warm)<16:return {'status':'warming','windows':len(self.warm),'required_windows':16,'generation':self.generation}
  if len(self.memory)<6:return {'status':'learning','blocks':len(self.memory),'required_blocks':6,'generation':self.generation}
  if self.latest is None:return {'status':'waiting_sample','blocks':6,'generation':self.generation}
  return {'status':'comparing','blocks':6,'generation':self.generation,**self.latest}

memory=Memory();guard=threading.Lock();started=time.time()
def poll():
 while True:
  try:
   with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=2) as r:data=json.load(r)
   with guard:
    for row in data.get('history',[]):
     if row['t']>=started:memory.add(row)
  except Exception:pass
  time.sleep(.2)
PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Live scent memory</title><style>body{font:14px system-ui,sans-serif;margin:0;background:#e5f0ee;color:#193745}.box{padding:16px}.title{font-weight:650}p{margin:7px 0;color:#496a72;line-height:1.45}.scores{display:flex;gap:12px;flex-wrap:wrap;margin-top:12px}.score{background:white;border:1px solid #c9d9dd;padding:10px 14px;border-radius:8px;min-width:130px}.value{font-size:22px;font-weight:600;display:block}</style><body><div class="box"><div id="state" class="title" aria-live="polite">Connecting to the scanner…</div><p id="details">Learning from the current radio mixture; no movement is required.</p><div class="scores" id="scores" hidden><div class="score">Raw signals<span class="value" id="raw">—</span><small id="rawControl">Scrambled: —</small></div><div class="score">Kenyon model<span class="value" id="kc">—</span><small id="kcControl">Scrambled: —</small></div><div class="score">Descending model<span class="value" id="dn">—</span><small id="dnControl">Scrambled: —</small></div></div><p>Scores compare with stored examples (0–1), not a probability or location. The scrambled control shuffles channels; it is not another physical location. Radio identifiers and samples stay in memory and are discarded when this service stops.</p></div><script>
async function update(){try{let r=await fetch('/state',{cache:'no-store'});if(!r.ok)throw Error();let d=await r.json(),state=document.querySelector('#state'),details=document.querySelector('#details'),scores=document.querySelector('#scores');scores.hidden=d.status!=='comparing';if(d.status==='warming'){state.textContent='Preparing the input map';details.textContent=d.windows+' / '+d.required_windows+' windows collected.'}else if(d.status==='learning'){state.textContent='Learning the current scent';details.textContent=d.blocks+' / '+d.required_blocks+' memory blocks recorded.'}else if(d.status==='waiting_sample'){state.textContent='Memory recorded';details.textContent='Waiting for a usable new block.'}else if(d.status==='comparing'){state.textContent='Comparing a new reading';details.textContent=d.observed_channels+' / '+d.mapped_channels+' mapped signals observed in the latest 8-window block.';document.querySelector('#raw').textContent=d.raw_similarity.toFixed(2);document.querySelector('#kc').textContent=d.kenyon_similarity.toFixed(2);document.querySelector('#dn').textContent=d.descending_similarity.toFixed(2);document.querySelector('#rawControl').textContent='Scrambled: '+d.raw_control.toFixed(2);document.querySelector('#kcControl').textContent='Scrambled: '+d.kenyon_control.toFixed(2);document.querySelector('#dnControl').textContent='Scrambled: '+d.descending_control.toFixed(2)}else{state.textContent='Waiting for the scanner';details.textContent=d.message||'No recent readings.'}}catch(e){document.querySelector('#state').textContent='Memory service unavailable';document.querySelector('#scores').hidden=true}finally{setTimeout(update,document.hidden?2000:800)}}update();
</script></body></html>'''
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/state':
   with guard:payload=json.dumps(memory.state(),allow_nan=False).encode()
   typ='application/json'
  else:payload=PAGE.encode();typ='text/html; charset=utf-8'
  self.send_response(200);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(payload)
 def log_message(self,*args):pass
if __name__=='__main__':
 threading.Thread(target=poll,daemon=True).start();print('Live scent memory: http://127.0.0.1:8770',flush=True);ThreadingHTTPServer(('127.0.0.1',8770),Handler).serve_forever()
