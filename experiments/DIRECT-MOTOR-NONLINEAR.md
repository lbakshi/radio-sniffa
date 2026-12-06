# Nonlinear motor readout

A two-hidden-layer, 64-unit tanh network was trained to predict the teacher's 12 normalized motor commands from the same engineered wing-feedback and reference mapping used in [DIRECT-MOTOR-ROLLOUT.md](DIRECT-MOTOR-ROLLOUT.md). One version receives the raw mapped inputs; the other receives 30 modeled FlyWire descending outputs. Both use the same one-second teacher-controlled synthetic flight. The first 0.5 s is used to fit weights, 0.5–0.6 s to select a checkpoint, and 0.6–1.0 s for offline testing. Neither model sees the final 0.4 s during training or checkpoint selection. This is a temporal split within one trajectory, not an independent flight.

The trained models are then tested in closed loop: the teacher controls the first 0.6 s, then the learned readout supplies the 12 action values for up to 0.4 s while the engineered wingbeat generator stays active.

| Readout | Offline test RMSE | Time after takeover | Outcome |
| --- | ---: | ---: | --- |
| Nonlinear, raw features | 0.0434 | 0.0598 s | Environment terminated |
| Nonlinear, fly-derived activity | 0.0603 | 0.0592 s | Environment terminated |

Both checkpoints were at the 500-epoch training limit, so additional optimization could change the result. Neither nonlinear readout maintained flight in this one test; it is not a systematic architecture or hyperparameter search. The reference, radio encoding, feedback assignment and readout are engineered, and the flight policy supplying training labels is not connectome-derived. There is no real-radio or physical-drone test.

Reproduce with [direct_motor_nonlinear.py](direct_motor_nonlinear.py); exact training and flight metrics are in [direct-motor-nonlinear.json](direct-motor-nonlinear.json).
