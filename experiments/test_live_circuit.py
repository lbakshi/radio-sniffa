"""Verify radio feature privacy, frozen mapping and real-graph trace."""
import json,numpy as np
from live_circuit import LiveEncoder,forward
from validate_descending import DescendingPathway
ids=['BLE:private-a','BLE:private-b','WIFI:private-c','WIFI:private-d']
history=[{'signals':{ids[j]:-42-i-j for j in range(4) if (i+j)%4!=0}} for i in range(20)]
encoder=LiveEncoder();x,meta=encoder.encode(history);assert x.shape==(1,54) and meta['mapped']==4 and meta['present']==4
original=encoder.mapping.copy();encoder.encode(list(reversed(history))+[{'signals':{'BLE:new-private-id':-20}}]);assert encoder.mapping==original
trace=forward(x);actual=DescendingPathway('flywire').transform(x)[0]
assert np.allclose(trace['dn_values'],actual,atol=1e-8) and trace['kc_active']>0
assert all(k not in json.dumps({'trace':trace,'meta':meta}) for k in ids)
z=forward(np.zeros((1,54)));assert z['kc_active']==z['dn_nonzero']==0 and not any(z['dn_values'])
print('PASS: frozen mapping, no identifier in output, graph equivalence, and zero-input guard')
