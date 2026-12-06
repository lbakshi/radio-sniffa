"""Sequential synthetic goal-relative memory with a target-RSSI stop rule."""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs
from validate_beacon import target_sample
from validate_pathway import norm,actual,control

def trial(seed, kind):
    rng=np.random.default_rng(seed)
    source,phase=scene(seed)
    goal=rng.uniform([1.,1.],[W-1,H-1]);origin=rng.uniform([1.,1.],[W-1,H-1])
    corner=np.array([goal[0],origin[1]]) if seed%2 else np.array([origin[0],goal[1]])
    path=np.vstack((np.linspace(origin,corner,13),np.linspace(corner,goal,13)[1:]))
    source[0]=goal
    pos=rng.uniform([.3,.3],[W-.3,H-.3],(16,2))
    pos=pos[np.linalg.norm(pos-goal,axis=1)>1.]
    train=inputs(path,source,phase,2.,np.random.default_rng(seed+53000),.25)
    near=np.repeat(goal[None,:],12,axis=0)
    far_point=goal+norm((origin-goal).reshape(1,2))[0]*min(1.,np.linalg.norm(origin-goal))
    calibration=target_sample(np.vstack((near,np.repeat(far_point[None,:],12,axis=0))),source,phase,2.,.25,np.random.default_rng(seed+80000))
    a=calibration[:12];b=calibration[12:];a=a[np.isfinite(a)];b=b[np.isfinite(b)]
    threshold=(np.median(a)+np.median(b))/2 if len(a)>=4 and len(b)>=4 and np.median(a)>np.median(b)+.35 else None
    sensor=np.random.default_rng(seed+95000)
    known=norm(goal[None,:]-path)
    labels=norm(np.diff(path,axis=0));mean_action=norm(labels.mean(axis=0,keepdims=True))[0]
    if kind in ('kc','shuffled'):
        graph=(actual if kind=='kc' else control)[0]
        def kc(x):
            x=np.asarray(graph.T@x.T).T;k=int(x.shape[1]*.05)
            ix=np.argpartition(x,-k,axis=1)[:,-k:];z=np.zeros_like(x);np.put_along_axis(z,ix,1,axis=1)
            return norm(z*(x>0))
        memory=kc(train)
    active=np.ones(len(pos),bool);correct=np.zeros(len(pos),bool);false=np.zeros(len(pos),bool);near_seen=np.zeros(len(pos),bool);streak=np.zeros(len(pos),int)
    for _ in range(180):
        if not active.any():break
        target=np.array([target_sample(pos,source,phase,2.,.25,sensor) for _ in range(3)])
        valid=np.isfinite(target).sum(axis=0)>=2
        median=np.sort(np.where(np.isnan(target),-np.inf,target),axis=0)[1]
        streak=np.where(active&valid&(median>threshold),streak+1,0) if threshold is not None else np.zeros(len(pos),int)
        stop=active&(streak>=3);close=np.linalg.norm(pos-goal,axis=1)<.7
        correct|=stop&close;false|=stop&~close;active&=~stop;near_seen|=close
        obs=inputs(pos,source,phase,2.,sensor,.25)
        if kind=='average':
            move=np.broadcast_to(mean_action,pos.shape).copy()
        else:
            if kind=='raw':
                shared=(obs[:,None,:12]>0)&(train[None,:,:12]>0);n=shared.sum(axis=2)
                error=np.sum(((obs[:,None,:12]-train[None,:,:12])*shared)**2,axis=2)/np.maximum(n,1)
                similarity=np.where(n>=3,-error,-np.inf)
            else:similarity=kc(obs)@memory.T
            idx=np.argsort(similarity,axis=1)[:,-4:];available=np.isfinite(np.take_along_axis(similarity,idx,axis=1))
            move=norm(np.sum(known[idx]*available[:,:,None],axis=1))
        enough=np.count_nonzero(obs[:,:12],axis=1)>=3
        pos=np.clip(pos+.14*move*(active&enough)[:,None],[0,0],[W,H])
    near_seen|=np.linalg.norm(pos-goal,axis=1)<.7
    return {'trials':len(pos),'correct':int(correct.sum()),'false':int(false.sum()),'timeout':int(active.sum()),
            'near_without_correct_stop':int((near_seen&~correct).sum()),'calibrated':threshold is not None}

if __name__=='__main__':
    for kind in ('kc','shuffled','raw','average'):
        rooms=[trial(seed,kind) for seed in range(5101,5111)]
        print(json.dumps({'kind':kind,**{k:sum(r[k] for r in rooms) for k in ('trials','correct','false','timeout','near_without_correct_stop','calibrated')},'per_room':rooms}),flush=True)
