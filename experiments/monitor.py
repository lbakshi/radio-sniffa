import os, termios, threading, time, json
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port=os.environ['SEEED_SERIAL_PORT']
state={'status':'Waiting for scanner','history':deque(maxlen=20),'updated':None,'cycle':0,'period':None}
lock=threading.Lock()
def reader():
    while True:
        fd=None
        try:
            fd=os.open(port, os.O_RDONLY | os.O_NOCTTY)
            a=termios.tcgetattr(fd); a[0]=0; a[1]=0; a[3]=0; a[4]=termios.B115200; a[5]=termios.B115200; termios.tcsetattr(fd,termios.TCSANOW,a)
            samples={}; buf=b''; collecting=False; device_start=None; last_start=None
            while True:
                chunk=os.read(fd,4096)
                if not chunk: raise OSError('Disconnected')
                buf+=chunk
                while b'\n' in buf:
                    raw,buf=buf.split(b'\n',1); parts=raw.decode('utf-8','replace').strip().split()
                    if not parts: continue
                    if parts[0]=='BEGIN':
                        samples={}; collecting=True
                        try:device_start=int(parts[1]) & 0xffffffff
                        except (ValueError,IndexError):device_start=None
                    elif collecting and parts[0] in ('WIFI','BLE') and len(parts)>=3:
                        try: samples[parts[0]+':'+parts[1]]=int(parts[2])
                        except ValueError: pass
                    elif collecting and parts[0]=='END':
                        now=time.time()
                        try:device_end=int(parts[1]) & 0xffffffff
                        except (ValueError,IndexError):device_end=None
                        try:scan_ms=int(parts[2]);output_ms=int(parts[3])
                        except (ValueError,IndexError):scan_ms=None;output_ms=None
                        if scan_ms is not None and not 0<=scan_ms<=10000:scan_ms=None
                        if output_ms is not None and not 0<=output_ms<=10000:output_ms=None
                        duration=((device_end-device_start)&0xffffffff) if device_start is not None and device_end is not None else None
                        period=((device_start-last_start)&0xffffffff) if device_start is not None and last_start is not None else None
                        # Guard malformed lines or a reboot; millis wraps at 2^32.
                        if duration is not None and duration>10000:duration=None
                        if period is not None and period>10000:period=None
                        with lock:
                            state['period']=now-state['updated'] if state['updated'] else None
                            state['updated']=now; state['cycle']+=1; state['status']='Live'
                            state['history'].append({'t':now,'n':state['cycle'],'signals':samples,'device_duration_ms':duration,'device_period_ms':period,'scan_ms':scan_ms,'output_ms':output_ms})
                        last_start=device_start
                        collecting=False
        except Exception as e:
            with lock: state['status']='Waiting for USB: '+str(e)
            time.sleep(2)
        finally:
            if fd is not None: os.close(fd)
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/data':
            with lock: data=json.dumps({**state,'history':list(state['history'])}).encode()
            typ='application/json'
        else: data=PAGE.encode(); typ='text/html; charset=utf-8'
        self.send_response(200); self.send_header('Content-Type',typ); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def log_message(self,*args): pass
