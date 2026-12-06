"""Verify the full extracted CX→descending matrix against source CSVs."""
import csv,gzip,json,hashlib,sys
from collections import defaultdict
from pathlib import Path
from scipy import sparse
if len(sys.argv)!=2:raise SystemExit('Usage: python verify_descending.py INPUT_DIRECTORY')
base=Path(sys.argv[1]);here=Path(__file__).resolve().parent;parent=json.loads((here/'metadata.json').read_text());info=json.loads((here/'descending_metadata.json').read_text())
for name,key in [('connections.csv.gz','connection_sha256'),('classification.csv.gz','classification_sha256')]:
 assert hashlib.sha256((base/name).read_bytes()).hexdigest()==parent[key]==info[key]
cx=parent['root_ids']['cx'];dn=info['descending_root_ids'];matrix=sparse.load_npz(here/'cx_descending.npz').tocoo();assert matrix.shape==(len(cx),len(dn))
selected=set(cx)|set(dn)
with gzip.open(base/'classification.csv.gz','rt',newline='') as f:
 classes={r['root_id']:r for r in csv.DictReader(f) if r['root_id'] in selected}
assert all(classes[x]['class']=='CX' for x in cx)
assert all(classes[x]['super_class']=='descending' and classes[x]['flow']=='efferent' for x in dn)
expected={(cx[int(i)],dn[int(j)]):int(w) for i,j,w in zip(matrix.row,matrix.col,matrix.data)};observed=defaultdict(int);cxset=set(cx);dnset=set(dn)
with gzip.open(base/'connections.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):
  a,b=r['pre_root_id'],r['post_root_id']
  if a in cxset and b in dnset:observed[(a,b)]+=int(r['syn_count'])
assert dict(observed)==expected,'Connectivity differs from source'
print(f'PASS: {len(expected)} CX→descending edges and all selected neuron classes match the hash-pinned source tables')
