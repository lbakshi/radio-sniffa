# A nearest-memory alternative

The previous fly-descending controller's first bearing barely changed when given another location's radio fingerprint. This experiment tries an explicit associative memory: record the leader's radio features and next movement direction at each of 25 trail positions; at a follower start, compare the current fingerprint to the recorded fingerprints; average the next directions of the four closest matches. It selects a direction, not a full route or a stopping decision.

We compared raw overlapping radio features with an engineered sparse representation using the FlyWire projection-neuron-to-Kenyon-cell edges and a degree-preserving shuffled version of those edges. Four-neighbor averaging, the input mapping, sparse activation and direction readout are model choices, not measured fly computations. This model uses the mushroom-body input graph; it does not include the downstream descending pathway.

Evaluation uses 20 new synthetic room seeds, with the same varied L-shaped leader paths and paired wrong-location-fingerprint control described in [ABLATION.md](ABLATION.md). All rows use the same 611 eligible starts; the earlier 598-start experiment used a different seed set. Higher mean cosine means a closer initial direction to the goal.

| Controller | Current fingerprint | Another start's fingerprint | Leader's mean direction |
|---|---:|---:|---:|
| Fly-wired Kenyon memory | 0.257 | 0.243 | 0.276 |
| Shuffled Kenyon memory | 0.255 | 0.232 | 0.276 |
| Raw radio nearest memory | 0.242 | 0.238 | 0.276 |
| Earlier fly-descending readout | 0.295 | 0.284 | 0.276 |

There is a small descriptive difference between correct and mismatched fingerprints, but the nearest-memory variants did not beat the action-only baseline on mean cosine, and the shuffled network shows a similar difference. These starts share 20 rooms, and one wiring shuffle and fixed hyperparameters cannot establish a general effect. The wrong-location fingerprint can originate close to the true position. We have not tested a sequential follower with this nearest-memory rule, measured travel, or a reliable stopping rule. No real iPhone identification or real-location navigation is implied.

Run `OPENBLAS_NUM_THREADS=1 python3 validate_memory_ablation.py`; per-room values are in `memory-ablation-results.jsonl`. The construction and comparison code is in `validate_ablation.py`.
