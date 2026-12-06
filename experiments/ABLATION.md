# Does the current controller use the radio to choose a bearing?

This is a synthetic diagnostic of the first movement decision, not a flight or stopping test. Each of 20 seeded rooms has a stationary goal transmitter, independently drawn goal and leader origin, one of two L-shaped trail orientations, and up to 32 independently drawn off-goal starts. The leader's 25 simulated trail samples and movement directions train each controller. The room has 2 dB independent measurement noise and 25% independent missing observations.

For each eligible start, the same trained controller is evaluated with its actual reading and with the reading from the previous start in a cyclic permutation. The permutation guarantees a different sampled location, but it can still be nearby and share a similar fingerprint. The action-only reference always chooses the leader's mean recorded direction. All methods use the same starts and goal in each room. Goal coordinates are used only to evaluate the initial command.

| Controller | Correct reading mean cosine | Other location's reading | Mean leader direction |
|---|---:|---:|---:|
| Fly-wired through descending neurons | 0.377 | 0.377 | 0.378 |
| Shuffled descending wiring | 0.390 | 0.381 | 0.378 |
| Fly-wired central complex | 0.361 | 0.346 | 0.378 |
| Shuffled central complex | 0.404 | 0.383 | 0.378 |
| Raw radio features | 0.365 | 0.334 | 0.378 |

Each result covers the same 598 eligible starts from 20 rooms. Cosine 1 is straight toward the goal, 0 is perpendicular, and -1 is directly away. For the fly descending controller, 441 of 598 initial commands had a positive component toward the goal with the correct reading, versus 447 with another start's reading and 444 for the action-only reference. These counts are correlated within rooms and do not establish a significance level.

This particular fly-derived descending model shows **no detectable improvement from the correct fingerprint in this experiment**, and its behavior is consistent with a strong influence from the leader's action labels. It does not prove that all fly-derived models or radio methods fail. The imperfect differences for other controllers are exploratory, not a demonstrated advantage: there are only 20 rooms, one wiring shuffle and one synthetic radio model. Since positions and trail endpoints share the room, the leader's mean heading can itself predict goal direction somewhat. Also, the simulated fingerprint does not reproduce measured Wi-Fi channel scheduling or real multipath.

The original follower is therefore a visualization of a concept, not evidence of RF navigation. A stronger follow-up would test many route shapes, multiple shuffled graphs and sensor mappings, repeated readings at each location, and independent real measured locations. The requested static-source constraint remains intact; the simulated follower moves relative to stationary sources.

Reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_ablation.py`. Aggregate and per-room results are in `ablation-results.jsonl`.
