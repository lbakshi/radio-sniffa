# Goal-relative trail memory

This experiment labels the leader's recorded trail points with their known coordinates and the goal's coordinate. For each follower radio reading, the controller selects four similar trail fingerprints and averages their stored directions to the goal. It does not receive the follower's actual position. A physical setup would need a consistent coordinate frame and heading for the leader; this information is assumed in the simulation, not extracted from the Seeed's radio measurements.

The test uses 20 new synthetic rooms, independent random follower starts and the same wrong-location-fingerprint control as [ABLATION.md](ABLATION.md). The first two variants use an engineered FlyWire Kenyon-cell encoding and a shuffled wiring control; the third matches raw radio features. The fly-descending row is the existing separate controller and does not use this coordinate-label method. All rows have 612 eligible starts.

| First-bearing controller | Correct fingerprint: mean cosine | Wrong-location fingerprint | Leader's mean direction |
|---|---:|---:|---:|
| Fly-wired goal-relative memory | 0.279 | 0.241 | 0.271 |
| Shuffled goal-relative memory | 0.287 | 0.247 | 0.271 |
| Raw goal-relative memory | 0.299 | 0.256 | 0.271 |
| Earlier fly-descending readout | 0.282 | 0.258 | 0.271 |

For the fly-wired goal-relative memory, 413/612 correct-input commands had a component toward the goal, versus 399/612 with the wrong-location input. The action-only reference had 429/612. Mean cosine and this count measure different things; neither establishes a reliable bearing. The first three results are modestly higher with the correct fingerprint, but nearby starts can have similar fingerprints, starts are correlated within 20 rooms, and the controls show no specific advantage for biological wiring. Synthetic sources and independent sample noise do not establish real-world performance. We have not tested sequential movement or goal stopping with this new method.

## Complete simulated runs

We also tested the position-memory variants in ten newly seeded rooms, with 151 off-goal starts in total. At each step, the controller takes a fresh simulated fingerprint, retrieves four trail memories, and moves 0.14 m in their average goal-relative direction. It assumes perfect heading and movement in an obstacle-free room. The target's identity is supplied. A separate detector uses a leader-labeled near point and a point up to 1 m away to set an RSSI threshold; each decision takes three readings and requires three successive positive decisions to stop. All ten rooms calibrated under this rule. Ground truth scores a stop as correct only within 0.7 m; lack of a stop after 180 steps is a timeout.

| Movement rule | Correct stop | False stop | Timeout | Entered goal area without correct stop |
|---|---:|---:|---:|---:|
| Fly-wired Kenyon memory | 2/151 | 8/151 | 141/151 | 20/151 |
| Shuffled Kenyon memory | 2/151 | 7/151 | 142/151 | 20/151 |
| Raw radio memory | 1/151 | 2/151 | 148/151 | 24/151 |
| Mean leader direction | 3/151 | 10/151 | 138/151 | 16/151 |

Near-pass counts overlap the false-stop and timeout columns; a near pass is not success. All controllers use the same target stop rule and random seed per room, but noise is sampled during different trajectories and therefore does not mean identical physical readings. Many runs may fail for reasons other than the stopping rule, and the model supplies stronger assumptions than the real setup. These results do not demonstrate usable flight or a fly-wiring advantage. Run `OPENBLAS_NUM_THREADS=1 python3 validate_position_runs.py`; per-room results are saved in `position-run-results.jsonl`.

The coordinate labels represent additional supervision beyond merely detecting a scent trail. A potentially useful next test is to repeat the method using independent readings at measured locations and compare movement decisions with wrong-location and action-only controls. The current results do not show that a single straight trail uniquely localizes a follower elsewhere in the room.

Reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_position_ablation.py`. Room-level results are in `position-ablation-results.jsonl`.
