# Which motor commands are destabilizing the simulated flight?

The earlier learned readout lost altitude shortly after taking over. This diagnostic keeps the same one-second synthetic flight, 0.6-second teacher warmup, wing-feedback input mapping and trained fly-derived ridge readout. After warmup, selected action channels remain under the original teacher; the learned circuit supplies the remaining channels. Flybody's wingbeat generator stays enabled in all cases. The teacher has access to privileged simulated flight observations, so these are diagnostics, not autonomous fly-connectome controllers.

| Teacher-controlled action channels after warmup | Learned readout controls | Time after switch | Outcome |
| --- | --- | ---: | --- |
| Six wing-joint action channels (indices 3–8) | Five other actions and wingbeat-frequency action | 0.4 s | Completed |
| Six wing-joint channels and wingbeat-frequency action (index 11) | Five other actions | 0.4 s | Completed |
| Five non-wing actions (indices 0, 1, 2, 9, 10) | Six wing-joint actions and wingbeat frequency | 0.0594 s | Environment terminated below minimum height |

The teacher-wing and teacher-wing-plus-frequency flights had the same reported mean reference-position error to four decimal places (0.0276 model units). In this one setup, allowing the teacher to control the six wing action channels was sufficient for the hybrid flight to complete; keeping the teacher on the other five actions was not. This points to one or more wing-action channels as a critical weakness in the learned readout, but does not isolate which of the six, prove that the readout independently stabilizes the other axes, or establish performance on new trajectories. The learned component still depends on arbitrary sensory assignments, an engineered readout and a provided reference.

Reproduce with [direct_motor_channels.py](direct_motor_channels.py); recorded values and termination diagnostics: [direct-motor-channels.json](direct-motor-channels.json).

## Isolating wing axes

A follow-up verified the simulator's wing actuator order, then let the learned fly-derived readout control only one bilateral axis at a time. The teacher supplied the other ten actions, including wingbeat frequency, after the same 0.6-second warmup. This is a privileged hybrid diagnostic on the same single trajectory, not independent connectome control.

| Learned wing-action pair | Time after switch | Outcome | Mean reference-position error |
| --- | ---: | --- | ---: |
| Left and right yaw | 0.4000 s | Completed | 0.0269 model units |
| Left and right roll | 0.1534 s | Environment terminated below minimum height | 0.1854 model units |
| Left and right pitch | 0.4000 s | Completed | 0.0272 model units |

Under these conditions, the roll-action pair alone was sufficient to cause failure; yaw and pitch separately did not cause termination during the short test. This is stronger evidence about the present readout's failure than the six-channel swap, but it does not prove roll is the only issue when multiple learned axes are combined, or that these axes will generalize to other trajectories. Flybody's wingbeat generator and teacher remain active.

Reproduce with [direct_motor_axes.py](direct_motor_axes.py); results and terminal diagnostics are in [direct-motor-axes.json](direct-motor-axes.json).

## Comparing raw and fly-derived roll control

The next paired diagnostic used the same trajectory and wing-feedback inputs, with a linear readout trained either directly on mapped sensory values or on fly-derived descending activity. The teacher supplied the remaining actions as indicated.

| Condition | Learned action channels | Time after switch | Outcome |
| --- | --- | ---: | --- |
| Raw readout controls roll only | Left/right wing roll | 0.4000 s | Completed |
| Raw readout controls all wing axes | All six wing-joint actions | 0.0670 s | Environment terminated below minimum height |
| Teacher controls roll only | All actions except left/right wing roll, via fly-derived readout | 0.2274 s | Environment terminated below minimum height |

For comparison, the earlier fly-derived roll-only trial terminated after 0.1534 s with the teacher controlling the other channels. In this one trajectory, raw feedback was sufficient for a roll-only hybrid to finish, while the fly-derived roll-only hybrid did not. Giving the teacher just roll prolonged the all-other-fly-readout trial but did not make it stable; other command errors or interactions still matter. The raw all-wing trial clipped actions on 219 post-switch control steps. The other two did not clip.

All successful portions retain privileged teacher control on other channels, a scripted reference and the engineered wingbeat generator. This is not a freely flying connectome controller, a real-radio experiment, or evidence that the differences generalize beyond the tested starting state and model.

Reproduce with [direct_motor_roll_comparison.py](direct_motor_roll_comparison.py); results: [direct-motor-roll-comparison.json](direct-motor-roll-comparison.json).
