"""Check scanner state bookkeeping; not a validation of its radio model."""
import numpy as np
import validate_sampling as v
from validate_calibration import scene
from validate_trail import goal
src,phase=scene(1001);src[0]=goal;positions=np.array([[1.,1.],[3.,2.]])
a=v.Scanner(2,44,src,phase,1);b=v.Scanner(2,44,src,phase,1)
for _ in range(20):
 x,usable=a.sample(positions);y,usable2=b.sample(positions)
 assert np.array_equal(x,y) and np.array_equal(usable,usable2),'sensor model must be reproducible'
 assert np.array_equal(usable,a.age==0),'TTL one must use only this window'
c=v.Scanner(2,44,src,phase,12)
for _ in range(20):
 _,usable=c.sample(positions);assert np.array_equal(usable,c.age<12)
old=v.Scanner.sample
v.Scanner.sample=lambda self,pos:(np.zeros((len(pos),54)),np.zeros((len(pos),12),bool))
for mode in ('descending','raw'):
 r=v.run(1001,mode,1);assert r['success']==0 and r['no_signal_steps']==r['total_steps']
v.Scanner.sample=old
print('PASS: deterministic sensor state, retention boundaries, and no-signal motion guard')
