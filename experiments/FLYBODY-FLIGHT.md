# Free-flight body and published low-level policy

The earlier embodied demo uses FlyGym's ground-walking model. This separate experiment installs the [Flybody](https://github.com/TuragaLab/flybody) flight environment in `work/flybody-venv` and loads the authors' pretrained low-level flight policy and reference flight data from their [published dataset](https://doi.org/10.25378/janelia.25309105). Flybody was installed at repository commit `d015e9bfe441bd90ae431bac24c55cb74bdbce26`; both downloaded archives matched the MD5 checksums in the dataset metadata. The source paper is [Whole-body physics simulation of fruit fly locomotion](https://doi.org/10.1038/s41586-025-09029-4).

The published policy is a trained motor network with a wingbeat pattern generator. It is **not a connectome-derived network**. Its input includes a target reference trajectory and the fly's simulated sensor state. The experiment below does not use the Seeed, RF, camera input or our FlyWire model. Its purpose is to establish a possible low-level flight layer for a later closed-loop concept.

The local check uses the authors' flight reference trajectory 0 and deterministic mean actions. Over 500 control steps (0.1 simulated seconds), the policy-driven body remained active with finite state; its mean root-position error relative to the reference was 0.027 in Flybody model units. A control receiving zero policy action, while still using the wingbeat generator, terminated after 269 steps (0.0538 simulated seconds), with mean root error 0.201 over its shorter run. These are different-duration measurements from one trajectory and do not establish overall policy performance or real-world safety. The test did not use a fly-derived connectome to choose the trajectory.

`flybody-flight-result.json` stores the results. From the project root, reproduce with:

```
TF_CPP_MIN_LOG_LEVEL=2 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=work/matplotlib-cache work/flybody-venv/bin/python outputs/pherom-prototype/flybody_flight_check.py
```

The local runtime used Python 3.10, TensorFlow macOS 2.9.2 and TensorFlow Probability 0.16.0. A newer TensorFlow/Probability combination did not load this older saved model. On this machine the default sandbox aborted while initializing the environment; the successful run used an approved execution context. The virtual environment and upstream model/data are machine-local under `work/` and are not bundled with this deliverable.

A subsequent synthetic experiment connects the radio/connectome model to a time-varying flight reference and compares it with frozen radio input; see [FLYBODY-RADIO-LOOP.md](FLYBODY-RADIO-LOOP.md). Real-phone identification, reliable target approach and stopping remain unproven.
