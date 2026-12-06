# Bounding the motor readout's inputs

The earlier raw-feedback readout generated out-of-range actions during closed-loop flight, even though its offline prediction error was small. This experiment clips each standardized input feature to ±3 training-set standard deviations, both when fitting the linear readout and at runtime. It compares the same synthetic wing-feedback mapping, one training trajectory, 0.6-second teacher warmup and 0.4-second maximum takeover. The simulator's wingbeat generator remains enabled.

| Readout | Offline held-out RMSE | Time under learned control | Action-clipped steps | Outcome |
| --- | ---: | ---: | ---: | --- |
| Raw feedback, bounded features | 0.0077 | 0.1800 s | 0 | Environment terminated |
| Fly-derived activity, bounded features | 0.0539 | 0.0628 s | 0 | Environment terminated |

The comparable earlier unbounded raw readout lasted 0.0668 s and had 217 action-clipped steps; the unbounded fly-derived readout lasted 0.0598 s and had none. Bounding inputs therefore improved this raw-feedback rollout and eliminated its observed action clipping, but did not sustain flight or materially change the fly-derived result in this single setup. These are not independent trajectories or a general controller benchmark. The map from synthetic feedback to fly inputs, the readout, reference and wingbeat generator are engineered; no physical device was controlled.

Reproduce with [direct_motor_bounded.py](direct_motor_bounded.py); exact terminal diagnostics are in [direct-motor-bounded.json](direct-motor-bounded.json).
