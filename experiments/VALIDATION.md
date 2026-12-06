# Stationary-source simulation: exploratory validation

This is a numerical check of the concept, not a result from the physical Seeed or a real room. Run `OPENBLAS_NUM_THREADS=1 python3 validate_static.py` from any directory. It requires Python and NumPy. Results are also saved in `validation-results.txt`.

## Setup

Each of ten deterministic 10 m × 6.5 m synthetic rooms contains 12 stationary emitters. A model assigns their signals a made-up distance falloff plus spatial fluctuations. There are no walls, body occlusion, advertisements, address rotation, receiver orientation, noise or flight dynamics. Each room is taught separately from 66 labeled positions; 67 distinct starts per room are tested after excluding starts within 1 m of the goal. Distinct does not mean widely separated: one test point lies only about 5 cm from a teaching point. A simulated follower takes up to 180 steps of 0.14 m; reaching within 0.7 m of the goal counts as success. The controller learns goal-directed vectors derived from the known training coordinates.

All three encoders see the same signal features and are trained on the same room data. The fly encoder uses the 440 × 54 synapse-count matrix and a top-22-cell activation rule. The shuffled control independently permutes each row's weights, preserving each Kenyon cell's weight multiset and input count. The raw baseline uses the radio features directly. Each encoder is paired either with a nearest-pattern readout (KNN) or a linear ridge readout. Inputs are tested under a standard and a more contrast-sensitive transformation. The contrast transformation was explored during development; these are not blinded hyperparameter evaluations.

This standalone Python experiment is a **separate implementation** of the concept, not a bit-for-bit replay of the browser simulation. In particular it uses different shuffled weights, exact top-22 selection, different synthetic emitters and no sensor noise.

## Success rates

| Input transform and readout | Fly wiring | Shuffled wiring | Raw fingerprints |
|---|---:|---:|---:|
| Standard, nearest pattern | 23.4% | 36.7% | 64.9% |
| Standard, linear ridge | 34.9% | 43.6% | 38.2% |
| Contrast-sensitive, nearest pattern | 44.3% | 51.2% | 75.8% |
| Contrast-sensitive, linear ridge | 43.6% | 54.5% | 47.9% |

These are averages over 670 starts per configuration. Even in a favorable model without measurement noise, the present fly-wired approach did not beat its shuffled control, and performance depended strongly on the input transform and readout. In some configurations raw fingerprints performed substantially better. This does not show that fly wiring cannot help; it means **this implementation has not demonstrated that it helps**.

## Next meaningful validation

1. Gather time-separated real radio readings at known locations with static emitters and record missing readings and orientation. Avoid evaluating solely on the readings used to teach the model.
2. Reserve spatially separated test locations and independent collection sessions. Report angular error, success rate, uncertainty and no-match cases rather than only a single success percentage.
3. Compare with multiple degree-preserving shuffled matrices and raw-signal baselines. Report accuracy, latency and memory on the same hardware.
4. Verify whether the selected phone-related signal persists; do not infer phone identity or location from a near/far RSSI change alone.
5. If a candidate policy succeeds in simulation, test sequential suggestions using the hand-carried board before considering aircraft. A two-dimensional, instantaneous-motion point model is not evidence of safe flight.

A follow-up experiment tested training-time calibration of individual Kenyon cell activations and added artificial signal noise. See [CALIBRATION.md](CALIBRATION.md); this did not establish an advantage over shuffled wiring.
