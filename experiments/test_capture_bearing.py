"""Synthetic held-out checks for the real-capture bearing evaluator."""
import json
from test_evaluate_positions import capture
from evaluate_capture_bearing import evaluate
A=['BLE:privateA1','BLE:privateA2','BLE:privateA3'];B=['BLE:privateB1','BLE:privateB2','BLE:privateB3'];G=['BLE:privateG1','BLE:privateG2','BLE:privateG3']
session={'captures':[capture('A','teach',A),capture('B','teach',B),capture('G','teach',G),capture('A','test',A),capture('B','test',B),capture('unknown','test',['BLE:privateUnknown'])]}
geometry={'goal':'G','positions':{'A':[0,1],'B':[1,0],'G':[1,1]}}
r=evaluate(session,geometry)
for name in ('raw','fly_kenyon','shuffled_kenyon'):
 x=r['results'][name];assert x['actual']['count']==2 and x['actual']['mean_cosine']==1 and x['actual']['toward']==2
 assert x['other_test_reading']['mean_cosine']==0 and x['unscorable_or_unclassified']==1
assert 'private' not in json.dumps(r)
try:evaluate(session,{'goal':'missing','positions':{}});raise AssertionError('Missing goal accepted')
except ValueError:pass
print('PASS: held-out bearing, shifted-input control, missing signal, and aggregate-only output')
