# Can the fly-derived activity predict motor commands?

The current flight demo uses the FlyWire-derived pathway to choose a reference heading, while a separate pretrained Flybody policy produces 12 motor commands using the fly's simulated body sensors and the reference trajectory. To explore a more direct bridge, I recorded one second of teacher-controlled simulated flight and trained a ridge readout to imitate the teacher's 12 normalized commands.

Each observation combines synthetic radio values with 30 simulated body-feedback values, mapped by hand into otherwise unused sensory input slots. The mapping to fly input neurons is invented; the anatomical pathway is not a verified radio or proprioception circuit. Every millisecond, the script records the teacher's actions and inputs. It trains on the first 600 samples (0.000–0.599 s) and evaluates on the next 400 (0.600–0.999 s), without fitting to the later samples. The teacher alone controls the body during data collection; no learned readout was allowed to fly it.

| Offline readout | Held-out action RMSE |
| --- | ---: |
| Always predict the training-set mean action | 0.0508 |
| Raw sensory features → ridge readout | 0.0088 |
| FlyWire-derived descending activity → ridge readout | 0.0532 |
| Shuffled descending activity → ridge readout | 0.0558 |

Commands were clipped to the normalized range [-1, 1] before scoring, and the score averages the 12 channels. The fly-derived readout performed slightly worse than the constant baseline on this one temporally split flight. The raw readout fit this particular trajectory better, but that is not evidence that it would stabilize a fly in closed loop or generalize to new flights. The small, correlated time split, arbitrary mapping, and teacher's existing wingbeat generator limit the interpretation. The synthetic radio refresh rate is not a model of the real Seeed.

This experiment does not provide direct connectome control. Achieving that would require a defensible mapping of sensory feedback into the circuit, a motor readout and wing control, and closed-loop testing against controls across varied initial states and trajectories. The present evidence does not justify claiming those requirements are met.

Reproduce with [direct_motor_feasibility.py](direct_motor_feasibility.py); full per-command errors are in [direct-motor-feasibility.json](direct-motor-feasibility.json).
