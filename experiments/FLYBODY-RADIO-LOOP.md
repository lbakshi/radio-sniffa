# Synthetic radio-controlled flight experiment

A fixed synthetic radio field supplies fingerprints to the FlyWire-derived circuit. An engineered, trained readout converts the circuit activity to a desired horizontal direction. An adapter turns that direction into a bounded-turn flight reference; Flybody’s published pretrained motor policy tracks the reference in its simulated flying body. The leader’s synthetic path supplies the supervised training data. The circuit does not directly control the wings.

The field and sources are stationary. The simulation uses a planar radio map, an arbitrary mapping of 0.1 meters per Flybody model unit, a fixed-height reference, and updates the radio decision every 0.2 simulated seconds. The high-level direction, flight reference and connection weights/dynamics are engineering choices, not a reconstructed biological flight controller. The low-level motor policy is not connectome-derived.

One initial position was tested for 0.5 simulated seconds, with decisions at 0, 0.2 and 0.4 seconds. Both runs remained stable for the entire interval. With changing radio input the final synthetic goal distance was 4.8609; with the initial radio input frozen it was 4.8612 (initial distance 5.831). The changing input altered subsequent flight references, but the outcomes were nearly identical. This establishes that the components can be connected, not that radio input improves navigation.

The result uses synthetic RF and one favorable start. There is no measured phone identity, physical room survey, drone, obstacle avoidance, autonomous stopping, or demonstrated generalization. The flight body moves in 3D, but the requested references are horizontal with fixed height. Longer controlled trials and measured, location-labeled Seeed data are needed before claiming a useful scent-guided flight. The experiment modifies private Flybody trajectory fields and may require adaptation if that software changes.

Reproduction code: [flybody_radio_loop.py](flybody_radio_loop.py); recorded results: [flybody-radio-result.json](flybody-radio-result.json). See [FLYBODY-FLIGHT.md](FLYBODY-FLIGHT.md) for the separate motor-policy check.

## Paired starting-position check

Four further starts were each run twice, once with changing radio input and once with the first reading frozen. Within each pair the initial desired direction and random seeds matched. Both runs in each pair reported termination at 0.5988 simulated seconds; Flybody’s flight environment has a 0.6-second episode time limit, so this is consistent with the episode boundary. These short episodes do not demonstrate sustained flight or arrival.

| Starting position (synthetic m) | Final goal distance, changing input (m) | Final goal distance, frozen input (m) |
| --- | ---: | ---: |
| (1.5, 2.5) | 6.4496 | 6.4489 |
| (3.5, 4.5) | 3.9768 | 3.9853 |
| (5.5, 2.5) | 3.1511 | 3.1497 |
| (7.5, 4.5) | 0.5060 | 0.5186 |

The differences are small and mixed; these four short, synthetic trials provide no convincing evidence that updating radio input helps. The readout predicts a direction in the synthetic room’s global coordinate frame; the experiment assumes that this frame and flight heading are known, which a blinded physical follower would need to estimate independently. Results: [flybody-radio-comparison.json](flybody-radio-comparison.json); runner: [flybody_radio_comparison.py](flybody_radio_comparison.py).

## Longer episode

The runner now constructs the same Flybody task with an explicit longer episode limit instead of the upstream factory’s 0.6-second default. It checks whether the simulated receiver is outside the radio map at each radio update and stops rather than clamping the reading to the map edge.

From (3.5, 2.5), both the changing-input and frozen-input runs completed 1.5 simulated seconds without environment termination or a detected map exit, with eight decisions at 0.2-second intervals. Their initial goal distance was 5.831 m; the final distances were 2.8707 m with changing input and 2.8720 m with the input frozen. The positions differed, but the negligible difference in goal distance in this single pair does not establish a navigation benefit. There is still no stop behavior.

The earlier four-start comparison used the previous factory and its 0.6-second limit; rerunning that script with the updated factory will not reproduce the historical episode termination behavior. The longer-run code and result are [flybody_long_comparison.py](flybody_long_comparison.py) and [flybody-long-comparison.json](flybody-long-comparison.json).

## Grid-trained controller in flight

The body was also connected to the fly-derived controller trained on the 66-point synthetic grid, with goal-relative direction labels and eight noisy simulated windows per teaching point. This is a denser and more supervised map than the requested single leader trail. At runtime it uses one synthetic radio window per 0.2-second steering update, with independent 25% missing channels; that is more optimistic than the measured Seeed availability. The same trained model, start and initial reading were used for a changing-input flight and a frozen-input control.

