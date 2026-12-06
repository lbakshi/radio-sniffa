# A known stationary transmitter as the goal cue

The previous goal detector compared the entire radio scene with a destination fingerprint. Your proposed demonstration is more specific: identify a phone-related signal and look for that signal. This experiment simulates that narrower assumption. It is not yet a measurement of the iPhone.

## Setup

Each synthetic room contains 12 stationary emitters; emitter 0 is explicitly placed at the taught goal and its identity is given to the stop detector. The simulated leader records the same L-shaped trail, radio observations and movement directions. A follower starts elsewhere and uses the FlyWire-derived sensory-to-central-complex pathway and a learned motor readout to move. The target's known channel is used separately for stopping; the stop rule is **not** an extracted fly circuit. Shuffled-wiring and raw-feature movement policies are evaluated with the same target-signal stop rule.

For calibration, the simulated leader is assumed to know and label two locations: the goal and a point roughly 0.89 m before it on the trail. It collects 12 readings at each; a threshold halfway between the two median target RSSIs is used only when both have at least four observations and the goal measurement is sufficiently stronger. This is a generous assumption: knowing the target identity and collecting calibrated near/far measurements are not yet solved for the actual phone. If the calibration is missing or reversed, the detector does not stop on a target signal.

During following, the detector takes three target-signal samples at each decision and requires at least two valid readings. We compare stopping after one positive decision with requiring three consecutive positives while the follower continues moving. A stop is scored correct only within 0.7 m of the target; any stop outside that radius is false. Ground-truth position is used to generate the synthetic radio field and to score a decision, not by the follower to decide or stop.

## The clipping issue

The previous movement feature transformation clips strong readings to its maximum: for example, distinct RSSI values above −55 dBm both become 1.0. In the first target-cue test this made the near and far calibration readings indistinguishable, so the conservative calibration correctly declined to produce a threshold in all ten noiseless rooms. That result was caused by the input representation, not evidence that a target signal has no range information.

This version retains **unclipped target RSSI in dBm** for the separate stop cue. The movement policy still uses the previous clipped 54-feature input. `test_beacon.py` checks that two strong target readings remain distinct on the stop path and that a completely missing target cannot be calibrated.

## Results

Ten new synthetic stationary-source rooms were used, with 15 starts per room. Counts are correlated within rooms and do not amount to 150 independent environments. All ten scenes produced a usable simulated near/far calibration. The motion policy has perfect heading, no inertia, no walls and instantaneous radio observations; source strength follows the simple synthetic model. A successful stop is not evidence of physical flight or real-room range accuracy.

| Movement controller and target stop rule | Correct stops | False stops | Timeouts |
|---|---:|---:|---:|
| Fly-wired, ideal signals, 1 positive | 25/150 | 47/150 | 78/150 |
| Shuffled wiring, ideal signals, 1 positive | 37/150 | 40/150 | 73/150 |
| Raw-feature movement, ideal signals, 1 positive | 20/150 | 59/150 | 71/150 |
| Fly-wired, 2 dB noise + 25% missing, 1 positive | 23/150 | 79/150 | 48/150 |
| Fly-wired, 2 dB noise + 25% missing, 3 positives | 12/150 | 53/150 | 85/150 |
| Shuffled wiring, noise + missing, 3 positives | 14/150 | 48/150 | 88/150 |
| Raw-feature movement, noise + missing, 3 positives | 17/150 | 45/150 | 88/150 |

In the noisy fly-wired three-confirmation runs, 27 followers crossed into the goal radius without making a correct stop; those are included among the false stops and timeouts, not additional trials. The complete one- and three-confirmation results and room counts are in `beacon-results.jsonl`.

The direct target cue changes the problem and avoids the strong-signal clipping bug, but it still produces substantial false stops and misses in this simplified model. The fly-derived movement controller did not show a convincing advantage over the matched controls. No precise phone location, real goal detection, or physical homing has been demonstrated.

## Next evidence

The useful real test is to identify a persistent phone-related transmitter, record its unclipped RSSI at labeled positions with the Seeed, and evaluate the threshold on separately collected positions and sessions. BLE address rotation, a 5 GHz-only hotspot, 2.4 GHz channel scheduling, body blocking and orientation can each invalidate the simulated assumptions. Those measurements were not collected for this experiment.

## Reproduce

With Python, NumPy and SciPy installed, from this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_beacon.py
OPENBLAS_NUM_THREADS=1 python3 test_beacon.py
```

The test checks feature clipping and all-missing calibration handling; it does not validate range accuracy. The newer browser visualizer implements this experimental target-RSSI cue; it remains a synthetic concept, not a physical stop controller.
