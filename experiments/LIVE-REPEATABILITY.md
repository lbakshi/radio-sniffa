# Can the fly circuit recognize a later reading from the Seeed?

This is a first **real-data repeatability check** using the connected Seeed, not a physical route-following test. It asks whether model representations from later non-overlapping time blocks resemble earlier blocks of the same live radio stream, and compares that result with artificially mismatched channel mixtures.

## Method

The collector received 112 consecutive sampling windows over about 30 seconds. It used the first 16 windows only to select and freeze 27 signal-to-input assignments (23 BLE addresses and four Wi-Fi identifiers in this sample). It then grouped the following 96 windows into twelve non-overlapping blocks of eight. The first six blocks supplied memory examples; the last six were held out in time.

Each block becomes 54 features: median RSSI and observed fraction for each selected identifier. We compared raw features, FlyWire ALPN→Kenyon activity, a degree-preserving shuffled version of that layer, and full FlyWire versus shuffled descending-neuron model outputs. The graph and radio-to-neuron mapping are the same engineered approximations described in [LIVE-CIRCUIT.md](LIVE-CIRCUIT.md).

For a basic negative control, the test permuted each block's paired RSSI/presence channels. It made 20 permutations per block. A nearest-memory cosine threshold was set from the 95th percentile of 120 **training** permutations, then evaluated on the six later blocks and 120 permutations derived from those later blocks. The output contains only aggregate counts, not identifiers or individual readings.

## Result

| Representation | Later blocks accepted | Artificial mismatches accepted |
|---|---:|---:|
| Raw radio features | 6/6 | 9/120 |
| Fly-wired Kenyon activity | 6/6 | 4/120 |
| Shuffled Kenyon wiring | 6/6 | 4/120 |
| Fly-wired descending outputs | 6/6 | 6/120 |
| Shuffled descending outputs | 6/6 | 3/120 |

The later six blocks were accepted by every method. The fly-wired representations did not show a clear advantage over shuffled wiring or raw features on this small check. Artificial mismatches are correlated permutations of only six held-out blocks, not 120 independent observations.

## What this does—and does not—show

This confirms that the real scanner stream can be mapped into the model, stored as a short sensory memory and compared with later data. It does **not** show that the source or receiver was stationary, that different room positions produce distinguishable fingerprints, that a phone signal was identified, or that any follower can navigate. A channel permutation is an artificial mismatch, **not** a recording from another physical location. The input-to-neuron assignments are arbitrary and frozen for one process; BLE address rotation and changing Wi-Fi visibility may invalidate them.

There are only six later blocks, collected within one short, uncontrolled session. The synthetic-negative thresholds are calibrated against the same style of synthetic permutation and cannot be interpreted as a real-world false-alarm rate. Genuine evidence for route recognition needs separate physical recordings at known different positions and repeat visits, ideally in a separate session.

## Reproduce

With the existing Seeed scanner bridge running on port 8765, Python, NumPy and SciPy installed, run from this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_live_repeatability.py
OPENBLAS_NUM_THREADS=1 python3 test_live_repeatability.py
```

The first command collects a new roughly 30-second live sample and prints aggregate metrics. It retains radio identifiers and individual measurements only in process memory and does not write them. The accompanying `live-repeatability-result.json` contains the aggregate results above. The focused test checks the time split, control counts and identifier omission using synthetic input; it does not validate spatial recognition or physical navigation.
