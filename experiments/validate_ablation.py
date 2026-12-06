"""Does the initial bearing depend usefully on the current radio fingerprint?"""
import json
import numpy as np
from validate_calibration import W, H, scene, inputs
from validate_pathway import Pathway, norm, actual, control
from validate_descending import DescendingPathway

def trial(seed, kind):
    rng=np.random.default_rng(seed)
    source, phase=scene(seed)
    # Draw a goal, an unrelated start to the demonstration, and an L corner.
    goal=rng.uniform([1.,1.],[W-1,H-1]); origin=rng.uniform([1.,1.],[W-1,H-1])
    corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
    path=np.vstack([np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]])
    source[0]=goal
    starts=rng.uniform([.3,.3],[W-.3,H-.3],(32,2))
    starts=starts[np.linalg.norm(starts-goal,axis=1)>1.0]
    # Cyclic shift guarantees every query is paired with a different location.
    permutation=np.roll(np.arange(len(starts)),1)
    train=inputs(path,source,phase,2.,np.random.default_rng(seed+53000),.25)
    obs=inputs(starts,source,phase,2.,np.random.default_rng(seed+95000),.25)
    labels=np.diff(path,axis=0);labels=norm(labels);labels=np.vstack((labels,[0.,0.]))
    if kind in ('raw_nearest','kc_nearest','kc_shuffled_nearest','raw_position','kc_position','kc_shuffled_position'):
        if kind in ('raw_nearest','raw_position'):
            shared=(obs[:,None,:12]>0)&(train[None,:,:12]>0)
            count=shared.sum(axis=2)
            error=np.sum(((obs[:,None,:12]-train[None,:,:12])*shared)**2,axis=2)/np.maximum(count,1)
            similarity=np.where(count>=3,-error,-np.inf)
        else:
            graph=(actual if kind in ('kc_nearest','kc_position') else control)[0]
            def kc(x):
                x=np.asarray(graph.T@x.T).T
                top=np.argpartition(x,-int(x.shape[1]*.05),axis=1)[:,-int(x.shape[1]*.05):]
                z=np.zeros_like(x);np.put_along_axis(z,top,1,axis=1)
                return norm(z*(x>0))
            similarity=kc(obs)@kc(train).T
        # Each training position votes with its recorded next direction.
        idx=np.argsort(similarity,axis=1)[:,-4:]
        selected=np.take_along_axis(similarity,idx,axis=1)
        available=np.isfinite(selected)
        if kind.endswith('_position'):
            # The stored trail is labeled with goal-relative coordinates.
            # No test-position coordinates are supplied to the controller.
            known_direction=norm(goal[None,:]-path)
            output=norm(np.sum(known_direction[idx]*available[:,:,None],axis=1))
        else:
            output=norm(np.sum(labels[idx]*available[:,:,None],axis=1))
    else:
        if kind=='descending': net=DescendingPathway('flywire')
        elif kind=='shuffled_descending': net=DescendingPathway('shuffled')
        else: net=Pathway(kind)
        memory=norm(net.transform(train))
        weights=np.linalg.solve(memory@memory.T+.05*np.eye(len(memory)),labels)
        output=norm(norm(net.transform(obs))@memory.T@weights)
    valid=(np.count_nonzero(obs[:,:12],axis=1)>=3)&(np.linalg.norm(output,axis=1)>1e-8)
    eligible=valid&valid[permutation]
    truth=norm(goal[None,:]-starts)
    average=norm(labels.mean(axis=0,keepdims=True))[0]
    result={}
    for name,command in [('actual',output),('wrong_location',output[permutation]),('average_leader',np.broadcast_to(average,output.shape))]:
        cosine=np.sum(command*truth,axis=1)[eligible]
        result[name]={'mean':float(cosine.mean()), 'toward':int((cosine>0).sum())}
    result['n']=int(eligible.sum())
    return result

if __name__=='__main__':
    for kind in ('descending','shuffled_descending','flywire','shuffled','raw'):
        rooms=[trial(seed,kind) for seed in range(2101,2121)]
        total=sum(r['n'] for r in rooms)
        print(json.dumps({'controller':kind,'rooms':len(rooms),'trials':total,
          'summary':{name:{'mean_cosine':round(sum(r[name]['mean']*r['n'] for r in rooms)/total,3),
             'toward':sum(r[name]['toward'] for r in rooms)} for name in ('actual','wrong_location','average_leader')},
          'per_room':rooms}),flush=True)
