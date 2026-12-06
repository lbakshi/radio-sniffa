"""Check capture-level split, recognition and lack of identifying output."""
import json
from evaluate_positions import evaluate,label_shuffle_check

def capture(label,split,identifiers):
    return {'label':label,'split':split,'windows':[{'signals':{x:-55 for x in identifiers}} for _ in range(8)]}

if __name__=='__main__':
    assert label_shuffle_check(['A','B'],['A','B'])=={'arrangements':2,'at_least_observed':1,'fraction':.5}
    assert label_shuffle_check(['A','A'],['A','A']) is None
    assert label_shuffle_check([None]*13,['A','B']*6+['A']) is None
    a=['BLE:privateA1','BLE:privateA2','BLE:privateA3']
    b=['BLE:privateB1','BLE:privateB2','BLE:privateB3']
    data={'captures':[capture('A','teach',a),capture('B','teach',b),
       capture('A','test',a),capture('B','test',b),capture('C','test',['BLE:unseen'])]}
    result=evaluate(data)
    assert result['held_out_captures']==3 and result['held_out_unseen_labels']==1
    assert result['results']['raw']=={'correct':2,'wrong':0,'unclassified':1}
    for kind in ('fly_kenyon','shuffled_kenyon'):
        assert result['results'][kind]=={'correct':2,'wrong':0,'unclassified':1}
        assert result['label_shuffle'][kind] is not None
    assert not result['selective_results']['raw']['available']
    for outcome in result['results'].values():assert sum(outcome.values())==3
    output=json.dumps(result)
    assert 'privateA' not in output and 'privateB' not in output and 'unseen' not in output.replace('held_out_unseen_labels','')
    data['captures'].extend([capture('A','teach',a),capture('B','teach',b),capture('C','test',a+b)])
    guarded=evaluate(data)['selective_results']['raw']
    assert guarded['available'] and guarded['correct']==2 and guarded['wrong']==0 and guarded['unclassified']==2
    print('PASS: held-out recognition, teaching-only guard, missing-signal abstention, aggregate-only output')
