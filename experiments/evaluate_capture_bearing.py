"""Offline held-out bearing check for labeled Seeed captures; aggregate output."""
import json,sys
from collections import Counter
import numpy as np
from live_circuit import LiveEncoder
from validate_pathway import norm,actual,control
from validate_live_repeatability import kc_codes

def evaluate(session,geometry):
 positions=geometry.get('positions');goal_label=geometry.get('goal')
 if not isinstance(positions,dict) or goal_label not in positions:raise ValueError('Geometry needs positions and a goal label.')
 coords={}
 for label,point in positions.items():
  v=np.asarray(point,dtype=float)
  if v.shape!=(2,) or not np.isfinite(v).all():raise ValueError('Every position must be two finite coordinates.')
  coords[label]=v
 goal=coords[goal_label];captures=session.get('captures',[])
 train=[c for c in captures if c.get('split')=='teach' and c.get('windows') and c.get('label') in coords]
 test=[c for c in captures if c.get('split')=='test' and c.get('windows')]
 if len({c['label'] for c in train})<2 or not test or goal_label not in {c['label'] for c in train}:raise ValueError('Need teaching at the goal and another mapped position, plus a held-out test.')
 enc=LiveEncoder();_,meta=enc.encode([w for c in train for w in c['windows']])
 if enc.mapping is None:raise ValueError('Too few taught signals.')
 def features(c):
  x,m=enc.encode(c['windows']);return x[0],m['present']>=3
 a=[features(c) for c in train];b=[features(c) for c in test]
 valid_train=[i for i,(_,v) in enumerate(a) if v]
 if len({train[i]['label'] for i in valid_train})<2 or goal_label not in {train[i]['label'] for i in valid_train}:raise ValueError('Need a usable taught goal and another location.')
 X=np.array([a[i][0] for i in valid_train]);trainlabels=[train[i]['label'] for i in valid_train];Z=np.array([v for v,_ in b])
 # Direction labels use only taught coordinates. True test coordinates are for scoring.
 taught_dirs=norm(np.array([goal-coords[label] for label in trainlabels]));mean_dir=norm(taught_dirs.mean(axis=0,keepdims=True))[0]
 truth=np.zeros((len(test),2));scorable=np.zeros(len(test),bool)
 for i,c in enumerate(test):
  if c['label'] not in coords:continue
  v=goal-coords[c['label']];length=float(np.linalg.norm(v))
  if length>1e-9:truth[i]=v/length;scorable[i]=True
 result={}
 for name,transform in [('raw',lambda v:v),('fly_kenyon',lambda v:kc_codes(v,actual[0])),('shuffled_kenyon',lambda v:kc_codes(v,control[0]))]:
  T=norm(transform(X));Q=norm(transform(Z));sim=Q@T.T;pred=np.zeros((len(test),2));valid=np.zeros(len(test),bool)
  for i in range(len(test)):
   if not b[i][1] or np.linalg.norm(Q[i])<1e-10:continue
   high=float(sim[i].max());choices={trainlabels[j] for j in range(len(trainlabels)) if abs(sim[i,j]-high)<1e-10}
   if len(choices)!=1:continue
   label=next(iter(choices));direction=goal-coords[label];length=np.linalg.norm(direction)
   if length<=1e-9:continue
   pred[i]=direction/length;valid[i]=True
  eligible=valid&scorable;indices=np.flatnonzero(eligible)
  def summarize(commands,idx):
   if not len(idx):return {'count':0,'mean_cosine':None,'toward':0}
   c=np.sum(commands*truth[idx],axis=1)
   return {'count':len(idx),'mean_cosine':round(float(np.mean(c)),4),'toward':int((c>0).sum())}
  actual_result=summarize(pred[indices],indices)
  wrong=summarize(pred[np.roll(indices,1)],indices) if len(indices)>=2 else {'count':0,'mean_cosine':None,'toward':0}
  mean=summarize(np.broadcast_to(mean_dir,(len(indices),2)),indices)
  result[name]={'classified_and_scorable':len(indices),'unscorable_or_unclassified':len(test)-len(indices),'actual':actual_result,'other_test_reading':wrong,'mean_taught_direction':mean}
 return {'teaching_captures':len(train),'held_out_captures':len(test),'mapped_signals':meta['mapped'],'results':result,
  'note':'Coordinates and goal are supplied; heading frame is assumed. Held-out labels are used only for scoring. No phone identity, autonomous movement, or calibrated confidence is established. Results omit labels, coordinates and signal IDs.'}
if __name__=='__main__':
 if len(sys.argv)!=3:sys.exit('Usage: python3 evaluate_capture_bearing.py SESSION.json GEOMETRY.json')
 try:
  with open(sys.argv[1]) as f:session=json.load(f)
  with open(sys.argv[2]) as f:geometry=json.load(f)
  print(json.dumps(evaluate(session,geometry),indent=2))
 except (OSError,ValueError,KeyError,TypeError) as e:sys.exit('Cannot evaluate: '+str(e))
