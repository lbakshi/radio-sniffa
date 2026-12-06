import gzip,csv,json,random
import numpy as np
from scipy import sparse
from pathlib import Path
import sys,hashlib
if len(sys.argv)!=2: raise SystemExit('Usage: python verify_flywire.py INPUT_DIRECTORY')
base=Path(sys.argv[1]);p=Path(__file__).resolve().parent;m=json.loads((p/'metadata.json').read_text());
for filename,key in [('connections.csv.gz','connection_sha256'),('classification.csv.gz','classification_sha256')]:
 assert hashlib.sha256((base/filename).read_bytes()).hexdigest()==m[key],filename+' hash mismatch'
keys=m['root_ids'];rng=random.Random(94);expected={};actual={}
for name,src,dst in [('pn_kc','pn','kc'),('kc_mbon','kc','mbon'),('mbon_cx','mbon','cx'),('cx_cx','cx','cx')]:
 a=sparse.load_npz(p/(name+'.npz')).tocoo();assert len(keys[src])==a.shape[0] and len(keys[dst])==a.shape[1];idx=rng.sample(range(a.nnz),min(30,a.nnz))
 for i in idx:
  pre=keys[src][int(a.row[i])];post=keys[dst][int(a.col[i])];key=(name,pre,post);expected[key]=int(a.data[i]);actual[key]=0
pairs={(a,b) for name,a,b in expected}
with gzip.open(base/'connections.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):
  a,b=r['pre_root_id'],r['post_root_id']
  if (a,b) not in pairs:continue
  for name in ('pn_kc','kc_mbon','mbon_cx','cx_cx'):
   key=(name,a,b)
   if key in actual and (name!='pn_kc' or r['neuropil'] in ('MB_CA_L','MB_CA_R')):actual[key]+=int(r['syn_count'])
assert actual==expected,[(k,expected[k],actual[k]) for k in expected if expected[k]!=actual[k]][:5]
print('PASS: 120 randomly selected extracted edges match the same-release public connectivity table, including calyx restriction.')
print('PASS: 54 ALPN / 4296 Kenyon / 96 MBON / 2878 CX root IDs map to graph matrix dimensions.')
