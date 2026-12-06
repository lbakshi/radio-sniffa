# Testing an active signal gradient

A stationary transmitter can provide a spatial cue only when the receiver moves. This synthetic point-agent experiment tests a simple target-signal gradient separately from the fly model: at each position the follower moves 0.4 m toward each of four cardinal directions, samples the target there four times, returns, and then moves to the probe with the strongest median. It repeats this 20 times. The target's stable signal identity and a common orientation frame are supplied. There is no learned scent map, connectome, flight model, stopping rule, obstacle handling, or physical Seeed data in this experiment.

The synthetic room and target remain fixed. RSSI has 2 dB noise, 25% missing readings, and either independent noise or temporally correlated noise (lag-one AR coefficient 0.9). The negative control moves in the simulation but receives the target signal from its starting location, removing spatial information while preserving the paired noise and missing-sample sequence. Each condition uses the same 379 starts in 20 rooms; the metric is initial minus final distance to the true target. This distance is used only for evaluation.

| Noise | Input | Mean distance improvement | Starts ending closer |
| --- | --- | ---: | ---: |
| Independent | Spatial signal | 0.93 m | 295/379 |
| Independent | Frozen signal control | -0.12 m | 177/379 |
| Correlated | Spatial signal | 1.00 m | 294/379 |
| Correlated | Frozen signal control | -0.19 m | 159/379 |

The spatial signal helps in this simplified model, including under the chosen correlation setting. This is not evidence of real-radio homing or an advantage for fly wiring. The median physical travel was 72 m, even though the room is only 10 × 6.5 m, because of all the outward-and-return probes; 320 synthetic windows per start were requested and the median number heard was 240. At 0.2 seconds per window, the windows alone would take at least 64 seconds, without travel time; real BLE and Wi-Fi refresh behavior may take longer. This makes it a useful control or exploration primitive, not yet a practical follower.

Reproduce with [validate_correlated_gradient.py](validate_correlated_gradient.py). Individual results are in [correlated-gradient-results.json](correlated-gradient-results.json).
