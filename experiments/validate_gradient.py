"""Synthetic stationary-target active-search reference, not a drone controller."""
import json
import numpy as np
from validate_beacon import environment, target_sample, threshold_from_leader
from validate_calibration import W, H
from validate_trail import starts, goal

ACTIONS = np.array([[1., 0.], [0., 1.], [-1., 0.], [0., -1.]])

def run(seed, noise=2., missing=.25):
    src, phase = environment(seed)
    threshold = threshold_from_leader(src, phase, noise, missing, np.random.default_rng(seed+80000))
    rng = np.random.default_rng(seed+195000)
    results = []
    for start in starts:
        pos = start.copy()
        distance = 0.
        readings = 0
        outcome = 'timeout'

        def sample(point):
            nonlocal readings
            # At least five of nine samples; absent advertisements are not zero RSSI.
            values = target_sample(np.repeat(point[None, :], 9, axis=0), src, phase, noise, missing, rng)
            readings += len(values)
            values = values[np.isfinite(values)]
            return float(np.median(values)) if len(values) >= 5 else None

        def reached(value, point):
            # Three independent nine-sample aggregates at one point.
            if threshold is None or value is None or value <= threshold:
                return False
            second, third = sample(point), sample(point)
            return second is not None and third is not None and second > threshold and third > threshold

        for _ in range(40):
            here = sample(pos)
            if reached(here, pos):
                outcome = 'correct_stop' if np.linalg.norm(pos-goal) < .7 else 'false_stop'
                break
            probes = np.clip(pos[None, :] + ACTIONS*.5, [0, 0], [W, H])
            scores = []
            stopped = False
            for probe in probes:
                travel = float(np.linalg.norm(probe-pos))
                distance += travel
                score = sample(probe)
                if reached(score, probe):
                    pos = probe.copy()
                    outcome = 'correct_stop' if np.linalg.norm(pos-goal) < .7 else 'false_stop'
                    stopped = True
                    break
                distance += travel  # physically return to the same origin
                scores.append(-np.inf if score is None else score)
            if stopped:
                break
            if not np.isfinite(scores).any():
                continue
            # Even if every probe is worse, explore the least-bad direction.
            nxt = probes[int(np.argmax(scores))]
            distance += float(np.linalg.norm(nxt-pos))
            pos = nxt.copy()
        results.append((outcome, distance, readings))
    return results

if __name__ == '__main__':
    for noise, missing in ((0., 0.), (2., .25)):
        per = [run(seed, noise, missing) for seed in range(1101, 1111)]
        flat = [r for room in per for r in room]
        print(json.dumps({'noise_db': noise, 'missing_probability': missing,
            'trials': len(flat), 'correct_stop': sum(r[0]=='correct_stop' for r in flat),
            'false_stop': sum(r[0]=='false_stop' for r in flat),
            'timeout': sum(r[0]=='timeout' for r in flat),
            'median_travel_m': round(float(np.median([r[1] for r in flat])), 1),
            'median_readings': int(np.median([r[2] for r in flat])),
            'per_room': [[sum(r[0]==k for r in room) for k in ('correct_stop','false_stop','timeout')] for room in per]}), flush=True)
