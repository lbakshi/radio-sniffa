# Hybrid raw and fly-derived motor readouts

This test combines the bounded raw-feedback and bounded fly-derived ridge readouts. Both are trained on the first 0.6 seconds of the same teacher-controlled synthetic trajectory. After that warmup, no teacher action is supplied: the raw readout controls the selected wing channels and the fly-derived readout controls the rest. The scripted flight reference and Flybody's separate wingbeat generator remain active; the radio field and sensory mapping are synthetic and engineered.

| Raw-feedback action channels | Time after takeover | Outcome |
| --- | ---: | --- |
| Left/right wing roll only | 0.0778 s | Environment terminated below minimum height |
| All six wing-joint actions | 0.1862 s | Environment terminated below minimum height |

Neither produced out-of-range actions. For context, the bounded raw readout controlling all 12 actions lasted 0.1800 s in the prior matched setup, and bounded fly-derived control of all actions lasted 0.0628 s. The six-wing hybrid is therefore similar to the raw-only baseline in this one trial; it is not evidence of a fly-wiring benefit or sustained flight. The earlier roll-only test that completed used the teacher for all other channels, explaining why its setup differs from this one.

This is one initial state and one reference trajectory, with a privileged teacher for warmup and an engineered wingbeat generator throughout. It is not an independently validated controller, biological reconstruction, real Seeed navigation, or physical drone test.

Reproduce with [direct_motor_hybrid.py](direct_motor_hybrid.py); results: [direct-motor-hybrid.json](direct-motor-hybrid.json).
