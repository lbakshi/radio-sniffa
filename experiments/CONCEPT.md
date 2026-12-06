# Radio scent: a stationary-world fly-circuit experiment

## The idea

A phone and surrounding radio sources stay fixed in a room. A Seeed XIAO ESP32-S3 samples their Wi-Fi and Bluetooth LE signals at known locations. The collection of radio fingerprints becomes a digital scent map. A simulated, camera-blind follower starts somewhere else in the mapped area, senses the radio mixture, and uses a fly-derived neural circuit to choose how to move toward the phone's taught location.

The phone, furniture, and other emitters are assumed stationary relative to the room. The follower must move relative to them: if neither the observer nor the sources move relative to each other, the observer receives no movement-related information from which to infer a direction. Its perceived radio intensity may still fluctuate.

The phone is an identifiable goal only if a signal can be associated with it reliably. An iPhone hotspot, if visible on 2.4 GHz, is one possible candidate; a nearby BLE advertisement is another. An anonymous identifier and a near/far change alone do not prove which device emitted it. In a first experiment, it is also possible to teach the goal by labeling a location near the phone, without claiming that any specific radio identifier is the phone.

## Minimal one-board proof

1. Leave the phone in one fixed position. Enable its hotspot if feasible; keep the environment and board orientation as consistent as possible.
2. Set a coordinate frame on the floor. At each of several known positions throughout a small 2D grid, pause and collect multiple consecutive radio samples. Label one sampled position as the goal. The coordinates are ground truth supplied by the person conducting the experiment, not inferred from RSSI.
3. Use one subset of readings at each point to teach the circuit, and reserve later, separately collected readings for testing. Train the system on radio fingerprints and the desired movement direction at each labeled teaching position. The initial movement labels are engineered supervision based on the known goal and sample coordinates.
4. Move the same Seeed to a held-out test location. The controller consumes fresh radio readings without being given that location and outputs a suggested direction in the floor coordinate frame. Compare its direction with the known direction to the goal. Repeat at multiple test positions; then try sequentially following its suggestions by hand.
5. For a simulation, fit an explicitly approximate radio field to the real samples, or use a synthetic field with known emitters. The simulated follower samples that field and moves according to its controller. Distinguish results on the fitted model from observations of the real room. The simulation does not prove that a real aircraft can fly safely.

Only the Seeed is required as a sensor; the connected Mac runs the viewer, model, and evaluation. No drone, camera, or second radio device is needed for this initial test. A phone or a labeled fixed location serves as the goal, not as additional sensing hardware. The Seeed's USB cable and the available free area constrain the real survey.

## Fly-derived circuit

The adult fly mushroom body's olfactory input circuit is the first concrete biological component:

```
54 normalized radio-feature channels
        │
        ▼
440 Kenyon cells — real glomerulus-to-Kenyon-cell connectivity
        │
        ▼
Sparse inhibition-inspired activity
        │
        ▼
Learned associative movement readout
        │
        ▼
2D motion command: forward/back and left/right
```

The current prototype uses `200914-glom_kc_conn_w_syn.csv`, a 440 × 54 matrix distributed with the published Zheng et al. study. The columns aggregate olfactory input by glomerulus; the rows represent Kenyon cells. Entries are synapse counts and are normalized as model weights; they are not measured physiological synaptic strengths. Assigning radio channels to glomeruli, the top-5% inhibition rule, memory readout and motor dynamics are engineering choices. This is an experimentally useful connectome-derived sensory model, not a full simulation of a fly's nervous system.

The learned readout stores a sparse circuit pattern and desired 2D movement at each teaching sample. During a run, it compares the current sparse pattern with those examples and combines the associated movement vectors. The resulting neural-pattern readout directly determines simulated motion at each step. The goal coordinate is used to create teaching labels and evaluate success, not provided as a sensor input to the moving follower. It is a supervised sensorimotor policy, not evidence that the whole fly connectome autonomously produces flight.

The mushroom body can provide memory-like sensory recognition; it does not by itself solve heading or physical flight. A later, genuinely connectome-grounded motor model would need a compatible same-dataset pathway through output, central-complex and descending neurons, with a documented mapping to motor commands and dynamical assumptions. Do not join neuron IDs from unrelated fly reconstructions as though they were the same cells.

## What to compare

Run all controllers on the same held-out radio measurements and the same start positions:

- Fly-derived sensory wiring with the same readout.
- Shuffled sensory wiring preserving each Kenyon cell's input weights and connection count.
- Raw radio fingerprints with the same readout.

For the physical one-board experiment, measure angular error of the suggested direction relative to known floor coordinates, and report how often following a sequence of suggestions reaches the goal. For simulation, report successes and failures across paired held-out starts, time or steps to goal, and any out-of-map or low-confidence events. Report no-reading and changing-address failures rather than silently filling them with signal values. A positive result would be repeatable above-baseline goal-seeking or comparable accuracy at a measured resource advantage; neither has been demonstrated yet.

## Current evidence and limits

- The Seeed has streamed BLE and Wi-Fi observations to the Mac. A near/far test showed one BLE candidate changing by about 25 dB; its ownership was not independently confirmed.
- The included simulator reads the actual 440 × 54 published matrix and drives a freely moving 2D point from a learned readout. Its synthetic room has no obstacles, aircraft dynamics, camera, or actual radio propagation. The real-room mode interpolates between sparse measured points and can be very wrong outside or between them.
- In one 20-start synthetic run, fly wiring reached the simulated goal 5/20 times, shuffled wiring 5/20, and raw fingerprints 12/20. These are early exploratory results after model changes, not statistical validation or proof of a fly advantage. The current model and experimental setup require improvement before the demo could claim dependable homing.
- A 2.4 GHz ESP32 cannot detect a 5 GHz-only hotspot; phone BLE identities may rotate. Signal strength is affected by reflections, orientation, interference, and a person's body even when all sources remain fixed.
- Sampling a single line cannot recover a source's unique 3D position or reliably determine left versus right. Two-dimensional floor coverage provides more informative training examples, but it still does not guarantee a unique bearing.

