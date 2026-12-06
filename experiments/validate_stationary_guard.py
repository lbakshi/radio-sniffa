"""Uncontrolled same-stream null, with balanced arbitrary label permutations."""
import itertools,json,secrets,sys
from collections import Counter
from capture_positions import collect
from evaluate_positions import evaluate

def analyze(blocks):
    # First four blocks are teaching, later four are held out. Each labeling
    # assigns two A and two B labels, producing 6x6 correlated comparisons.
    labelings=list(itertools.combinations(range(4),2));summary={}
    for left in labelings:
        for right in labelings:
            captures=[]
            for i,block in enumerate(blocks):
                group=left if i<4 else right;idx=i if i<4 else i-4
                captures.append({**block,'label':'A' if idx in group else 'B','split':'teach' if i<4 else 'test'})
            result=evaluate({'captures':captures})
            for name,value in result['selective_results'].items():
                target=summary.setdefault(name,{'available':0,'accepted':0,'matches':0,'rejected':0,'matching_count_histogram':Counter()})
                if not value['available']:continue
                target['available']+=1;target['accepted']+=value['correct']+value['wrong']
                target['matches']+=value['correct'];target['rejected']+=value['unclassified']
                target['matching_count_histogram'][str(value['correct'])]+=1
    return summary

if __name__=='__main__':
    key=secrets.token_bytes(32);blocks=[]
    for i in range(8):
        print('Collecting block',i+1,'of 8',file=sys.stderr,flush=True)
        c=collect('block','teach',key,duration=4.)
        if not c['windows']:raise RuntimeError('No fresh scanner windows; control invalid.')
        blocks.append(c)
    print(json.dumps({'condition':'same live receiver stream, arbitrary time-block labels; physical stationarity unverified',
      'window_counts':[len(c['windows']) for c in blocks],'permutation_pairs':36,
      'results':analyze(blocks),'warning':'36 comparisons reuse eight blocks and are not independent observations'},indent=2))
