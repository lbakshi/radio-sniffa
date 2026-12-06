# What the Seeed's sampling rate changes

A follower cannot assume every signal appears in every 0.2-second observation. The earlier scanner build listened for BLE while rotating through one 2.4 GHz Wi-Fi channel per window. This experiment measures a short live snapshot from that earlier build and uses its **aggregate** timing and visibility patterns in an exploratory simulation.

A later firmware investigation identified the synchronous Wi-Fi scan as the dominant delay. The current asynchronous scanner reached a 0.200-second median in a 45-second host measurement; Wi-Fi results are intermittent and may cover a scan started in a previous window. See [CADENCE-EXPERIMENT.md](CADENCE-EXPERIMENT.md) for timing and reliability limits.

## Live snapshot

The already-running board produced 102 windows over 24.51 seconds, with a median interval of 0.243 seconds and no missing window sequence numbers in the collector. In that interval:

- 48 distinct BLE addresses appeared; 23 had at least eight observations. Among those 23, the median observed fraction between each address's first and last sighting was 35.8%, and the median within-address RSSI standard deviation was 2.24 dB.
- 46 distinct Wi-Fi access-point identifiers appeared; 17 had at least eight observations. Among those 17, the corresponding median observed fraction was 9.0%, and median within-identifier RSSI standard deviation was 0.6 dB. Wi-Fi channels rotate; an access point is not listened for in every window.
- For the selected BLE addresses, pooled observed→observed and missing→observed transitions were 0.511 and 0.297. These are descriptive numbers for this sample, not reliable universal probabilities.

**Limits:** this was an uncontrolled 25-second observation, not a measured stationary-room experiment. We do not know whether every source or person was stationary, whether BLE addresses rotated, or which signal belonged to the phone. Conditioning on addresses seen at least eight times and measuring between first and last sightings biases the visibility and transition estimates. The collection retained identifiers in memory only and saved only aggregate statistics in `live-sensor-summary.json`.

## Exploratory simulation

`validate_sampling.py` uses those aggregate BLE transition probabilities and median RSSI standard deviations as rough parameters. It assigns six synthetic sources to BLE and six to Wi-Fi, assumes Wi-Fi channels are scanned cyclically with an arbitrary 80% detection chance on a source's channel, and makes a simple two-state approximation for BLE visibility. Those assignments and the detection chance were **not measured**. All source locations are fixed in each synthetic room; source 0 is placed at the goal, but the policy is not told its position.

The leader pauses for 12 windows per teaching point in the simulation, then a follower begins at a different position and attempts to replay the learned trail. We compare using only the current observation (`TTL 1`) with holding each source's last reading for up to 12 windows (`TTL 12`). Each synthetic movement step is 0.14 m per 0.243-second window when a movement command is available. With a 12-window hold, a value can come from as many as 11 earlier steps—up to 2.67 seconds and 1.54 m of simulated travel. A held value is not a fresh detection.

Ten new synthetic rooms with 15 starts each were tested. The follower is scored if it **ever passes** within 0.7 m of the goal in 180 steps; it does not reliably recognize arrival or stop. Heading is perfect and the room has no obstacles or drone physics.

| Model | Current window only | Hold last reading up to 12 windows |
|---|---:|---:|
| Fly-wired through descending neurons | 44/150 | 41/150 |
| Degree-preserving shuffled graph | 38/150 | 45/150 |
| Raw features with learned readout | 46/150 | 43/150 |
| Missing-aware raw nearest-pattern readout | 42/150 | 54/150 |

With current-window-only observations, the simulated guard found fewer than three usable signal-strength features in **12,145 of 27,000 decision steps** and held position on those steps. The 12-window hold eliminated those guard events in this particular model, but supplied potentially stale values and did not improve the fly-wired pass count. These figures are simulated; the ten rooms, starts within a room, source mix, temporal behavior and thresholds are not independent real-world trials. They do not show that holding readings is generally harmful or that the fly wiring has an advantage.

The practical implication for the concept is to make scan timing, missing values and position/time alignment explicit. A short real-world route survey with separate repeat walks is still needed to see whether any of these simulated conclusions hold.

## Reproduce

With Python, NumPy and SciPy installed, run from this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_sampling.py
OPENBLAS_NUM_THREADS=1 python3 test_sampling.py
```

`sampling-results.jsonl` includes all five controls, two retention settings and per-room counts. The focused software check covers deterministic sensor state, retention boundaries and the all-missing guard; it does not validate the sensor model or physical motion. The browser simulation has not been changed to use these temporal sampling assumptions.
