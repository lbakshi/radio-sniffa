# Training on learner-visited flight states

The initial motor readout was trained only on states encountered under the teacher policy. To test whether its failure was partly caused by drifting into unfamiliar states, this experiment adds teacher-labeled examples gathered while the learner influences the simulated actions. The first gathering run blends 20% learner and 80% teacher action; the second uses 50% each. The teacher supplies the target motor commands throughout data gathering. After each round, the linear readout is refit, and a separate evaluation switches fully from teacher to fly-derived readout after the same 0.6-second warmup.

| Training stage | Added teacher-labeled examples | Time under full learner control | Outcome |
| --- | ---: | ---: | --- |
| Initial teacher-only data | — | 0.0618 s | Environment terminated |
| After 20% learner mixture | 400 | 0.0628 s | Environment terminated |
| After 50% learner mixture | 400 | 0.0638 s | Environment terminated |

Both teacher-assisted data-gathering flights completed their one-second episodes. The nearly unchanged pure-learner durations do not show a useful improvement. These tests use the same initial state, one scripted trajectory, synthetic radio inputs, an engineered reference and body-feedback mapping, an arbitrary linear readout, and the simulator's wingbeat generator. The training and evaluation are not independent flights, and the teacher remains available during data gathering. This is not a complete DAgger study or an independently validated flight controller.

The result rules out only this small training attempt; it does not establish that a richer controller or different fly-circuit mapping cannot work. No physical device or drone is controlled.

Reproduce with [direct_motor_dagger.py](direct_motor_dagger.py); recorded results are in [direct-motor-dagger.json](direct-motor-dagger.json).
