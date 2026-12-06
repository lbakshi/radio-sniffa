"""Synthetic labeled grid: does the correct radio fingerprint improve bearing?"""
import json
import numpy as np
from validate_calibration import W,H,scene,inputs,train
from validate_pathway import norm
from validate_descending import DescendingPathway

def average_scans(points,source,phase,rng,count=8):
    scans=np.stack([inputs(points,source,phase,2.,rng,.25) for _ in range(count)])
    present=scans[:,:,:12]>0
    number=present.sum(axis=0)
    out=np.zeros((len(points),54))
    out[:,:12]=scans[:,:,:12].sum(axis=0)/np.maximum(number,1)
    out[:,27:39]=scans[:,:,27:39].sum(axis=0)/np.maximum(number,1)
    return out

def run(seed,kind):
    rng=np.random.default_rng(seed);source,phase=scene(seed)
    goal=rng.uniform([1.,1.],[W-1,H-1]);source[0]=goal
    candidates=rng.uniform([.3,.3],[W-.3,H-.3],(200,2))
    distant=np.linalg.norm(candidates[:,None,:]-train[None,:,:],axis=2).min(axis=1)>=.35
    candidates=candidates[distant & (np.linalg.norm(candidates-goal,axis=1)>1.)][:35]
    assert len(candidates)>=10
    x=average_scans(train,source,phase,np.random.default_rng(seed+53000))
    z=average_scans(candidates,source,phase,np.random.default_rng(seed+95000))
    goal_vectors=norm(goal[None,:]-train);truth=norm(goal[None,:]-candidates)
    average=norm(goal_vectors.mean(axis=0,keepdims=True))[0]
    if kind=='raw_nearest':
        def predict(query):
            distance=np.sum((query[:,None,:]-x[None,:,:])**2,axis=2)
            idx=np.argsort(distance,axis=1)[:,:4]
            return norm(goal_vectors[idx].mean(axis=1))
    else:
        net=DescendingPathway('flywire' if kind=='fly' else 'shuffled')
        memory=norm(net.transform(x));weights=np.linalg.solve(memory@memory.T+.05*np.eye(len(memory)),goal_vectors)
        def predict(query):return norm(norm(net.transform(query))@memory.T@weights)
    actual=predict(z);wrong=predict(np.roll(z,1,axis=0))
    def metrics(v):
        cosine=np.sum(v*truth,axis=1)
        return {'mean':float(cosine.mean()),'toward':int((cosine>0).sum())}
    return {'n':len(candidates),'correct_fingerprint':metrics(actual),'wrong_fingerprint':metrics(wrong),
      'mean_heading':metrics(np.broadcast_to(average,truth.shape))}

if __name__=='__main__':
    for kind in ('fly','shuffled','raw_nearest'):
        rooms=[run(seed,kind) for seed in range(6101,6111)];n=sum(r['n'] for r in rooms)
        print(json.dumps({'kind':kind,'rooms':len(rooms),'tests':n,
          'summary':{k:{'mean_cosine':round(sum(r[k]['mean']*r['n'] for r in rooms)/n,3),
             'toward':sum(r[k]['toward'] for r in rooms)} for k in ('correct_fingerprint','wrong_fingerprint','mean_heading')},
          'per_room':rooms}),flush=True)
