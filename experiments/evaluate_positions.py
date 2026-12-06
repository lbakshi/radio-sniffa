"""Evaluate held-out labeled Seeed visits; output aggregate counts only."""
import json,math,sys
from collections import Counter
import numpy as np
from live_circuit import LiveEncoder
from validate_pathway import norm,actual,control
from validate_live_repeatability import kc_codes
from validate_descending import DescendingPathway

def label_shuffle_check(predictions,truth,limit=5000):
    """Exact multiset relabelings of held-out truths, preserving label counts."""
    counts=Counter(truth);n=len(truth)
    if n<2 or len(counts)<2 or n>12:return None
    total=math.factorial(n)
    for count in counts.values():total//=math.factorial(count)
    if total>limit:return None
    observed=sum(p==t for p,t in zip(predictions,truth) if p is not None)
    arrangement=[None]*n;at_least=0;seen=0
    def visit(i):
        nonlocal at_least,seen
        if i==n:
            seen+=1
            score=sum(p==t for p,t in zip(predictions,arrangement) if p is not None)
            at_least+=score>=observed
            return
        for label in counts:
            if counts[label]:
                counts[label]-=1;arrangement[i]=label;visit(i+1);counts[label]+=1
    visit(0)
    return {'arrangements':seen,'at_least_observed':at_least,'fraction':round(at_least/seen,4)}

def evaluate(session):
    captures=session.get('captures',[])
    train=[x for x in captures if x.get('split')=='teach' and x.get('windows')]
    test=[x for x in captures if x.get('split')=='test' and x.get('windows')]
    labels={x['label'] for x in train}
    if len(labels)<2 or not test:raise ValueError('Need teaching captures at two or more labels and at least one test capture.')
    encoder=LiveEncoder()
    _,mapping=encoder.encode([w for c in train for w in c['windows']])
    if encoder.mapping is None:raise ValueError('Fewer than three signals across teaching captures.')
    def encode(c):
        f,meta=encoder.encode(c['windows'])
        return f[0],meta['present']>=3
    tr=[encode(c) for c in train];te=[encode(c) for c in test]
    usable=[i for i,(_,ok) in enumerate(tr) if ok]
    if len({train[i]['label'] for i in usable})<2:raise ValueError('Need at least three taught signals in captures for two labels.')
    x=np.array([tr[i][0] for i in usable]);y=[train[i]['label'] for i in usable]
    z=np.array([q for q,_ in te]);majority=Counter(y).most_common(1)[0][0]
    metrics={};selective={};shuffle_checks={}
    representations=(
      ('raw',lambda v:v),
      ('fly_kenyon',lambda v:kc_codes(v,actual[0])),
      ('shuffled_kenyon',lambda v:kc_codes(v,control[0])),
      ('fly_descending',DescendingPathway('flywire').transform),
      ('shuffled_descending',DescendingPathway('shuffled').transform))
    for name,transform in representations:
        a=norm(transform(x));b=norm(transform(z))
        counts=Counter(y);threshold=None
        if min(counts.values())>=2 and all(np.linalg.norm(row)>1e-10 for row in a):
            # Leave one teaching visit out; keep the least similar positive pair.
            # This is an empirical guard, not a validated false-accept guarantee.
            sim=a@a.T
            positive=[max(sim[i,j] for j in range(len(y)) if j!=i and y[j]==y[i]) for i in range(len(y))]
            threshold=float(min(positive))
        scores=b@a.T;correct=wrong=unknown=0
        accepted_correct=accepted_wrong=rejected=0;predictions=[None]*len(test)
        for i,c in enumerate(test):
            if not te[i][1] or np.linalg.norm(b[i])<1e-10:unknown+=1;rejected+=1;continue
            best=float(scores[i].max());choices={y[j] for j in range(len(y)) if abs(scores[i,j]-best)<1e-10}
            if len(choices)!=1:unknown+=1;rejected+=1;continue
            predictions[i]=next(iter(choices));hit=predictions[i]==c['label']
            if hit:correct+=1
            else:wrong+=1
            if threshold is None or best+1e-10<threshold:rejected+=1
            elif hit:accepted_correct+=1
            else:accepted_wrong+=1
        metrics[name]={'correct':correct,'wrong':wrong,'unclassified':unknown}
        shuffle_checks[name]=label_shuffle_check(predictions,[c['label'] for c in test])
        selective[name]={'available':threshold is not None,'threshold':round(threshold,6) if threshold is not None else None,
          'correct':accepted_correct,'wrong':accepted_wrong,'unclassified':rejected}
    return {'teaching_captures':len(train),'usable_teaching_captures':len(usable),
       'teaching_locations':len(set(y)),'held_out_captures':len(test),
       'held_out_unseen_labels':sum(c['label'] not in set(y) for c in test),
       'majority_baseline_correct':sum(c['label']==majority for c in test),
       'mapped_signals':mapping['mapped'],'results':metrics,'selective_results':selective,'label_shuffle':shuffle_checks,
       'note':'Nearest taught capture plus an experimental teaching-only guard; no validated novelty detection. Labels and signal identities omitted.'}

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Usage: python3 evaluate_positions.py /path/to/session.json')
    try:
        with open(sys.argv[1]) as f:data=json.load(f)
        print(json.dumps(evaluate(data),indent=2))
    except (OSError,ValueError,KeyError,TypeError) as e:sys.exit('Cannot evaluate: '+str(e))
