# Motor prediction at different circuit layers

This follows [DIRECT-MOTOR-FEASIBILITY.md](DIRECT-MOTOR-FEASIBILITY.md). A fresh one-second, teacher-controlled synthetic flight supplies 1,000 examples; the first 600 milliseconds train a separate ridge readout and the last 400 milliseconds test it. The input combines synthetic RF and body feedback mapped by hand to fly-circuit input slots. No model controls the body in this test. Errors are RMSE over the 12 normalized, clipped teacher actions.

| Readout input | Fly-derived pathway | Shuffled pathway |
| --- | ---: | ---: |
| Kenyon-cell layer | 0.0760 | 0.0765 |
| Mushroom-body outputs | 0.0602 | 0.0648 |
| Central-complex layer | 0.6071 | 0.0575 |
| Descending layer | 0.0532 | 0.0558 |

A constant training-mean action scores 0.0508; a raw-input readout scores 0.0088. In this one test, none of the engineered circuit-layer readouts beats the constant baseline. The large central-complex error indicates poor extrapolation for this particular readout and split, not evidence that biological neurons lack motor information. Inputs are standardized from training data, and ridge strength scales with layer width; no readout hyperparameters or sensory mappings were optimized. The 1,000 adjacent observations are correlated samples of one flight, not independent examples or generalization across flights.

The outcome does not isolate a single information-loss layer: the earliest tested layer already performs worse than the baseline. It also does not establish that the actual fly connectome cannot support flight control. The circuit dynamics, sensory assignment and linear readouts are engineering approximations, and the teacher still uses a separate wingbeat generator. Closed-loop stability and radio navigation remain untested for these readouts.

Reproduce with [direct_motor_layers.py](direct_motor_layers.py); exact widths and per-layer results are in [direct-motor-layers.json](direct-motor-layers.json).
