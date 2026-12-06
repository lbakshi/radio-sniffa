"""Complete point-agent trajectories in the labeled synthetic-grid scenario."""
import json
import numpy as np
from validate_calibration import W,H,scene,train,signals
from validate_grid_bearing import average_scans
from validate_pathway import norm
from validate_descending import DescendingPathway
from validate_beacon import target_sample

def one_scan(pos,source,phase,rng):
    """One shared synthetic radio window for both steering and stopping."""
    rssi=signals(pos,source,phase)+rng.normal(0,2.,size=(len(pos),12))
    seen=rng.random((len(pos),12))>=.25
    out=np.zeros((len(pos),54))
    out[:,:12]=np.where(seen,np.clip((rssi+90)/35,0,1),0.)
    out[:,27:39]=np.where(seen,np.clip((rssi+70)/20,0,1),0.)
    return out,np.where(seen[:,0],rssi[:,0],np.nan)

def run(seed,kind,mode='multi'):
    if mode not in ('multi','single'):raise ValueError('Unknown sampling mode')
    rng=np.random.default_rng(seed);source,phase=scene(seed)
    goal=rng.uniform([1.,1.],[W-1,H-1]);source[0]=goal
    candidates=rng.uniform([.3,.3],[W-.3,H-.3],(200,2))
    distant=np.linalg.norm(candidates[:,None,:]-train[None,:,:],axis=2).min(axis=1)>=.35
    pos=candidates[distant & (np.linalg.norm(candidates-goal,axis=1)>1.)][:35].copy()
    x=average_scans(train,source,phase,np.random.default_rng(seed+53000));directions=norm(goal[None,:]-train)
    if kind in ('fly','shuffled'):
        net=DescendingPathway('flywire' if kind=='fly' else 'shuffled')
        memory=norm(net.transform(x));weights=np.linalg.solve(memory@memory.T+.05*np.eye(len(memory)),directions)
        def predict(q):return norm(norm(net.transform(q))@memory.T@weights)
    elif kind=='raw':
        def predict(q):
            distance=np.sum((q[:,None,:]-x[None,:,:])**2,axis=2);indices=np.argsort(distance,axis=1)[:,:4]
            return norm(directions[indices].mean(axis=1))
    else:
        average=norm(directions.mean(axis=0,keepdims=True))[0]
        def predict(q):return np.broadcast_to(average,(len(q),2))
    # Target identity and separately labeled near/far calibration are assumed.
    near=np.repeat(goal[None,:],12,axis=0);far=np.repeat((goal+np.array([1.,0.]))[None,:],12,axis=0)
    cv=target_sample(np.vstack((near,far)),source,phase,2.,.25,np.random.default_rng(seed+80000))
    a=cv[:12];b=cv[12:];a=a[np.isfinite(a)];b=b[np.isfinite(b)]
    threshold=(np.median(a)+np.median(b))/2 if len(a)>=4 and len(b)>=4 and np.median(a)>np.median(b)+.35 else None
    sensor=np.random.default_rng(seed+95000);stop_rng=np.random.default_rng(seed+145000)
    active=np.ones(len(pos),bool);good=np.zeros(len(pos),bool);bad=np.zeros(len(pos),bool);near_seen=np.zeros(len(pos),bool);streak=np.zeros(len(pos),int)
    for _ in range(180):
        if not active.any():break
        if mode=='single':
            q,v=one_scan(pos,source,phase,sensor);valid=np.isfinite(v)
        else:
            obs=np.array([target_sample(pos,source,phase,2.,.25,stop_rng) for _ in range(3)])
            valid=np.isfinite(obs).sum(axis=0)>=2;v=np.sort(np.where(np.isnan(obs),-np.inf,obs),axis=0)[1]
        eligible=active&valid&(v>threshold) if threshold is not None else np.zeros(len(pos),bool)
        streak=np.where(eligible,streak+1,0);stop=active&(streak>=3)
        close=np.linalg.norm(pos-goal,axis=1)<.7;near_seen|=active&close
        good|=stop&close;bad|=stop&~close;active&=~stop
        if mode=='multi':q=average_scans(pos,source,phase,sensor)
        move=predict(q);enough=np.count_nonzero(q[:,:12],axis=1)>=3
        pos=np.clip(pos+.14*move*(active&enough)[:,None],[0,0],[W,H]);near_seen|=active&(np.linalg.norm(pos-goal,axis=1)<.7)
    return {'trials':len(pos),'correct_stop':int(good.sum()),'false_stop':int(bad.sum()),
        'timeout':int(active.sum()),'near_without_correct_stop':int((near_seen&~good).sum()),'calibrated':threshold is not None}

if __name__=='__main__':
    for kind in ('fly','shuffled','raw','average'):
        rooms=[run(seed,kind) for seed in range(6101,6111)]
        print(json.dumps({'kind':kind,'rooms':len(rooms),**{k:sum(r[k] for r in rooms) for k in
          ('trials','correct_stop','false_stop','timeout','near_without_correct_stop','calibrated')},'per_room':rooms}),flush=True)
