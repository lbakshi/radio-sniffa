# Live Seeed → fly-circuit diagnostic

The newer local viewer can display a real signal-processing proof of concept alongside the separate synthetic follower. The connected Seeed scans nearby BLE and Wi-Fi; the Mac reads its local USB-stream bridge and passes radio-derived features through the matched FlyWire model to descending-neuron model outputs. This demonstrates a **real sensor-to-model data path using one Seeed and the Mac**. It does not demonstrate that the model recognizes a location, identifies the iPhone, follows a trail, or controls a physical drone.

## Data flow

1. The existing Seeed firmware emits passive BLE and 2.4 GHz Wi-Fi scan observations to the Mac over USB. The local scanner service maintains the latest 20 windows.
2. The live diagnostic selects up to 27 observed signal identifiers by frequency in the initial rolling window and freezes their assignments for the viewer-server process. An identifier may belong to an access point, BLE advertisement or other nearby transmitter; no ownership is inferred. A changed or rotating identifier can disappear from the fixed mapping until the viewer server restarts.
3. For each mapped identifier, the first 27 input channels use its median RSSI over the windows, scaled from −100 to −25 dBm and clipped to that range. The next 27 inputs encode the fraction of windows in which it was observed. A missing identifier has both features zero. These mappings and normalizations are engineering choices, not biological RF sensors.
4. The 54 values drive the same FlyWire-derived ALPN → Kenyon → MBON → central-complex → descending-neuron model described in [DESCENDING.md](DESCENDING.md). It uses unsigned anatomical-count weights, an engineered top-5% Kenyon selection and an engineered model of central-complex activity; the outputs are not recordings of real neuron firing. The diagnostic does not apply the trained synthetic movement readout.
5. The viewer shows counts and 30 relative descending-output bars. The bars are normalized to the largest value in each update, so they support visual inspection of the pattern rather than a comparison of absolute amplitude over time. An entirely zero input now leaves the graph silent; the live diagnostic waits for at least three mapped signals before reporting activity.

The rolling window spans several seconds and does not mean every signal was heard simultaneously. Its median and presence features can be stale as the board moves. The Seeed itself performs radio scanning; graph inference runs on the Mac. No camera is involved.

## Privacy and evidence

Radio identifiers are held in the scanner and live-diagnostic process memory to maintain stable feature assignments. The new `/api/live` endpoint returns aggregate counts and anonymous model values, not device names or radio identifiers; the live diagnostic does not save those identifiers. The pre-existing local scanner `/data` endpoint still contains raw identifiers in its in-memory response. Both local services bind to `127.0.0.1`.

In a live check, 27 identifiers were mapped, 22 were present in the latest rolling window, 214 Kenyon-cell model values were active and 29 of 30 descending-output values were nonzero. Across six subsequent polls, six distinct scanner cycles produced six distinct model-output vectors, and no BLE/Wi-Fi identifiers appeared in the diagnostic response. These are snapshots, not evidence of spatial recognition or an advantage over a baseline.

`test_live_circuit.py` checks frozen feature assignments, omission of identifiers from the returned diagnostic values, numerical equivalence with the matched pathway, and zero-input behavior. `test_pathway.py`, `test_descending.py` and `test_demo.py` passed after the zero-input correction. The earlier phone-scene benchmark reproduced byte-for-byte after that correction. Those checks do not verify real-world navigation or stopping.

## Viewing

With the Seeed scanner bridge running locally on port 8765, start the synthetic viewer with:

```
OPENBLAS_NUM_THREADS=1 python3 demo_server.py
```

Open http://127.0.0.1:8767 and look for **Your Seeed, through the fly circuit** below the simulated room. If the scanner is unavailable or stale, the diagnostic reports that it is waiting. The simulation remains separate from the live input and continues to use a synthetic scene.

A follow-up used the connected board to compare earlier and later blocks of one live stream with artificial channel-permutation controls. All tested representations accepted all six later blocks; this is not a spatial recognition test. See [LIVE-REPEATABILITY.md](LIVE-REPEATABILITY.md).
