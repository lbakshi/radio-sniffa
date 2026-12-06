"""Paired synthetic-flight trials with identical starting conditions and RNG."""
import json
from flybody_radio_loop import trial

if __name__ == '__main__':
    starts = [(1.5, 2.5), (3.5, 4.5), (5.5, 2.5), (7.5, 4.5)]
    runs = []
    for start in starts:
        for frozen in (False, True):
            result = trial(frozen=frozen, start=start, duration=.6)
            runs.append(result)
            print(json.dumps(result), flush=True)
    with open('outputs/pherom-prototype/flybody-radio-comparison.json', 'w') as f:
        json.dump({'results': runs, 'note': 'Synthetic stationary radio; low-level flight policy is not connectome-derived.'}, f, indent=2)
