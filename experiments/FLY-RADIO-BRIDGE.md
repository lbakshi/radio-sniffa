# Real radio snapshot driving a biomechanical fly

`flygym_radio_bridge.py` reads one current snapshot from the existing local live circuit service, converts its 30 descending-layer model values into two left/right commands, then runs the FlyGym biomechanical body with the package's hybrid walking controller. It compares the live-derived command to a neutral command and a fixed turning command from the same initial state.

The adapter groups even- and odd-indexed model outputs, computes their normalized difference, and applies a small bounded scale around `[1, 1]`. This is an **arbitrary engineering interface**, not an anatomical mapping or a learned fly motor circuit. The live circuit itself uses a subset of FlyWire connectivity with engineered activations and an arbitrary mapping from radio signals to sensory inputs. The low-level walking controller is FlyGym's. The snapshot is held constant during each run: this is not live continuous streaming or closed-loop navigation.

One test saw 10 of 27 mapped signals and produced command `[1.112725, 0.887275]`. Over 0.25 simulated seconds, the neutral command displaced the thorax `[2.377631, 0.986603, -0.012922]` mm; the live-derived command displaced it `[2.415755, 0.608560, 0.007539]` mm. A stronger fixed-turn control displaced it `[2.283523, -0.255504, -0.003259]` mm. This shows the bridge affects body motion in this run; it does not show the direction is useful, repeatable across environments, biologically correct, or related to the phone. Radio signal identifiers are not written by this script.

The Seeed was stationary and the simulated fly was not sensing a position-dependent radio field. Its motion therefore cannot alter the physical receiver's readings. There is no phone identification, navigation, autonomous flight or physical actuation in this test.

With the scanner service on localhost port 8765 and the demo service on 8767, run from the project root:

```
MPLCONFIGDIR=work/matplotlib-cache work/flygym-venv/bin/python outputs/pherom-prototype/flygym_radio_bridge.py
```

The command needs local socket access; a sandbox that blocks localhost requires an approved execution context. The installed FlyGym environment is in `work/flygym-venv`, outside this deliverables folder.
