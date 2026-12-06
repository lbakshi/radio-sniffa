# Graded activity in the fly-derived pathway

The original model sets the top 5% of Kenyon-cell activations to one and all others to zero. This is an engineered approximation, not a property proved by the anatomical graph. To test whether that binarization loses useful motor information, this variant keeps the same top-5% selection and graph but passes each selected cell's nonnegative input magnitude forward. Other modeled dynamics and the ridge readout remain unchanged.

Both tests use the same single simulated trajectory, teacher-controlled first 0.6 seconds, reference and wing-feedback mapping, and engineered wingbeat generator as the prior experiments. The teacher supplies all non-roll channels in the roll-only test; no teacher action is supplied after takeover in the all-action test.

| Graded readout condition | Time after takeover | Outcome |
| --- | ---: | --- |
| All 12 actions learned | 0.0610 s | Environment terminated below minimum height |
| Only two wing-roll actions learned | 0.1302 s | Environment terminated below minimum height |

Offline held-out action RMSE was 0.0543, against 0.0542 for the prior binary fly-derived wing-feedback readout on this same trajectory. The earlier binary all-action and roll-only runs lasted 0.0598 and 0.1534 seconds, respectively. These close, single-trajectory comparisons do not establish a significant difference or rule out other graded dynamics. The graded model is not a biological reconstruction, and neither test uses physical radio or a real drone.

Reproduce with [direct_motor_graded.py](direct_motor_graded.py); results: [direct-motor-graded.json](direct-motor-graded.json).
