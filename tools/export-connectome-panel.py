import argparse
import csv,gzip,json,collections
from pathlib import Path
parser = argparse.ArgumentParser(description="Rebuild the FlyWire panel from FAFB v783 tables")
parser.add_argument("tables", type=Path)
parser.add_argument("weights", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
base, src = args.tables, args.weights
data=json.loads(src.read_text())
seeds=data['input_root_ids']
sides={k:side for side,ids in data['wing_root_ids'].items() for k in ids}
def rows(name):
 with gzip.open(base/(name+'.csv.gz'),'rt') as f:yield from csv.DictReader(f)
def reach(layer):
 links=collections.defaultdict(dict)
 for row in rows('connections'):
  a,b=row['pre_root_id'],row['post_root_id']
  if a in layer: links[a][b]=links[a].get(b,0)+int(row['syn_count'])
 return links
# Keep the strongest path of each length from each source to each intermediate.
edges={}
paths={s:{s:(0, [])} for s in seeds}
winners={}
for depth in range(1,5):
 layer={k for p in paths.values() for k in p}
 link=reach(layer)
 new={}
 for source,walk in paths.items():
  out={}
  for a,(cost,path) in walk.items():
   for b,w in link.get(a,{}).items():
    if b==source or any(p[0]==b for p in path):continue
    score=cost+1/w
    best=out.get(b)
    if best is None or score<best[0]:out[b]=(score, path+[(a,b,w)])
    if b in sides:
     key=(source,sides[b])
     best=winners.get(key)
     cost2=score+depth*.015
     if best is None or cost2<best[0]:winners[key]=(cost2,path+[(a,b,w)])
  new[source]=out
 paths=new
 if all((s,side) in winners for s in seeds for side in ('left','right')) and depth>=4:break
print("paths",len(winners))
assert len(winners)>=6
nodes={}; connections={}
def node(root,tier):
 e=nodes.get(root)
 if e is None:nodes[root]={"id":root,"tier":tier,"kind":("friendly" if root in seeds[:2] else "background" if root in seeds[2:] else sides.get(root,"relay"))}
 elif e['kind']=='relay':e['tier']=min(tier,e['tier'])
for (seed,side),(_,path) in winners.items():
 for i,(a,b,w) in enumerate(path):
  node(a,i)
  node(b,4 if b in sides else i+1)
  edge=connections.setdefault((a,b),{"from":a,"to":b,"synapses":w,"friendly":False,"background":False})
  edge["friendly" if seed in seeds[:2] else "background"]=True
types={row['root_id']:row['primary_type'] for row in rows('consolidated_cell_types') if row['root_id'] in nodes}
for k,v in nodes.items():v["label"]=types.get(k) or "Interneuron"
out={"dataset":"FlyWire FAFB v783","nodes":list(nodes.values()),"edges":list(connections.values())}
args.output.write_text(json.dumps(out,indent=2)+'\n')
print(len(nodes),len(connections))
