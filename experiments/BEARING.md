# Initial direction in the synthetic room

This check separates the first movement command from the target stop detector. The controller is trained on the synthetic leader's 25 trail readings and the leader's recorded movement directions, exactly as in the phone-scene model. It then receives fresh observations at 15 off-trail starting positions in each of ten synthetic rooms. We compare the first command with the direct geometric direction to the goal; geometry is used for evaluation, not supplied as a test input.

For noisy measurements (2 dB independent noise and 25% independent missing observations), all 150 readings had sufficient observations to produce a command:

| Controller | Commands with a component toward the goal | Mean cosine to goal |
|---|---:|---:|
| Fly-wired through descending neurons | 150/150 | 0.908 |
| Shuffled descending pathway | 150/150 | 0.920 |
| Fly-wired central complex | 150/150 | 0.874 |
| Shuffled central complex | 149/150 | 0.859 |
| Raw features | 150/150 | 0.856 |
| Always move east | 150/150 | 0.840 |

A cosine of 1 is directly toward the goal; 0 is perpendicular. These results do not establish reliable navigation: a favorable first step is not a route, an appropriate stop, or proof of correct position. The fixed east baseline is strong because the target is east of all starts. The leader's path also mostly heads east and north, so the learned readout can partly exploit this shared geometry instead of decoding location. Rooms share the same route and starts; the 150 tests are not 150 independent rooms. One fly wiring, one shuffle and one signal-to-neuron assignment are insufficient to establish a biological advantage. The lower reliability of complete runs is reported in [PHONE-SCENE.md](PHONE-SCENE.md).

## Reflected routes and an action-only baseline

To probe the geometry issue, we reflected the trail, goal and starts horizontally and vertically, retrained on each reflected trail, and sampled new radio values in the same ten seeded scenes. This creates four related configurations, not four independent experimental datasets. A stronger no-radio baseline simply repeats the normalized average of the leader's recorded directions. Its mean cosine was **0.927** in every reflection, with 150/150 commands having a component toward the goal. The fly-wired descending controller scored **0.907–0.913** across reflections; the shuffled descending controller scored **0.920–0.932**. In three of four configurations the action-only baseline outscored both descending controllers; in the fourth the shuffled control narrowly exceeded it. This does not show that the radio input provides useful bearing information beyond the leader's directions.

The next meaningful comparison should vary leader route *shape*, goal and starts independently, retrain only on each leader trail, and directly ablate radio observations against an action-only baseline. Real bearing evidence additionally requires independently labeled receiver locations and consistent heading; no such physical locations were collected here. The reflected results and settings are in `bearing-reflected-results.jsonl`, reproducible with `OPENBLAS_NUM_THREADS=1 python3 validate_bearing_reflected.py`.

Reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_bearing.py`; full per-room counts and ideal-signal results are in `bearing-results.jsonl`.
