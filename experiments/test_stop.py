"""Goal detector unit checks; these do not prove reliable navigation."""
import numpy as np
import validate_stop as detector

class Identity:
 def transform(self,x): return x
old=detector.inputs
detector.inputs=lambda positions,*a,**kw:np.zeros((len(positions),54))
s,valid=detector.scan(np.zeros((4,2)),None,None,0,1,np.random.default_rng(1),Identity(),'raw',np.ones((2,54)))
assert not valid.any() and np.all(np.isneginf(s)), 'empty radio input must not trigger a match'
detector.inputs=old
# Similar neural representations should score higher than orthogonal ones.
target=np.array([[1.,0.],[1.,0.]])
scores=detector.score(np.array([[1.,0.],[0.,1.]]),target,'flywire')
assert scores[0]>scores[1] and np.all(np.isfinite(scores))
print('PASS: no-signal guard and goal similarity ordering')
