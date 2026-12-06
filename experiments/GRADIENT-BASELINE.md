# Active target-signal search reference

This synthetic reference asks whether a simple search can follow the known stationary target's RSSI in the same ten scenes and 15 starts used by the flight concept. It does not use the leader's trail or fly wiring. The target's identity is assumed known, and the same leader-labeled near/far samples set the stop threshold.

At each position, the search visits four points 0.5 m away, measures the target, returns to the starting point after each probe, then moves toward the strongest reading. Room-boundary clipping and exact returns/headings are assumed. Each reading is a median of nine samples, requiring at least five to be present. A stop requires three such independently sampled medians above the threshold at one position. The simulation checks stops at the initial point and probe endpoints; it does not check continuously while traveling. Only the evaluator uses true target coordinates to grade a stop within 0.7 m. Forty probe cycles are allowed.

| Synthetic condition | Correct stops | False stops | Timeouts | Median travel | Median samples |
|---|---:|---:|---:|---:|---:|
| No measurement noise or missing readings | 5/150 | 12/150 | 133/150 | 180 m | 1,800 |
| 2 dB independent noise, 25% independent missing | 9/150 | 17/150 | 124/150 | 180 m | 1,800 |

These are not matched-cost comparisons to the other controllers: this baseline travels much farther, takes many more samples, uses only target RSSI, and checks stopping while stationary. The apparent improvement from noise is not evidence of a benefit; runs within a scene share geometry and are not independent. This particular greedy search is easily trapped by the synthetic field's multipath-like local maxima and room boundaries. It does not establish that all gradient searches would fail, or that real radio fields behave like this synthetic field.

At an idealized 0.2 seconds per sample, the median 1,800 samples alone would take at least six minutes, excluding movement and channel availability. The Seeed scanner's actual refresh, observation gaps and shared radio scheduling must be measured in a physical experiment.

Reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_gradient.py`. The saved output is `gradient-results.jsonl`. This is a simulation with perfect motion and a known transmitter; neither phone identification nor real-world navigation has been tested.
