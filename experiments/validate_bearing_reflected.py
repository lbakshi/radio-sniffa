"""Paired first-bearing experiment across four reflected route geometries."""
import json
from validate_bearing import run

if __name__ == '__main__':
    for kind in ('descending','shuffled_descending','flywire','shuffled','raw'):
        groups=[]
        for fx, fy in ((False, False), (True, False), (False, True), (True, True)):
            rooms=[run(seed, kind, 2., .25, fx, fy) for seed in range(1101, 1111)]
            n=sum(r['eligible'] for r in rooms)
            groups.append({'flip_x':fx, 'flip_y':fy, 'n':n,
                'mean_cosine':round(sum(r['cosine']*r['eligible'] for r in rooms if r['eligible'])/n, 3),
                'toward':sum(r['toward'] for r in rooms),
                'east_mean_cosine':round(sum(r['east_cosine']*r['eligible'] for r in rooms if r['eligible'])/n, 3),
                'east_toward':sum(r['east_toward'] for r in rooms),
                'leader_mean_cosine':round(sum(r['leader_cosine']*r['eligible'] for r in rooms if r['eligible'])/n, 3),
                'leader_toward':sum(r['leader_toward'] for r in rooms)})
        print(json.dumps({'controller':kind, 'groups':groups}), flush=True)
