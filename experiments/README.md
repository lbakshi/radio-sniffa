# Radio scent proof of concept

Run `python3 server.py` and open http://127.0.0.1:8766. The live survey requires the companion Seeed scanner and its local bridge at port 8765. Simulation works without it.

The matrix is `200914-glom_kc_conn_w_syn.csv` from Zheng et al., Structured sampling of olfactory input by the fly mushroom body, https://doi.org/10.1016/j.cub.2022.06.031, source https://github.com/bocklab/pn_kc at commit 2f7414ae7ea5f18f1000398ef40b791b6a452d97. It is glomerulus-aggregated PN input to Kenyon cells (440 x 54); values reflect synapse counts in that dataset. Inhibition, plasticity, motor readout, radio mapping and simulator are engineered approximations. This is not a complete fly brain or a tested real drone.

`CONCEPT.md` describes the proposed one-board experiment and its limitations. `VALIDATION.md` explains the separate exploratory ten-room numerical test; `validate_static.py` reproduces it with NumPy. No physical goal-seeking or reliable drone navigation has been verified.

`CALIBRATION.md` and `validate_calibration.py` document and reproduce a separate noisy-sensor calibration study. The browser demonstration has not been changed to use that experimental calibration.

`TRAIL.md` documents follow-up tests trained on a single recorded route. Reproduce them with `python3 validate_trail.py` and `python3 validate_imitation.py` (NumPy required). Neither test has been validated on a real robot.

`PATHWAY.md` describes the matched FlyWire v783 sensory-to-central-complex simulation. `validate_pathway.py` reproduces its paired-room experiment and `test_pathway.py` checks basic graph and no-signal behavior; both require SciPy in addition to NumPy. The older viewer on port 8766 uses the smaller sensory-only matrix; the newer viewer on port 8767 uses the matched pathway.

To view the newer, matched-circuit simulation locally, run `OPENBLAS_NUM_THREADS=1 python3 demo_server.py` and open http://127.0.0.1:8767. This is a self-contained synthetic scene; it does not require or show live Seeed data. `test_demo.py` verifies that the individual noiseless episodes shown in the viewer agree with the underlying batch benchmark for all five controllers.

`GOAL-RECOGNITION.md` evaluates an experimental radio-only goal detector and closed-loop stopping. `validate_stop.py`, `validate_stopping_run.py` and `test_stop.py` reproduce the tests. The stop rule is not reliable enough for physical use.

`BEACON.md` documents a known stationary-target simulation, including a fix for clipped strong target RSSI. Run `validate_beacon.py` and `test_beacon.py` to reproduce it. It assumes target identity and near/far calibration and does not validate the iPhone or real-world homing.

`DESCENDING.md` documents the same-release direct central-complex → descending-neuron extension. Reproduce the synthetic tests with `validate_descending.py` and verify the extracted 239 source edges with `flywire/verify_descending.py` (see the report for inputs). The updated `demo_server.py` defaults to the descending-neuron model.

`SAMPLING.md` records an aggregate 25-second live Seeed snapshot and a separate sensor-timing simulation. `validate_sampling.py` and `test_sampling.py` reproduce the synthetic test; the saved summary contains no radio identifiers.

`PHONE-SCENE.md` documents the visualizer's latest fixed-target simulation and its sensor-triggered stop rule. `validate_phone_scene.py` reproduces paired synthetic tests, and `test_demo.py` checks the viewer against the noiseless batch. Phone identity and real stopping remain unverified.

`LIVE-CIRCUIT.md` describes the optional live Seeed → matched fly-circuit diagnostic on the newer viewer. It uses the existing local scanner bridge on port 8765, runs graph inference on the Mac, and does not identify a phone or steer the simulated follower. `test_live_circuit.py` verifies its feature mapping and graph output.

`LIVE-REPEATABILITY.md` documents a short real-Seeed same-stream sensory-memory check with explicitly synthetic negative controls. `validate_live_repeatability.py` runs a new local 30-second sample without saving identifiers or individual readings; `test_live_repeatability.py` checks the split and output privacy with synthetic input. It is not a route-recognition test.

`MULTISCAN.md` describes and reproduces a paired synthetic test of wider RSSI scaling and three-scan integration. These experimental encodings have not replaced the browser viewer's movement input.
