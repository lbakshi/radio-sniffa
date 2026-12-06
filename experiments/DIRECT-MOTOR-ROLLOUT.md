# Closed-loop test of a learned motor readout

This follows the offline action-prediction test in [DIRECT-MOTOR-FEASIBILITY.md](DIRECT-MOTOR-FEASIBILITY.md). A teacher-controlled synthetic flight supplies 600 milliseconds of simulated radio and body-feedback samples with the teacher's 12 normalized commands. Separate ridge readouts are trained on those samples. Each paired test restarts the same simulated flight, uses the teacher for the first 0.6 seconds, then switches motor commands to the indicated controller for up to 0.4 seconds. The fly-derived condition transforms arbitrarily assigned simulated RF and body inputs through the modeled FlyWire descending pathway and uses the learned readout to supply all 12 policy action values. Flybody's engineered wingbeat generator remains active for every condition. No physical device is involved.

| Controller after warmup | Time after switch | Simulator outcome | Last sampled reference-position error |
| --- | ---: | --- | ---: |
| Original teacher policy | 0.4000 s | Completed | 0.027 model units |
| Constant training-mean action | 0.0616 s | Environment terminated | 0.952 model units |
| Raw-feedback learned readout | 0.0718 s | Environment terminated | 0.915 model units |
| Fly-derived learned readout | 0.0578 s | Environment terminated | 0.904 model units |

The teacher and three switches share one simulated initial condition and trajectory. Error is measured relative to the scripted flight reference; the learned policies do not receive that reference directly. A lower error is better, but errors are measured over different post-switch durations. The raw readout exceeded action bounds in 233 post-switch control steps and was clipped; the fly and mean readouts did not. The termination reason recorded is the environment's termination signal; this experiment does not distinguish its individual internal causes.

The fly-derived circuit did directly supply the simulator's 12 action values for about 58 milliseconds after takeover, but it did not sustain flight. The raw readout also failed despite its low offline prediction error, demonstrating why offline imitation alone is not sufficient. This is one engineered mapping, one linear readout and one initial trajectory; it is not a biological connectome reconstruction or evidence that all such approaches fail. Sensor placement, controller training across varied trajectories, proprioceptive mapping, the reference, wingbeat generator and radio encoding all remain engineered. This is not real drone control or a phone-location result.

Reproduce with [direct_motor_rollout.py](direct_motor_rollout.py); recorded results are in [direct-motor-rollout.json](direct-motor-rollout.json).

## Adding a reference to the sensory mapping

A follow-up replaced some of the 30 engineered body-feedback input values with one simulated reference displacement and quaternion, so that the readout received part of the information available to the teacher. This reference is supplied by the scripted trajectory; it is not inferred from radio. The same first 0.6 seconds of teacher-controlled flight were used for training, with the same one-trajectory test and controller-switch procedure.

| Readout | Offline held-out action RMSE | Time after takeover | Outcome |
| --- | ---: | ---: | --- |
| Raw reference + feedback | 0.0088 | 0.0544 s | Environment terminated |
| Fly-derived reference + feedback | 0.0541 | 0.0618 s | Environment terminated |

The prior fly-derived readout without reference terminated after 0.0578 s; this single comparison does not establish a meaningful improvement. The reference-aware raw controller clipped actions on 199 post-switch steps, while the fly-derived controller did not clip. Both remain unstable and have not learned free flight. As before, the input-to-neuron mapping, ridge readout and wingbeat generator are engineering choices; there is no physical device or real-radio navigation in this test.

Reproduce with [direct_motor_reference.py](direct_motor_reference.py); results are in [direct-motor-reference.json](direct-motor-reference.json).

## Including wing-motion feedback

Inspection of Flybody's observable joint order showed that the earlier 30-value mappings included wing positions but omitted all six wing velocities. The velocities were much larger in scale than position values (roughly hundreds to over a thousand in the initial simulated state), so the next engineered mapping includes all six wing positions and velocities, divides velocities by 500 before the existing nonlinear input scaling, and retains a small reference and body-feedback set. The six wing values occupy indices 3–8 in this installed Flybody version. This mapping is a software experiment, not a biological sensory assignment.

| Readout | Offline held-out action RMSE | Time after takeover | Outcome |
| --- | ---: | ---: | --- |
| Raw reference + wing feedback | 0.0073 | 0.0668 s | Environment terminated |
| Fly-derived reference + wing feedback | 0.0542 | 0.0598 s | Environment terminated |

The teacher-controlled warmup and the single synthetic trajectory match the earlier experiment. The raw action readout clipped on 217 post-switch steps; the fly-derived readout did not. Correcting the missing feedback did not yield stable closed-loop flight in this test. It does not rule out other scaling, mappings, training methods or a different connectome-derived controller.

Reproduce with [direct_motor_wing_feedback.py](direct_motor_wing_feedback.py); results: [direct-motor-wing-feedback.json](direct-motor-wing-feedback.json).

## Why the wing-feedback runs terminated

The wing-feedback raw and fly-derived trials were rerun with the environment's termination signals recorded. In both, the simulated thorax fell below Flybody's 0.2 cm minimum height: the terminal values were approximately 0.1959 cm for raw feedback and 0.1978 cm for fly-derived feedback. Neither exceeded the simulator's acceleration limit, and neither reached the reference trajectory's end; both had a zero termination discount. This identifies the height condition in these two reruns, not necessarily the termination cause of every earlier experiment. Ground contacts are disabled in this flight task, so the condition indicates insufficient altitude rather than a simulated physical collision.

The instrumentation is in [direct_motor_termination.py](direct_motor_termination.py); numerical diagnostics are in [direct-motor-termination.json](direct-motor-termination.json). The underlying cause of lost altitude remains unproven.
