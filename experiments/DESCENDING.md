# Extending the fly-wired controller to descending neurons

The previous model stopped at the central complex and used its activity as input to an engineered 2D motor readout. This experiment adds **direct central-complex → descending-neuron connections** from the same FlyWire FAFB v783 release:

```text
radio features → ALPN → Kenyon cells → MBON → central complex
                                                ↓
                                  239 observed connections
                                                ↓
                                  30 descending neurons
                                                ↓
                              trained 2D movement readout
```

The classification table contains 1,305 neurons labeled as efferent descending neurons. Thirty are direct targets of the selected central-complex population; 46 of the 2,878 selected central-complex neurons provide the 239 aggregated neuron-pair connections. This is only the **direct** pathway. It does not include other central intermediates, the ventral nerve cord, muscles, or a fly body. The root IDs match the earlier extracted pathway, and all 239 counts plus the selected neuron classes were checked against the hash-pinned public v783 source tables.

The target-specific signs and physiological properties are not modeled. Synapse counts are normalized as computational weights, and the activity of the 30 descending neurons is mapped to 2D movement by a **trained artificial readout**. We do not know which of these specific neurons would cause each action, and this is not a full or physiologically accurate fly-flight circuit. The input mapping, firing rule, recurrent dynamics, training labels and movement physics also remain engineered approximations.

## Synthetic trail test

In each of ten new stationary-source rooms, a leader supplies 25 radio observations and corresponding movement directions along one L-shaped trail. A follower starts at 15 positions away from the goal and uses radio observations to choose movement; its actual position is used to simulate measurements and score outcomes, not passed to the policy. The table counts a pass within 0.7 m of the goal at any time during 180 steps. **There is no autonomous goal-detection or stop rule in this experiment.** The room has idealized point-mass motion, perfect shared heading and no obstacles.

| Controller | Ideal signals | 2 dB noise + 25% missed signals |
|---|---:|---:|
| Fly-wired through descending neurons | 48/150 | 41/150 |
| Degree-preserving shuffled graph through descending neurons | 53/150 | 41/150 |
| Fly-wired central-complex readout, without descending layer | 55/150 | 47/150 |
| Raw radio features with the same learned readout | 43/150 | 47/150 |

All counts are over ten rooms with 15 correlated starts each. A single shuffled graph, one synthetic source model, and one engineered sensory-to-motor mapping do not establish a statistical difference or a biological benefit. Missing signals are independent random omissions, not the measured Wi-Fi/BLE scanning schedule. The direct descending bottleneck did not make this simulated policy reliable, and it did not outperform its shuffled control.

## Reproduce

With Python, NumPy and SciPy installed:

```
OPENBLAS_NUM_THREADS=1 python3 validate_descending.py
OPENBLAS_NUM_THREADS=1 python3 test_descending.py
```

`descending-results.jsonl` contains all configurations and per-room counts. The focused test checks dimensions, finite outputs, that zeroing the direct descending layer eliminates its output, and that all-zero radio inputs cannot create spurious arrivals. These are software checks, not proof of physical navigation.

To verify the complete 239-edge extraction against the downloaded, hash-pinned public source tables:

```
python3 flywire/verify_descending.py INPUT_DIRECTORY
```

`flywire/extract_descending.py INPUT_DIRECTORY OUTPUT_DIRECTORY` rebuilds the sparse matrix and descending root-ID metadata. It requires the same `classification.csv.gz` and `connections.csv.gz` used by the earlier pathway extraction; source URLs and SHA-256 hashes are in `flywire/metadata.json`.

The updated local viewer can show a single run through this descending pathway and compare it with the controls. It is a visualization of synthetic computations, not a real Seeed or drone flight. The separate experimental goal-stop rule in [GOAL-RECOGNITION.md](GOAL-RECOGNITION.md) is still unreliable and is not included in this trajectory score.
