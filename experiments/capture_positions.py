"""Local-only, user-labeled radio repeatability captures for one Seeed session.

Run interactively; radio IDs are HMAC-pseudonymized with a session-only key.
This script does not identify devices or infer coordinates.
"""
import hashlib,hmac,json,math,os,re,secrets,sys,time,urllib.request,uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'work'/'radio-position-captures'
SOURCE='http://127.0.0.1:8765/data'

def anonymize_window(window,key):
    result={}
    for ident,value in window.get('signals',{}).items():
        if not isinstance(ident,str) or not ident.startswith(('BLE:','WIFI:')):continue
        if not isinstance(value,(int,float)) or not -120<=value<=0:continue
        prefix=ident.split(':',1)[0]
        token=hmac.new(key,ident.encode(),hashlib.sha256).hexdigest()[:24]
        result[prefix+':'+token]=value
    return result

def collect(label,split,key,duration=8.,read=None,now=time.time,monotonic=time.monotonic,sleep=time.sleep,diagnostics=None):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,24}',label) or split not in ('teach','test'):
        raise ValueError('Use a short label and either teach or test.')
    if read is None:
        def read():
            with urllib.request.urlopen(SOURCE,timeout=2) as response:return json.load(response)
    start_wall=now();start=monotonic();seen=set();windows=[]
    while monotonic()-start<duration:
        data=read()
        for w in data.get('history',[]):
            n=w.get('n');t=w.get('t')
            if not isinstance(n,int) or not isinstance(t,(int,float)) or t<start_wall or n in seen:continue
            seen.add(n);elapsed=round(t-start_wall,3)
            windows.append({'elapsed_s':elapsed,'signals':anonymize_window(w,key)})
            if diagnostics is not None:diagnostics(n,elapsed)
        sleep(.2)
    return {'label':label,'split':split,'duration_s':duration,'windows':windows}

def validate_capture(capture):
    """Reject partial streams, which otherwise look like complete samples."""
    duration=float(capture['duration_s']);windows=capture['windows']
    if not math.isfinite(duration) or duration<=0:raise ValueError('Invalid capture duration.')
    times=[w.get('elapsed_s') for w in windows]
    if any(not isinstance(t,(int,float)) or not math.isfinite(t) for t in times):
        raise ValueError('Scanner timing was invalid; try again.')
    if (len(times)<max(3,math.ceil(duration*1.5)) or not times or min(times)>duration*.25
        or max(times)<duration*.75 or max(times)-min(times)<duration*.5):
        raise ValueError('Not enough fresh scanner readings across the recording; check the Seeed and try again.')
    ordered=sorted(times)
    if any(b-a>1.0 for a,b in zip(ordered,ordered[1:])):
        raise ValueError('Scanner readings paused for more than one second; check the Seeed and try again.')
    signals={k for w in windows for k in w.get('signals',{})}
    if len(signals)<3:raise ValueError('Fewer than three radio signals were observed; try again.')

def save(session,path):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    try:
        with os.fdopen(fd,'w') as f:json.dump(session,f,separators=(',',':'));f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()

def main():
    key=secrets.token_bytes(32);path=DEST/(uuid.uuid4().hex+'.json')
    session={'version':1,'note':'Anonymous IDs consistent only within this session; labels are user-supplied.','captures':[]}
    print('Radio position capture. Fixed sources; keep the Seeed orientation consistent.\n'
          'At each known location, enter a label followed by teach or test (example: A teach).\n'
          'Each capture takes 8 seconds. Repeat locations later with the test label.\n'
          'Type q to finish. Identifiers are pseudonymized and saved only on this Mac.')
    while True:
        try:line=input('Location and split > ').strip()
        except (EOFError,KeyboardInterrupt):print();break
        if line.lower() in ('q','quit'):break
        parts=line.split()
        if len(parts)!=2 or not re.fullmatch(r'[A-Za-z0-9_-]{1,24}',parts[0]) or parts[1] not in ('teach','test'):
            print('Use e.g. A teach, A test, or q.');continue
        print('Recording for 8 seconds…',flush=True)
        try:
            result=collect(parts[0],parts[1],key);validate_capture(result)
        except (OSError,ValueError,TimeoutError) as e:print('Capture failed:',e);continue
        session['captures'].append(result);save(session,path)
        print(f"Saved {len(result['windows'])} windows as {parts[0]} ({parts[1]}).")
    if session['captures']:print('Saved session:',path)
    else:print('No captures saved.')

if __name__=='__main__':main()
