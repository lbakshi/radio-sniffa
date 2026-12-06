"""Short live Seeed repeatability check; device identifiers remain in memory.
Synthetic channel permutations are controls, not recordings from other locations.
"""
import json,time,urllib.request
import numpy as np
from live_circuit import LiveEncoder
from validate_pathway import actual,control,norm
from validate_descending import DescendingPathway

WARMUP=16;BLOCK=8;TRAIN=6;TEST=6;PER_BLOCK=20;WINDOWS=WARMUP+BLOCK*(TRAIN+TEST)

def collect():
 deadline=time.monotonic()+50;start=time.time();seen={}
 while len(seen)<WINDOWS and time.monotonic()<deadline:
  with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=2) as r:d=json.load(r)
  for h in d.get('history',[]):
   if h['t']>=start:seen[h['n']]=h
  time.sleep(.2)
 if len(seen)<WINDOWS:raise RuntimeError(f'Only {len(seen)} of {WINDOWS} new windows received')
 rows=sorted(seen.values(),key=lambda x:x['n'])[:WINDOWS]
 gaps=sum(max(0,b['n']-a['n']-1) for a,b in zip(rows,rows[1:]));
 if gaps:raise RuntimeError(f'Scanner window sequence has {gaps} gaps')
 return rows

def kc_codes(x,matrix):
 a=np.asarray(matrix.T@x.T).T;k=max(1,int(a.shape[1]*.05));idx=np.argpartition(a,-k,axis=1)[:,-k:];o=np.zeros_like(a);np.put_along_axis(o,idx,1,axis=1);o*=a>0;return o

def representation(x,kind):
 if kind=='raw':return x
 if kind=='fly_kc':return kc_codes(x,actual[0])
 if kind=='shuffle_kc':return kc_codes(x,control[0])
 return DescendingPathway('flywire' if kind=='fly_dn' else 'shuffled').transform(x)

def permuted(x,rng):
 out=[]
 for row in x:
  for _ in range(PER_BLOCK):
   perm=rng.permutation(27);out.append(np.concatenate((row[:27][perm],row[27:][perm])))
 return np.array(out)

def report(rows):
 enc=LiveEncoder();_,meta=enc.encode(rows[:WARMUP]);assert enc.mapping and len(enc.mapping)>=3
 feats=[]
 for i in range(TRAIN+TEST):
  a,m=enc.encode(rows[WARMUP+i*BLOCK:WARMUP+(i+1)*BLOCK]);
  if a is None or m['present']<3:raise RuntimeError('Too few mapped signals in a sample block')
  feats.append(a[0])
 X=np.array(feats);train=X[:TRAIN];held=X[TRAIN:];rng=np.random.default_rng(714);train_fake=permuted(train,rng);test_fake=permuted(held,rng);A=np.vstack((train,held,train_fake,test_fake));result={}
 for mode in ('raw','fly_kc','shuffle_kc','fly_dn','shuffle_dn'):
  z=norm(representation(A,mode));memory=z[:TRAIN];positive=z[TRAIN:TRAIN+TEST];n=TRAIN+TEST;fake_train=z[n:n+len(train_fake)];fake_test=z[n+len(train_fake):]
  score=lambda a:np.max(a@memory.T,axis=1)
  threshold=float(np.quantile(score(fake_train),.95));p=score(positive);f=score(fake_test)
  result[mode]={'later_blocks_accepted':int(np.sum(p>threshold)),'later_blocks':len(p),'synthetic_mismatches_accepted':int(np.sum(f>threshold)),'synthetic_mismatches':len(f),'threshold':round(threshold,6)}
 return {'windows':len(rows),'span_seconds':round(rows[-1]['t']-rows[0]['t'],2),'warmup_windows':WARMUP,'windows_per_block':BLOCK,'training_blocks':TRAIN,'heldout_later_blocks':TEST,'mapped_channels':meta['mapped'],'ble_channels':meta['ble'],'wifi_channels':meta['wifi'],'results':result,'limitations':'Uncontrolled single live stream; later blocks are not verified stationary or independent. Negatives are artificial channel permutations, not measurements from other positions. Identifiers and individual readings are not saved or returned.'}

if __name__=='__main__':print(json.dumps(report(collect()),allow_nan=False),flush=True)
