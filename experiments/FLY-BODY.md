# Biomechanical fly-body check

The project's isolated environment now contains FlyGym 2.1.1 and MuJoCo 3.16.0. `flygym_body_check.py` creates FlyGym's NeuroMechFly body on flat ground and runs its supplied hybrid walking controller headlessly for 0.25 simulated seconds. The run completed with finite state, 42 actuated degrees of freedom, and thorax displacement `[2.3776, 0.9866, -0.0129]` mm. This is a smoke test, not an accuracy or locomotion benchmark.

This body test does **not** use the Seeed, the radio-scent controller, or FlyWire. FlyGym's walking controller is an engineered lower-level controller. The existing radio-scent viewer is still the separate 2D simulation. Connecting its arbitrary descending outputs to left/right commands would require an explicit interface, calibration and separate testing; it would not turn the controller into a reconstructed whole-fly nervous system or demonstrate real flight.

An additional separate snapshot experiment has since connected real Seeed circuit output through an arbitrary motor adapter to this body. It changes simulated movement but is not a navigation test; see [FLY-RADIO-BRIDGE.md](FLY-RADIO-BRIDGE.md).

[FlyGM](https://lnsgroup.cc/research/FlyGM/) is a closer research match: its authors describe a connectome-based graph controller driving a simulated biomechanical fly in walking and flight, but its project page marked code as “Coming soon” when checked. [FlyGym](https://github.com/NeLy-EPFL/flygym) provides a body and interfaces to external controllers, not those FlyGM trained weights.

From the project root, reproduce the local check with:

```
MPLCONFIGDIR=work/matplotlib-cache work/flygym-venv/bin/python outputs/pherom-prototype/flygym_body_check.py
```

The Python environment lives in `work/flygym-venv`; it is machine-specific and is not included in this deliverable folder. No physical hardware was moved.
