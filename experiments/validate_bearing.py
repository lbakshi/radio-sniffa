"""Initial bearing only, with held-out start positions and no stop detector."""
import json
import numpy as np
from validate_beacon import environment
from validate_calibration import inputs, W, H
from validate_trail import route, starts, goal
from validate_pathway import Pathway, norm
from validate_descending import DescendingPathway

def run(seed, kind, noise=2., missing=.25, flip_x=False, flip_y=False):
    source, phase = environment(seed)
    def reflect(p):
        p = p.copy()
        if flip_x: p[..., 0] = W-p[..., 0]
        if flip_y: p[..., 1] = H-p[..., 1]
        return p
    path, test_starts, target = reflect(route), reflect(starts), reflect(goal)
    source[0] = target
    train_rng = np.random.default_rng(seed + 53000)
    test_rng = np.random.default_rng(seed + 95000)
    if kind == 'descending': net = DescendingPathway('flywire')
    elif kind == 'shuffled_descending': net = DescendingPathway('shuffled')
    else: net = Pathway(kind)
    train = norm(net.transform(inputs(path, source, phase, noise, train_rng, missing)))
    labels = np.diff(path, axis=0)
    labels /= np.maximum(np.linalg.norm(labels, axis=1, keepdims=True), 1e-9)
    labels = np.vstack((labels, [0., 0.]))
    weights = np.linalg.solve(train @ train.T + .05*np.eye(len(train)), labels)
    observation = inputs(test_starts, source, phase, noise, test_rng, missing)
    valid = np.count_nonzero(observation[:, :12], axis=1) >= 3
    move = norm(norm(net.transform(observation)) @ train.T @ weights)
    valid &= np.linalg.norm(move, axis=1) > 1e-8
    toward = norm(target[None, :] - test_starts)
    cosine = np.sum(move*toward, axis=1)
    # A fixed eastward heading is useful here: the goal lies east of all starts.
    east = toward[:, 0]
    mean_leader = norm(labels.mean(axis=0, keepdims=True))[0]
    leader_cosine = toward @ mean_leader
    return {'eligible': int(valid.sum()), 'total': len(test_starts),
            'cosine': float(np.mean(cosine[valid])) if valid.any() else None,
            'toward': int(np.sum(cosine[valid] > 0)),
            'east_cosine': float(np.mean(east[valid])) if valid.any() else None,
            'east_toward': int(np.sum(east[valid] > 0)),
            'leader_cosine': float(np.mean(leader_cosine[valid])) if valid.any() else None,
            'leader_toward': int(np.sum(leader_cosine[valid] > 0))}

if __name__ == '__main__':
    for noise, missing in ((0., 0.), (2., .25)):
        for kind in ('descending','shuffled_descending','flywire','shuffled','raw'):
            rooms = [run(seed, kind, noise, missing) for seed in range(1101, 1111)]
            eligible = sum(r['eligible'] for r in rooms)
            print(json.dumps({'controller':kind, 'noise_db':noise, 'missing_probability':missing,
                'eligible':eligible, 'total':sum(r['total'] for r in rooms),
                'mean_cosine':round(sum(r['cosine']*r['eligible'] for r in rooms if r['eligible'])/eligible, 3),
                'toward':sum(r['toward'] for r in rooms),
                'east_mean_cosine':round(sum(r['east_cosine']*r['eligible'] for r in rooms if r['eligible'])/eligible, 3),
                'east_toward':sum(r['east_toward'] for r in rooms), 'per_room':rooms}), flush=True)
