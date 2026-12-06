"""Check target RSSI is not clipped and absent signals fail closed."""
import numpy as np
from validate_beacon import target_sample,threshold_from_leader,environment
from validate_calibration import inputs
from validate_trail import goal

src,phase=environment(801);phase[0]=-(goal[0]*1.7+goal[1]*1.3)
points=np.vstack((goal,goal+[.1,0.]));raw=target_sample(points,src,phase,0,0,np.random.default_rng(1));features=inputs(points,src,phase,0,np.random.default_rng(1))[:,0]
assert np.all(features==1),features
assert raw[0]!=raw[1] and np.all(raw>-55),raw
assert threshold_from_leader(src,phase,0,1,np.random.default_rng(1)) is None
print('PASS: raw target RSSI remains distinct where old normalized features clip; fully missing target fails closed')
