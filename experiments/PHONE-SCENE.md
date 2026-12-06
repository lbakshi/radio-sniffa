# A stationary phone-like target in the simulation

This scene brings the simulation closer to the requested demonstration: one synthetic transmitter is fixed at the goal, the leader records a trail, and the follower starts elsewhere. The simulation supplies the target transmitter's **known, stable signal identity**. It does not establish which real BLE or Wi-Fi signal is the iPhone.

## How it works

- The leader's 25 synthetic trail observations and recorded movement directions train the controller. The default controller passes radio features through same-release FlyWire olfactory projection, Kenyon, mushroom-body output, central-complex and direct descending-neuron connectivity. A trained artificial readout maps activity to 2D movement. It is not a complete fly flight circuit.
- The simulator places synthetic transmitter 0 at the destination. The follower is given that transmitter's identifier, not its coordinates. The rest of the sources remain fixed in the synthetic room.
- The leader is assumed to provide 12 readings at the target and 12 at a labeled point about 0.89 m before it. If the target is not observed often enough or the near/far medians are not distinguishable, the detector does not get a threshold. This calibration is an assumption, not something established for the real phone.
- During a run the follower samples the target's **unclipped RSSI** three times per decision. At least two must be available. Three consecutive positive decisions trigger a stop while the simulated follower is moving. The goal detector is an engineered threshold rule, not a fly circuit.
- Only after a stop does the simulator use the actual position to score it as inside or outside a 0.7 m goal radius. The policy does not receive that position. A run without a stop after 180 steps is a timeout.

The viewer's white square marks the simulated target transmitter, and the white dotted circle is the evaluator's goal area. The orange path shows follower movement, the gold path is the leader's recording, and the green marks are other fixed synthetic emitters. A near pass is not automatically a successful stop.

## Paired synthetic test

Ten new rooms and 15 off-goal starts per room were tested under ideal signal conditions and under independent 2 dB Gaussian noise plus 25% independent missing observations. All ten scenes produced a threshold in this run. The table below is the noisy condition; every row uses the same target stop rule and source scenes.

| Movement controller | Correct stops | False stops | Timeouts |
|---|---:|---:|---:|
| Fly-wired through descending neurons | 12/150 | 24/150 | 114/150 |
| Degree-preserving shuffled descending pathway | 19/150 | 21/150 | 110/150 |
| Fly-wired to central complex | 18/150 | 23/150 | 109/150 |
| Raw radio features with learned readout | 19/150 | 22/150 | 109/150 |

In the first row, 29 runs passed within the goal radius but did not make a correct stop; those are included in the false-stop and timeout totals. Starts within a room are correlated. One shuffled graph, one signal-to-neuron mapping, one artificial radio field and one threshold do not justify a claim of a biological advantage. The independent noise and missingness model does not match the Seeed's measured channel schedule. The room has perfect shared heading, no walls, no inertia, no true drone flight and no observation latency.

`phone-scene-results.jsonl` contains all ideal and noisy conditions and per-room counts. The threshold rule frequently misses the goal or stops early even though the simulation grants it a known target and calibration. This is a concept demonstration, not a dependable navigation or stop controller.

## Viewer and tests

Run `OPENBLAS_NUM_THREADS=1 python3 demo_server.py` and open http://127.0.0.1:8767. It requires Python, NumPy and SciPy; it does not need the physical Seeed. One visual run uses individual synthetic random samples, while the table summarizes batch runs, so noisy trajectories are not expected to match batch runs sample for sample.

`python3 test_demo.py` checks that all 15 **noiseless** individual visual episodes for each controller agree with the batch benchmark's correct-stop, false-stop and timeout counts; it also verifies that the target is at the goal, a stop came from a target reading above threshold, and scoring matches the final position. `python3 validate_phone_scene.py` reproduces the benchmark. These are software checks and synthetic outcomes, not physical validation.

The remaining real-world steps include reliably identifying an iPhone-related transmitter, collecting independent labeled radio samples, establishing heading or movement estimation, and testing recovery and stopping on a hand-carried device before considering a real aircraft.
