import csv,gzip,json,hashlib
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from scipy import sparse
import sys
if len(sys.argv)!=3: raise SystemExit('Usage: python extract_flywire.py INPUT_DIRECTORY OUTPUT_DIRECTORY')
base=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
classes={}
with gzip.open(base/'classification.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):classes[r['root_id']]=(r['class'],r['sub_class'],r['side'])
pns={i for i,(c,s,side) in classes.items() if c=='ALPN' and s=='uniglomerular'}
kcs={i for i,(c,s,side) in classes.items() if c=='Kenyon_Cell'}
mbs={i for i,(c,s,side) in classes.items() if c=='MBON'}
cxs={i for i,(c,s,side) in classes.items() if c=='CX'}
# The standard Codex CSV lists neuropil-level connections after its threshold.
layers=[defaultdict(int) for _ in range(4)];nts=[Counter() for _ in range(4)];count=0
with gzip.open(base/'connections.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):
  a,b=r['pre_root_id'],r['post_root_id'];w=int(r['syn_count']);i=None
  if a in pns and b in kcs and r['neuropil'] in ('MB_CA_L','MB_CA_R'):i=0
  elif a in kcs and b in mbs:i=1
  elif a in mbs and b in cxs:i=2
  elif a in cxs and b in cxs:i=3
  if i is not None:layers[i][(a,b)]+=w;nts[i][r['nt_type']]+=w
  count+=1
# Select the 54 uniglomerular projection neurons with greatest input to KCs.
tot=Counter()
for (a,b),w in layers[0].items():tot[a]+=w
pn=sorted(tot,key=lambda a:(-tot[a],a))[:54]
kc=sorted({b for (a,b) in layers[0] if a in pn});mb=sorted(mbs);cx=sorted(cxs)
sets=[(pn,kc),(kc,mb),(mb,cx),(cx,cx)]
for name,(source,target),edges in zip(('pn_kc','kc_mbon','mbon_cx','cx_cx'),sets,layers):
 si={x:i for i,x in enumerate(source)};ti={x:i for i,x in enumerate(target)};triples=[(si[a],ti[b],w) for (a,b),w in edges.items() if a in si and b in ti];pre,post,weights=zip(*triples);arr=sparse.coo_matrix((np.asarray(weights,dtype=np.float32),(pre,post)),shape=(len(source),len(target))).tocsr();sparse.save_npz(out/(name+'.npz'),arr);print(name,arr.shape,arr.nnz,flush=True)
metadata={'dataset':'FlyWire FAFB v783 Codex public CSV','source_connections':'https://storage.googleapis.com/flywire-data/codex/data/fafb/783/connections.csv.gz','source_classification':'https://storage.googleapis.com/flywire-data/codex/data/fafb/783/classification.csv.gz','connection_sha256':hashlib.sha256((base/'connections.csv.gz').read_bytes()).hexdigest(),'classification_sha256':hashlib.sha256((base/'classification.csv.gz').read_bytes()).hexdigest(),'selector':'54 uniglomerular ALPNs ranked by total synapses onto Kenyon cells in MB_CA_L or MB_CA_R','root_ids':{'pn':pn,'kc':kc,'mbon':mb,'cx':cx},'note':'Neuron IDs are from the same v783 classification and connection tables. Connections aggregated across neuropils except PN-to-KC restricted to calyx. Counts are anatomical proxies; no signs inferred. Selection includes both hemispheres.'}
(out/'metadata.json').write_text(json.dumps(metadata,separators=(',',':')))
print('source rows',count,'transmitters by layer',*[dict(x) for x in nts],flush=True)
