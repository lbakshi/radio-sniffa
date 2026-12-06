"""Local anonymous view of the last 20 Seeed windows; no captures are saved."""
import json, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

labels={};next_id={'BLE':1,'WIFI':1};lock=threading.Lock()

def anonymize(data, now=None):
 with lock:
  visible={key for row in data.get('history',[]) for key in row.get('signals',{})}
  result=[]
  for row in data.get('history',[]):
   signals={}
   for identifier,value in row.get('signals',{}).items():
    typ=identifier.split(':',1)[0]
    if typ not in next_id:continue
    if identifier not in labels:
     if len(labels)>=5000:
      old=next((key for key in labels if key not in visible),None)
      if old is None:continue
      labels.pop(old)
     labels[identifier]=f'{typ} {next_id[typ]}';next_id[typ]+=1
    signals[labels[identifier]]=value
   result.append({'n':row['n'],'signals':signals})
  status=data.get('status','Unknown');updated=data.get('updated');now=time.time() if now is None else now
  if str(status).lower()=='live' and (not isinstance(updated,(int,float)) or now-updated>2.):status='No recent scanner windows'
  return {'status':status,'period':data.get('period'),'history':result}

PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Live radio grid</title><style>
*{box-sizing:border-box}body{margin:0;background:#183b49;color:#e4f3f3;font:14px system-ui,sans-serif}.panel{padding:16px}.top{display:flex;gap:14px;justify-content:space-between;flex-wrap:wrap}.muted{color:#b8d0d1;font-size:12px}.grid{overflow:auto;max-height:440px;margin-top:12px}table{border-spacing:3px;table-layout:fixed;min-width:600px;width:100%}th{position:sticky;top:0;background:#183b49;color:#bbd3d4;font-size:10px;font-weight:500}th:first-child,td:first-child{width:75px;text-align:left;font-size:11px;white-space:nowrap}td.cell{height:16px;border-radius:2px;background:#304d56}footer{margin-top:12px;font-size:12px;line-height:1.4;color:#b8d0d1}
</style><body><div class="panel"><div class="top"><strong id="status" aria-live="polite">Connecting…</strong><span class="muted">Gray = not observed · blue = weaker · yellow = stronger</span></div><div class="grid"><table id="grid" aria-label="Last 20 radio sampling windows"></table></div><footer>Windows run approximately every 0.2 seconds. Wi-Fi scans are asynchronous; blank cells mean not observed, not absent. BLE addresses can change. Labels are temporary.</footer></div><script>
const grid=document.getElementById('grid'),status=document.getElementById('status');function color(v){if(v===undefined)return '#304d56';let t=Math.max(0,Math.min(1,(v+95)/55));return `hsl(${190-150*t} 65% ${28+32*t}%)`}async function update(){try{let r=await fetch('/data',{cache:'no-store'});if(!r.ok)throw Error();let d=await r.json(),hist=d.history;status.textContent=d.status+' · '+hist.length+'/20 windows · '+(d.period?d.period.toFixed(3)+' s per window':'waiting');let ids=[...new Set(hist.flatMap(h=>Object.keys(h.signals)))].sort((a,b)=>a.localeCompare(b,undefined,{numeric:true}));grid.replaceChildren();let head=grid.createTHead().insertRow();['Signal',...hist.map(h=>String(h.n))].forEach(t=>{let th=document.createElement('th');th.textContent=t;head.append(th)});let body=grid.createTBody();for(let id of ids){let row=body.insertRow(),label=row.insertCell();label.textContent=id;for(let h of hist){let cell=row.insertCell(),v=h.signals[id];cell.className='cell';cell.style.backgroundColor=color(v);cell.title=v===undefined?'Not observed':v+' dBm';cell.setAttribute('aria-label',cell.title)}}}catch(e){status.textContent='Scanner unavailable · reconnecting';grid.replaceChildren()}finally{setTimeout(update,document.hidden?1000:200)}}update();
</script></body></html>'''
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/data':
   try:
    with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=2) as r:payload=json.dumps(anonymize(json.load(r)),allow_nan=False).encode()
    self.send_response(200);content='application/json'
   except Exception:
    payload=b'{"error":"scanner unavailable"}';self.send_response(503);content='application/json'
  else:payload=PAGE.encode();self.send_response(200);content='text/html; charset=utf-8'
  self.send_header('Content-Type',content);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(payload)
 def log_message(self,*args):pass
if __name__=='__main__':
 print('Live grid: http://127.0.0.1:8769',flush=True);ThreadingHTTPServer(('127.0.0.1',8769),Handler).serve_forever()