Both flights completed 1.5 simulated seconds with eight updates, without simulator termination or detected map exit. From an initial synthetic goal distance of 5.099 m, the changing-reading flight ended 2.8875 m away; the frozen-input control ended 2.3030 m away. The changing input visibly altered the desired reference headings, but performed worse in this one paired run. The result is not a general performance estimate and does not demonstrate useful radio guidance. The low-level flight policy is still the published non-connectome motor network, with engineered 2D heading and an assumed shared frame; there is no physical flight, arrival rule, or phone identity.

The paired runner is [flybody_grid_comparison.py](flybody_grid_comparison.py), and the recorded data are [flybody-grid-result.json](flybody-grid-result.json).

## Three paired grid-trained starts

Three starts in the same synthetic room were each flown for one simulated second with changing and frozen radio input. The pairs share the same initial reading, heading, seed, map, and motor policy. All six flights completed without simulator termination or a detected map exit. Goal distance is evaluated by the simulator, not supplied at runtime.

| Start (synthetic m) | Initial goal distance | Final: changing RF | Final: frozen RF |
| --- | ---: | ---: | ---: |
| (1.5, 2.5) | 7.6158 m | 5.7995 m | 5.6722 m |
| (3.5, 4.5) | 5.0990 m | 3.4370 m | 3.1873 m |
| (5.5, 2.5) | 4.2426 m | 2.3782 m | 2.4967 m |

The changing-input flight ended closer in one pair and farther away in two. This does not establish that updates help or harm generally: the sample is three correlated starts in one idealized room, and both flights can progress because their shared initial direction already points roughly toward the goal. There is no stop behavior; the dense grid, global heading, independent simulated availability, engineered reference and non-connectome motor policy remain as described above.

Runner: [flybody_grid_starts.py](flybody_grid_starts.py); results: [flybody-grid-starts.json](flybody-grid-starts.json).

## Flight playback

[radio-guided-fly.mp4](radio-guided-fly.mp4) shows a separate rerun of the changing-input, grid-trained flight from (3.5, 4.5). Its one simulated second is played over five seconds: 25 physics frames were sampled at 25 simulated frames per second and encoded at 5 frames per second. This undersamples the rapid wing motion and is not a faithful slow-motion recording of wingbeat dynamics. The colored lines and translucent shapes are simulator reference/visualization elements, not radio rays or physical objects. The camera tracks the fly; the checkerboard is the simulator's environment, not a reconstructed room.

The video is synthetic. The neural pathway influences an engineered reference heading, while the pretrained non-connectome flight policy controls the body. Radio strengths and the 66-point labeled map are simulated; no iPhone is identified and no real drone is moving. The run completed one simulated second without termination; its exact metadata is [rendered-flight-result.json](rendered-flight-result.json). [flybody_render_flight.py](flybody_render_flight.py) reproduces the rendered frames; FFmpeg encodes them at five frames per second.

## Kenyon scent gradient coupled to the flying body

One paired synthetic trial connects the Kenyon-inspired scent score and an engineered spatial gradient to the Flybody heading reference. Both flights remained in the modeled room for two simulated seconds without terminating. Starting 5.831 m from the target, the changing-radio run ended 2.3072 m away; the control with its first reading frozen ended 2.0425 m away. Their first four decision positions matched; after exploration, the changing-input run used its estimated gradient and the frozen control held its heading. This single trial does not show an advantage from the signal and neither run demonstrated arrival.

The stationary synthetic sources produce a destination fingerprint, not a recorded breadcrumb sequence. The experiment assumes perfect simulated heading and odometry, an arbitrary 0.1 m per Flybody model unit, and a single simulated scan every 0.2 seconds with 25% independently missing channels. That availability is more optimistic than observed Seeed scans. A pretrained, separate flight policy drives the body's motors from an engineered heading reference; the fly connectome does not control free flight here. The target coordinate is used to generate the destination fingerprint and evaluate distance, not supplied as a coordinate to the gradient controller. This is not a physical flight or evidence of phone identification.

Reproduce with `flybody_kenyon_gradient.py` using the local Flybody environment; the paired decision records are in `flybody-kenyon-gradient.json`.
