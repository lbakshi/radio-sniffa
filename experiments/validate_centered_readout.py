"""Paired test of centering descending-neuron activity before trail readout."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_pathway import norm
from validate_descending import DescendingPathway


def trial(seed):
    rng=np.random.default_rng(seed); source,phase=scene(seed)
    goal=rng.uniform([1.,1.],[W-1,H-1]); origin=rng.uniform([1.,1.],[W-1,H-1])
    corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
    path=np.vstack([np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]])
    source[0]=goal
    starts=rng.uniform([.3,.3],[W-.3,H-.3],(32,2));starts=starts[np.linalg.norm(starts-goal,axis=1)>1.]
    tr=inputs(path,source,phase,2.,np.random.default_rng(seed+53000),.25)
    obs=inputs(starts,source,phase,2.,np.random.default_rng(seed+95000),.25)
    labels=norm(np.diff(path,axis=0));labels=np.vstack((labels,[0.,0.]))
    net=DescendingPathway('flywire');train=norm(net.transform(tr));test=norm(net.transform(obs))
    perm=np.roll(np.arange(len(starts)),1);truth=norm(goal[None,:]-starts)
    eligible=(np.count_nonzero(obs[:,:12],axis=1)>=3);eligible &= eligible[perm]
    results={}
    for mode in ('baseline','centered'):
        if mode=='baseline':
            x=train;q=test; y=labels; offset=np.zeros(2)
        else:
            center=train.mean(axis=0);x=train-center;q=test-center
            offset=labels.mean(axis=0);y=labels-offset
        weights=np.linalg.solve(x@x.T+.05*np.eye(len(x)),y)
        output=norm((q@x.T)@weights+offset)
        for variant,command in [('actual',output),('wrong',output[perm])]:
            cosine=(command*truth).sum(axis=1)[eligible]
            results[mode+'_'+variant]=float(cosine.mean())
    results['pairwise_train_cosine']=float(((train@train.T).sum()-len(train))/(len(train)*(len(train)-1)))
    results['n']=int(eligible.sum())
    return results

if __name__=='__main__':
    for name,seeds in [('previous',range(2101,2121)),('new',range(3101,3121))]:
        rooms=[trial(i) for i in seeds];n=sum(r['n'] for r in rooms)
        keys=['baseline_actual','baseline_wrong','centered_actual','centered_wrong','pairwise_train_cosine']
        print(json.dumps({'set':name,'n':n,'rooms':len(rooms),'means':{k:sum(r[k]*r['n'] for r in rooms)/n for k in keys},'per_room':rooms}),flush=True)
