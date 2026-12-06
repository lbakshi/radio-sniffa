"""Extract same-release central-complex to descending-neuron edges."""
import csv,gzip,json,hashlib,sys
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from scipy import sparse
if len(sys.argv)!=3:raise SystemExit('Usage: python extract_descending.py INPUT_DIRECTORY OUTPUT_DIRECTORY')
base=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
parent=json.loads((Path(__file__).resolve().parent/'metadata.json').read_text())
for filename,key in [('connections.csv.gz','connection_sha256'),('classification.csv.gz','classification_sha256')]:
 assert hashlib.sha256((base/filename).read_bytes()).hexdigest()==parent[key],filename+' does not match the existing pathway release'
cx=parent['root_ids']['cx'];cx_set=set(cx);d=set()
with gzip.open(base/'classification.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):
  if r['super_class']=='descending' and r['flow']=='efferent':d.add(r['root_id'])
edges=defaultdict(int);nts=Counter()
with gzip.open(base/'connections.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):
  a,b=r['pre_root_id'],r['post_root_id']
  if a in cx_set and b in d:edges[(a,b)]+=int(r['syn_count']);nts[r['nt_type']]+=int(r['syn_count'])
dn=sorted({b for a,b in edges});ci={x:i for i,x in enumerate(cx)};di={x:i for i,x in enumerate(dn)};items=[(ci[a],di[b],w) for (a,b),w in edges.items()];a,b,w=zip(*items);mat=sparse.coo_matrix((np.asarray(w,dtype=np.float32),(a,b)),shape=(len(cx),len(dn))).tocsr();sparse.save_npz(out/'cx_descending.npz',mat)
(out/'descending_metadata.json').write_text(json.dumps({'dataset':parent['dataset'],'connection_sha256':parent['connection_sha256'],'classification_sha256':parent['classification_sha256'],'source_root_ids':'metadata.json: root_ids.cx, in order','descending_root_ids':dn,'selector':'classification super_class=descending, flow=efferent; retained direct targets of selected CX neurons','nt_type_synapse_totals':dict(nts),'note':'Synapse counts aggregated across neuropils; sign/physiology not inferred.'},separators=(',',':')))
print('CX→descending matrix',mat.shape,'edges',mat.nnz,'connected CX neurons',len(set(a)),'transmitter predictions',dict(nts))
