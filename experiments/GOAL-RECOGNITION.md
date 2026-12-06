# Can the follower recognize the destination and stop?

The earlier pathway test counted a success when the simulated follower passed near the goal, using the simulator's known position. It did not give the follower a way to know when to stop. This experiment adds a radio-only goal detector and evaluates its decisions without passing the goal position to the running detector.

## Detector

At teaching time, the simulated leader collects six radio readings at the destination and records the scents along its path. For each candidate location, the detector compares three new, independently sampled radio observations with the stored destination scents and uses their median similarity. At least two of the three readings must contain three usable signal-strength channels. The decision threshold is the 95th percentile of scores at labeled leader-path points more than 1.5 m from the destination. The leader's coordinates are used to select those calibration examples; at runtime the detector sees radio readings and the saved scent templates, not its position.

The fly-wired version compares activity after the matched FlyWire pathway; the shuffled control uses the same layers rewired with degree-preserving swaps. The raw baseline compares only signal-strength channels present in both the observation and a destination template. These are engineered recognition rules, not a reconstructed biological goal-detection circuit.

A point test places the detector at 40 positions within 0.6 m of the destination and 120 positions more than 1.5 m away in each of ten independent synthetic rooms. This samples the detector at isolated positions; it is not the probability of a false stop over an entire journey. Under 2 dB Gaussian noise and 25% independently missed signals, the fly-wired detector recognized **144/400 near samples** and mistakenly flagged **142/1,200 far samples**. The raw baseline recognized **218/400** near samples and falsely flagged **115/1,200** far samples. Starts and observations within the same room are correlated, and the area between 0.6 m and 1.5 m was excluded from this isolated-position test. Other conditions and room counts are saved in `goal-results.jsonl`.

## Moving follower

The same detector is attached to the simulated movement policy. A stop is correct only if the follower's actual position is within 0.7 m at the moment it stops. The true position is used **only to score that stop and generate simulated sensor readings**. A stop outside that radius is counted as false; it includes the 0.7–1.5 m region not included in the isolated-position false-alarm test. A timeout means it did not stop in 180 steps. Three samples form one detection decision. We compare stopping on the first positive decision with requiring three consecutive positive decisions while continuing to move.

| Radio condition and rule | Correct stops | False stops | Timeouts |
|---|---:|---:|---:|
| Fly wiring, no noise, one positive | 5/150 | 141/150 | 4/150 |
| Fly wiring, no noise, three consecutive positives | 28/150 | 102/150 | 20/150 |
| Fly wiring, noise + missing signals, one positive | 4/150 | 144/150 | 2/150 |
| Fly wiring, noise + missing signals, three consecutive positives | 5/150 | 100/150 | 45/150 |
| Shuffled wiring, noise + missing signals, three positives | 4/150 | 47/150 | 99/150 |
| Raw fingerprints, noise + missing signals, three positives | 15/150 | 106/150 | 29/150 |

The 150 runs are 15 starting points in each of ten synthetic rooms, not 150 independent rooms. In the noisy three-confirmation fly-wired test, **39 runs passed within the goal radius without making a correct stop**. That count can include runs that later falsely stopped or timed out; it is not an additional outcome category. Per-room results and all conditions are in `stopping-results.jsonl`.

Repeated exposure to even modest false-match rates can produce many false stops. Requiring three consecutive positive decisions reduces them in this experiment but also creates more timeouts and missed stops. Results are sensitive to the threshold, signal model, route, exact 0.7 m definition and the arbitrary number of confirmations. The threshold and confirmation choices are exploratory, and the independent dropouts and Gaussian noise do not reproduce the actual ESP32 scanning schedule. The test assumes fixed sources, perfect heading, no obstacles and instantaneous observations; it is not physical flight or a real-room result.

**Conclusion:** this goal recognizer is not reliable enough for the proposed demo. Do not use it as an autonomous-flight stop condition. A better study needs distinct held-out real-world samples, off-trail and near-goal examples during calibration, realistic temporal correlations and radio dropout, separate identification of the stationary phone's signal, and a stopping policy evaluated end-to-end against false stops and misses.

## Reproduce

With Python, NumPy and SciPy installed, run in this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_stop.py
OPENBLAS_NUM_THREADS=1 python3 validate_stopping_run.py
OPENBLAS_NUM_THREADS=1 python3 test_stop.py
```

`test_stop.py` checks that an all-empty input cannot match and that basic neural similarity has the expected ordering. It does not establish goal-recognition accuracy. The newer browser simulation instead uses a different experimental stop cue based on a known synthetic target transmitter; it does not use the whole-scene goal detector evaluated here.
