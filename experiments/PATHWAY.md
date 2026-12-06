# A matched fly circuit driving simulated motion

This follow-up replaces the earlier stand-alone mushroom-body encoder with a continuous anatomical path from one FlyWire release:

```text
54 radio feature channels (engineered mapping)
     ↓
54 olfactory projection neurons (ALPN)
     ↓ 10,537 observed neuron-pair edges
4,296 Kenyon cells
     ↓ 18,124 observed edges
96 mushroom-body output neurons (MBON)
     ↓ 246 observed edges
2,878 central-complex neurons
     ↻ 71,468 observed central-complex edges
     ↓
Two learned motor-output values (engineered readout)
     ↓
Motion in a 2D simulated room
```

The real synapse-count edges were extracted by neuron root ID from the **same FlyWire FAFB v783** Codex connectivity and classification tables. The 54 uniglomerular ALPNs are chosen by total output to Kenyon cells in the left and right calyx. All Kenyon cells reached by those ALPNs are retained; MBON and central-complex sets come from the same classification. Connections are aggregated across regions except the ALPN-to-Kenyon layer, restricted to `MB_CA_L` and `MB_CA_R`. Weights are anatomical counts, not measured physiological efficacies.

The extraction script and root-ID crosswalk are in `flywire/`. A reproducible check sampled 30 edges from each of the four layers and confirmed their counts against the downloaded source table, for 120 sampled edges total. It also checked matrix and root-ID dimensions and the source-file SHA-256 hashes. This is a sample-based extraction check, not a biological validation of the model.

## What is engineered

Radio features are assigned arbitrarily to the 54 input neurons. Kenyon activity is forced to the top 5%; each later layer is normalized, and central-complex recurrent connectivity is applied as two unsigned, decaying computational passes. The model **does not preserve excitatory/inhibitory transmitter effects**, lacks spiking and a persistent heading state, and does not reconstruct descending motor neurons. A trained linear readout maps central-complex activations to 2D movement directions, using the leader's recorded actions as labels. The readout—not a demonstrated fly motor circuit—determines how those activations map to simulated movement. These choices make the circuit executable; they are not measured fly physiology or evidence that a full fly brain is being simulated.

During a follower run, its true coordinates generate simulated radio readings and score whether it approached the goal. The policy itself receives only the current radio features, the trained circuit, and the recorded action labels. A guard issues no movement if fewer than three input signal-strength features are nonzero; this imperfectly conflates missing and clipped weak readings. Starts at the goal are excluded. No actual phone signal, physical movement, radio propagation or flight control is represented.

## Trail test

A leader traverses one L-shaped trail in each of ten synthetic stationary-source rooms. Each room has 15 off-goal follower starts, and the goal is counted reached if the follower **ever** enters a 0.7 m radius within 180 steps. The simulated controller does not recognize that it has reached the goal and stop. Heading, instantaneous movement and open space are idealized.

The same 25 leader radio samples and movement labels train four policies. The `fly wiring` and `shuffled wiring` policies use the same processing and learned readout. The shuffled graph uses degree-preserving edge swaps at all four layers: in- and out-edge counts are preserved, and weights stay with presynaptic edges, but the targets and weighted in-degree can change. The two raw controls use the same radio features; the ridge control uses the same learned readout, while the nearest control ignores signal strengths missing in either comparison.

| Test condition | Fly wiring | Shuffled wiring | Raw + ridge | Missing-aware raw + nearest |
|---|---:|---:|---:|---:|
| No noise or missing readings | 77/150 | 59/150 | 55/150 | 69/150 |
| 2 dB noise + 25% independently missing readings | 54/150 | 65/150 | 52/150 | 63/150 |

Each rate aggregates 15 correlated starts in each of ten rooms, not 150 independent rooms. The non-noisy fly-wired score exceeds this one shuffled control, but the ordering reverses under the artificial noisy condition. Results vary substantially between rooms; with ten rooms and one shuffle there is no sound basis to claim a connectome advantage. The noisy and missing model is not calibrated to the actual Seeed's Wi-Fi channel schedule or BLE advertising. The benchmark also uses one engineered mapping from radio features to projection neurons.

## Reproduce and verify

With Python, NumPy and SciPy installed, run from this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_pathway.py
OPENBLAS_NUM_THREADS=1 python3 test_pathway.py
```

The saved `pathway-results.jsonl` includes per-room outcomes and graph-shuffle counts. `test_pathway.py` checks dimensions, finite differing network outputs for fly and shuffled graphs, and that an all-zero radio stream results in no simulated goal arrivals.

To verify or rebuild the graph, obtain the two public v783 gzip files listed in `flywire/metadata.json`, place them in an input directory as `connections.csv.gz` and `classification.csv.gz`, and run:

```
python3 flywire/verify_flywire.py INPUT_DIRECTORY
python3 flywire/extract_flywire.py INPUT_DIRECTORY OUTPUT_DIRECTORY
```

The verifier checks the source hashes and 120 sampled edge counts; the extractor rebuilds all four sparse matrices and the root-ID crosswalk. Rebuilding does not require a physical device.

## Evidence still needed

A useful next test needs actual independent Seeed recordings along a fixed-source path, held-out starts, a heading reference, signal-missing handling that reflects the radios, a calibrated goal-detection rule, and more varied rooms and graph shuffles. Until then this is a connectome-constrained **simulation concept**, not proven real-world homing, a fly-faithful controller, or a safe drone controller.

Sources: [FlyWire connectome paper](https://www.nature.com/articles/s41586-024-07558-y), [FlyWire classification study](https://doi.org/10.1038/s41586-024-07686-5), and [public v783 connectivity release](https://zenodo.org/records/10676866). The exact Codex source URLs and hashes are in `flywire/metadata.json`.

A later experiment added radio-only goal recognition and sensor-triggered stopping. It produced frequent false stops in simulation; see [GOAL-RECOGNITION.md](GOAL-RECOGNITION.md). The browser viewer uses a different experimental stop cue based on a known synthetic target transmitter.