## Sources

- Zheng et al., *Structured sampling of olfactory input by the fly mushroom body*: https://doi.org/10.1016/j.cub.2022.06.031
- Authors' analysis and matrix: https://github.com/bocklab/pn_kc, commit `2f7414ae7ea5f18f1000398ef40b791b6a452d97`.
- Li et al., *The connectome of the adult Drosophila mushroom body provides insights into function*: https://doi.org/10.7554/eLife.62576
- FlyWire whole-brain connectome and data access: https://www.nature.com/articles/s41586-024-07558-y

A broader offline exploratory test across ten synthetic stationary-source rooms also found no advantage for the fly wiring over its shuffled control in any tested configuration. The setup, exact rates and major limits are in [VALIDATION.md](VALIDATION.md).

A more faithful synthetic test now trains on a single recorded L-shaped scent trail rather than a dense grid. One version replays leader movement directions, and another actively probes for the next scent. Both remain unreliable and use an idealized movement model. See [TRAIL.md](TRAIL.md) for methods and results.

A later prototype uses a matched FlyWire v783 ALPN → Kenyon cell → mushroom-body output → central-complex pathway and a learned 2D motor readout. It remains an approximation and an unreliable synthetic demonstration. See [PATHWAY.md](PATHWAY.md) for extraction, paired controls, results, and limitations.

A follow-up tests the more specific case where a known stationary transmitter is at the goal. It found that the earlier input transform clipped strong readings and that retaining raw target RSSI avoids that particular loss of information. The simulated stop rule still has many false stops and misses; see [BEACON.md](BEACON.md).

A further experiment passes the matched fly pathway through 239 direct central-complex → descending-neuron connections before an engineered motor readout. This remains a 2D simulation and does not improve reliability over the shuffled control. See [DESCENDING.md](DESCENDING.md).

A 25-second live Seeed snapshot was also used to inform an exploratory sampling model. The effect of channel rotation, missing readings and held/stale samples is described in [SAMPLING.md](SAMPLING.md); it is not a controlled room survey.

The viewer now includes a fixed synthetic phone-like transmitter and an actual target-RSSI stop decision rather than scoring only a near pass. It still assumes a known signal identity and manually labeled calibration, and remains unreliable. See [PHONE-SCENE.md](PHONE-SCENE.md).

The connected Seeed now also drives the matched fly-circuit model live on the Mac, without identifying a target or steering the simulated follower. See [LIVE-CIRCUIT.md](LIVE-CIRCUIT.md) for the input mapping, privacy boundaries and verification.

A follow-up on real Seeed readings stored six blocks as sensory memories and compared six later blocks against them. All raw, fly-wired and shuffled representations accepted the later blocks in this uncontrolled single-session check; artificial channel permutations served only as synthetic negatives. It did not test different locations. See [LIVE-REPEATABILITY.md](LIVE-REPEATABILITY.md).

A later paired test preserved strong RSSI differences and combined three synthetic scans per movement decision. It did not reliably improve stopping or demonstrate a fly-wiring advantage; [MULTISCAN.md](MULTISCAN.md) records the held-out-room comparison and assumptions.

A simple active search that probes the known target signal in four directions also struggled in these synthetic fields, even with much more sensing and travel. [GRADIENT-BASELINE.md](GRADIENT-BASELINE.md) gives the results and explains why they are not a matched-cost controller comparison.

The first movement alone tends to point toward the goal in this particular setup, but so does an always-east baseline because all starts are west of the goal. [BEARING.md](BEARING.md) separates that limited result from complete navigation and the unreliable stop decision.

A subsequent test varied the goal, leader origin, trail orientation and follower starts. For the fly-descending model, exchanging a test fingerprint for one from a different start produced essentially the same initial-bearing score. See [ABLATION.md](ABLATION.md); the present model has not established that radio input improves bearing.

With a denser coordinate-labeled synthetic grid rather than a single trail, correct fingerprints improved initial-bearing alignment over a wrong-fingerprint control, including for the fly-derived model. Raw matching did better; this does not establish a fly-wiring advantage or real-world navigation. See [GRID-BEARING.md](GRID-BEARING.md) for the added supervision and sampling assumptions.

A separate nearest-trail-memory variant compares both raw and Kenyon-cell-like encodings against shuffled and action-only controls. It also fell short of the action-only baseline in its synthetic first-bearing check; see [SCENT-MEMORY.md](SCENT-MEMORY.md).

An exploratory variant labels the leader's trail with goal-relative directions. It is more sensitive to correctly matched synthetic fingerprints, but the result is small and shuffled and raw controls perform similarly. Its extra coordinate assumptions are in [POSITION-MEMORY.md](POSITION-MEMORY.md).

FlyGym's biomechanical fly body has also been installed and run locally as an independent headless check; see [FLY-BODY.md](FLY-BODY.md).

A later experimental loop now couples that body to a synthetic stationary radio field and the FlyWire-derived controller, using an engineered readout and simulated heading. One changing-input run and a frozen-input control had nearly identical outcomes; see [EMBODIED-CLOSED-LOOP.md](EMBODIED-CLOSED-LOOP.md). The physical Seeed remains separate from that synthetic spatial loop.

A separate Flybody flight environment and its authors' published low-level policy now run locally for a short reference-tracking check. This motor policy is not the fly connectome. A subsequent short test connects it to a synthetic radio field via an engineered reference; see [FLYBODY-RADIO-LOOP.md](FLYBODY-RADIO-LOOP.md).
