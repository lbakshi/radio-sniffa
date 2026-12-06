"""Feature and missing-signal checks, not proof of navigation."""
import numpy as np
import validate_multiscan as m
v=np.full((3,2,12),np.nan);v[:,:,0]=np.array([[-45.,-35.],[-45.,-35.],[-45.,-35.]])
a=m.encode(v,'contrast_single');b=m.encode(v,'wide_single')
assert a[0,0]==a[1,0]==1.0 and b[0,0]<b[1,0]<1.0
empty=np.full((3,2,12),np.nan)
for encoding in m.ENCODINGS:assert not np.any(m.encode(empty,encoding))
r,valid=m.target_reading(empty);assert not valid.any()
old=m.samples;m.samples=lambda pos,*args,**kwargs:np.full((3,len(pos),12),np.nan)
for mode in ('descending','shuffled_descending','raw'):
 result=m.run(1301,mode,'wide_three');assert result['success']==result['false_stop']==0 and result['timeout']==result['trials']
m.samples=old
print('PASS: strong-signal range, missing-data handling and no-input movement/stop guards')