PAGE='''<!doctype html><html><head><meta name="viewport" content="width=device-width"><title>Radio trail</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{font:14px system-ui,sans-serif;margin:0;background:#101720;color:#e5edf4}main{max-width:1150px;margin:auto;padding:30px 22px}h1{font-size:26px;margin:0 0 5px}p{color:#9aaec0;margin:5px 0 20px}.panel{background:#18232f;border:1px solid #29394a;border-radius:12px;padding:18px}.top{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}.live{color:#7fe3c1}.legend{display:flex;align-items:center;gap:8px;color:#aabac8;font-size:12px}.gradient{width:150px;height:10px;border-radius:8px;background:linear-gradient(90deg,#26384a,#286b9b,#27bbaa,#e4dd65,#ff914d)}.missing{width:12px;height:12px;background:#26313d;border-radius:2px}.gridwrap{overflow:auto;max-height:70vh;margin-top:20px}table{border-collapse:separate;border-spacing:3px;width:100%;min-width:590px;table-layout:fixed}th{position:sticky;top:0;background:#18232f;color:#90a3b4;font-weight:500;font-size:10px;z-index:1}th:first-child,td:first-child{width:76px;text-align:left;white-space:nowrap}td:first-child{color:#9ab0c0;font-size:11px}td.cell{height:16px;border-radius:2px;background:#26313d}.type{color:#70bce0}footer{color:#8fa4b5;font-size:12px;margin-top:16px;line-height:1.5}</style></head><body><main><h1>Radio trail</h1><p>Nearby signals over the last 20 sampling windows · oldest → newest</p><div class="panel" style="margin-bottom:16px"><h2>Straight-line survey</h2><p>Keep the board pointed the same way and walk steadily. Start and stop while walking.</p><div class="top"><label>Walking speed <input id="speed" type="number" value="1" min="0.1" max="3" step="0.1" style="width:65px"> m/s</label><div><button id="start">Start walk</button> <button id="stop" disabled>Stop walk</button></div><span id="walkstatus">Ready</span></div><div id="survey" style="margin-top:20px"></div><footer>Approximate along-path peaks only, not source locations or 3D triangulation. Distance assumes constant speed. Moving transmitters, reflections, changing orientation and missing advertisements can shift a peak. Camera tracking is not active.</footer></div><div class="panel"><div class="top"><div id="status" class="live">Connecting…</div><div class="legend"><span class="missing"></span> not seen <span>weak</span><span class="gradient"></span><span>strong</span></div></div><div class="gridwrap"><table id="grid"></table></div><footer>Each column is one sampling window; its current interval is shown above. Wi-Fi scans run asynchronously across channels 1–11. A result appears when a scan completes and may include observations from earlier in the scan; a blank cell does not mean a device is absent. Bluetooth LE is sampled concurrently; broadcasts can be missed and addresses can change. Rows disappear after 20 windows without a sighting. Hover for signal strength.</footer></div></main><script>
let recording=false, startTime=0, walk=[], seenWindows=new Set(), speed=1;
const survey=document.querySelector('#survey'),walkstatus=document.querySelector('#walkstatus');
document.querySelector('#start').onclick=()=>{speed=Number(document.querySelector('#speed').value);if(!Number.isFinite(speed)||speed<0.1||speed>3){walkstatus.textContent='Choose a speed from 0.1 to 3 m/s';return}walk=[];seenWindows.clear();startTime=Date.now()/1000;recording=true;document.querySelector('#start').disabled=true;document.querySelector('#stop').disabled=false;walkstatus.textContent='Recording';survey.innerHTML=''};
document.querySelector('#stop').onclick=()=>{recording=false;document.querySelector('#start').disabled=false;document.querySelector('#stop').disabled=true;walkstatus.textContent='Finished · '+walk.length+' windows';renderSurvey()};
function renderSurvey(){if(!walk.length){survey.textContent='No samples yet.';return}let length=Math.max(0,(walk[walk.length-1].t-startTime)*speed), ids=new Set;walk.forEach(h=>Object.keys(h.signals).filter(k=>k.startsWith('BLE:')).forEach(k=>ids.add(k)));let sources=[];for(const id of ids){let points=walk.filter(h=>h.signals[id]!==undefined).map(h=>({x:Math.max(0,(h.t-startTime)*speed),v:h.signals[id]}));if(points.length<3)continue;let best=points[0],bestAvg=-Infinity;for(let i=0;i<points.length;i++){let near=points.filter(p=>Math.abs(p.x-points[i].x)<=0.5);if(near.length<2)continue;let avg=near.reduce((a,p)=>a+p.v,0)/near.length;if(avg>bestAvg){bestAvg=avg;best=points[i]}}if(!Number.isFinite(bestAvg))continue;sources.push({id,x:best.x,rssi:bestAvg,n:points.length})}sources.sort((a,b)=>a.x-b.x);let scale=Math.max(length,0.1);survey.innerHTML='<p>Estimated path length: '+length.toFixed(1)+' m · '+sources.length+' signals with enough observations</p>'+sources.map(o=>'<div style="display:flex;align-items:center;gap:10px;margin:8px 0"><span style="width:70px;color:#70bce0">'+(labels.get(o.id)||'BLE')+'</span><div style="height:20px;position:relative;background:#26384a;flex:1;border-radius:5px"><span style="position:absolute;left:clamp(0px, '+(100*o.x/scale)+'%, calc(100% - 12px));width:12px;height:20px;background:#e4dd65;border-radius:5px" title="Smoothed '+o.rssi.toFixed(0)+' dBm"></span></div><span style="width:125px">'+o.x.toFixed(1)+' m · '+o.n+' sightings</span></div>').join('')+(sources.length?'':'<p>Keep walking to collect at least three sightings per signal.</p>')}
const labels=new Map();let next={WIFI:1,BLE:1};function color(v){if(v===undefined)return '#26313d';let x=Math.max(0,Math.min(1,(v+95)/60));let h=210-180*x;return `hsl(${h} ${60+20*x}% ${30+32*x}%)`}
async function update(){try{const s=await(await fetch('/data')).json(),hist=s.history;if(recording){for(const h of hist){if(h.t>=startTime&&!seenWindows.has(h.n)){seenWindows.add(h.n);walk.push(h)}}walkstatus.textContent='Recording · '+walk.length+' windows';renderSurvey()}document.querySelector('#status').textContent=s.status+' · '+hist.length+'/20 windows · '+(s.period?s.period.toFixed(3)+'s per window':'waiting for scans');let ids=new Set;hist.forEach(h=>Object.keys(h.signals).forEach(id=>ids.add(id)));for(const id of ids)if(!labels.has(id)){let type=id.split(':')[0];labels.set(id,type+' '+next[type]++)}let sorted=[...ids].sort((a,b)=>{let ta=a.split(':')[0],tb=b.split(':')[0];return ta.localeCompare(tb)||Number(labels.get(a).split(' ')[1])-Number(labels.get(b).split(' ')[1])});let head='<thead><tr><th>Signal</th>'+hist.map(h=>'<th title="'+new Date(h.t*1000).toLocaleTimeString()+'">'+h.n+'</th>').join('')+'</tr></thead>';let rows=sorted.map(id=>'<tr><td><span class="type">'+labels.get(id)+'</span></td>'+hist.map(h=>{let v=h.signals[id];return '<td class="cell" style="background:'+color(v)+'" title="'+(v===undefined?'Not observed':v+' dBm')+'"></td>'}).join('')+'</tr>').join('');document.querySelector('#grid').innerHTML=head+'<tbody>'+rows+'</tbody>'}catch(e){document.querySelector('#status').textContent='Reconnecting…'}}update();setInterval(update,200);
</script></body></html>'''
threading.Thread(target=reader,daemon=True).start()
ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
