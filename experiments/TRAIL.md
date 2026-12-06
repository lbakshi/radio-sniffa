# Testing the actual radio-trail idea

The earlier simulation taught an action at a dense grid of room coordinates. That was easier than the proposed demonstration: a leader should record a trail, and a follower should start elsewhere with only radio observations. This experiment tests a narrower, more faithful version of that story in simulated stationary radio fields.

## Shared setup

A leader takes 25 observations along an L-shaped path, ending at a goal. Twelve radio emitters are fixed in each synthetic room. The follower begins at one of 15 positions away from the goal. Ten rooms are generated independently; the leader's route is recorded separately in each room. Every method gets the same route and radio field. Within each trial, each method gets the same random seed for synthetic noise and missing-data masks, though diverging trajectories mean their readings differ.

A follower measures synthetic radio input and can move in a 2D plane. It is **not given its position or the goal's position when deciding where to move**. The simulator uses the true position to generate sensor values and evaluate whether it got within 0.7 m of the goal. It uses perfect motion and heading, no obstacles, no altitude, and no actual flight dynamics. These are optimistic assumptions.

The fly variant maps radio features onto a published 440 × 54 adult fly olfactory-input matrix, calibrates responses using only leader observations, and applies a top-22-cell activation rule. The control independently shuffles each cell's input weights while preserving its input count and weight multiset. A third control directly compares observed signal-strength features and ignores features missing in either sample. All three use the same path-following rule in each experiment. A simple guard prevents movement when fewer than three of the first 12 normalized input features are nonzero; that conflates a missing signal with a sufficiently weak clipped signal. An all-zero-input check produced no movement and no false successes. This guard applies to these experiments, not the older browser prototype.

## Experiment 1: seek the next scent

`validate_trail.py` attempts to recognize the most likely route sample, maintains a monotonically increasing estimate of progress, then probes in four directions to seek a later scent. Each probe assumes it can move out 0.3 m and return perfectly before committing to a 0.25 m step; these are actual physical movements in the proposed interpretation, not four simultaneous sensors. The numerical experiment samples the corresponding positions directly. It is allowed 80 decision cycles. The progress estimator can jump ahead incorrectly; it is an engineered memory rule, not an identified fly circuit.

| Condition | Fly wiring | Shuffled wiring | Missing-aware raw fingerprints |
|---|---:|---:|---:|
| No sensor noise or missed signals | 0/150 | 1/150 | 1/150 |
| 2 dB noise + 25% independently missed signals | 13/150 | 23/150 | 3/150 |

The artificial noise sometimes changes the chosen direction and lets the point wander out of local traps; the higher noisy rate should not be interpreted as noise improving biological navigation. The method does not establish the original demo.

## Experiment 2: learn what the leader did at each scent

`validate_imitation.py` records a 2D movement direction alongside each leader scent. At inference, the follower matches its current scent to the saved examples and combines their recorded movement directions to choose a step. No leader or follower coordinate is passed to that decision. This requires a shared orientation or heading reference between leader and follower; the current Seeed alone has not been shown to provide one. The saved directions are engineered movement labels, not an extracted fly motor pathway.

| Condition | Fly wiring | Shuffled wiring | Missing-aware raw fingerprints |
|---|---:|---:|---:|
| No sensor noise or missed signals | 48/150 | 53/150 | 67/150 |
| 2 dB noise + 25% independently missed signals | 62/150 | 64/150 | 54/150 |

Each run allows up to 180 × 0.14 m commanded steps. The results count whether the simulated point ever passed within 0.7 m of the goal; **the follower does not independently detect the goal and stop**. A single shuffled matrix and ten synthetic rooms are not enough to establish a statistical difference. Noise and dropout are simplifications; the reported improvement under noise is not a reliable real-world effect. Results vary considerably by room.

## What this means for the concept

The imitation approach gives a more concrete demo than the initial grid-trained policy: a single board can record a path's radio observations and externally supplied movement directions, and a software follower can try to replay those directions from a different start. The current code does not establish dependable navigation or a benefit from the particular fly wiring. It also cannot tell whether the follower is on the left or right of the trail just from a single omnidirectional radio reading.

Before claiming a working physical demo, the next evidence must include a real static-emitter route with independent repeat scans, a way to record or supply consistent headings, an off-path recovery strategy, a goal-recognition rule that does not use ground-truth coordinates, and comparison against conventional baselines. Hardware tests and flight remain unverified.

## Reproduce

With Python and NumPy installed, from this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_trail.py
OPENBLAS_NUM_THREADS=1 python3 validate_imitation.py
```

The committed `trail-results.jsonl` and `imitation-results.jsonl` contain aggregate and per-room counts. The equations for simulated radio propagation are intentionally simple and have not been calibrated to the real room or board.
