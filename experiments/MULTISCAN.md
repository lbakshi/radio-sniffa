# Testing wider RSSI encoding and three-scan integration

The target-cue experiment found that the existing motion input clipped strong RSSI values. A potential next step is to preserve those differences in the movement model and combine several readings before moving. This is a paired **synthetic** test of that idea; it does not use labeled locations from the real Seeed.

## Methods

Each simulated room has a fixed, known target transmitter at the destination. A leader supplies an L-shaped route and 25 direction labels. The follower begins at 15 positions away from the destination and sees no coordinates during its decisions. An engineered motor readout maps FlyWire descending-neuron activity to 2D movement. Identical shuffled-wiring and raw-feature controls use the same source scenes and stop rule.

Each decision collects **three synthetic radio scans at the same simulated position**. The same three readings feed both movement and the separately engineered target-RSSI stop detector. We compare four input representations:

- `contrast_single`: use the final scan and the existing clipped motion transform.
- `wide_single`: use the final scan, a wider −100 to −25 dBm scaling and an explicit observed/missing feature.
- `contrast_three`: use the per-signal median of the available three readings with the clipped transform.
- `wide_three`: use the per-signal median with the wider scaling and observed fraction.

The phone-like target's unclipped RSSI is handled separately for stopping. Its identity is assumed known. The simulated leader supplies near/far samples to set its threshold; three consecutive positive decisions trigger a stop. A correct stop is within 0.7 m; a stop outside is false, and no stop within 180 decisions is a timeout. The simulator uses position to generate radio readings and score the outcome, not as a policy input.

All four representations and all three controllers were run in ten new synthetic rooms (seeds 1301–1310) after an initial three-room development run. Each controller is trained separately on its own room's leader trail: the rooms are new relative to development, not zero-shot deployment to an untrained room. Starts within a room are correlated, and the radio model uses independent 2 dB Gaussian noise and 25% independent missing readings. It does not model real BLE advertising, the Seeed's channel schedule, body blocking or interference.

## Noisy held-out-room results

Each cell is **correct stops / false stops / timeouts**, out of 150 starts across ten rooms.

| Movement input | Fly-wired descending | Shuffled graph | Raw features |
|---|---:|---:|---:|
| Contrast, final scan | 14 / 31 / 105 | 12 / 40 / 98 | 6 / 47 / 97 |
| Wide, final scan | 12 / 37 / 101 | 12 / 35 / 103 | 11 / 42 / 97 |
| Contrast, median of three | 11 / 32 / 107 | 10 / 38 / 102 | 9 / 47 / 94 |
| Wide, median of three | 11 / 35 / 104 | 10 / 36 / 104 | 12 / 41 / 97 |

Preserving strong-signal differences is technically important—the old transform maps distinct strong values to the same input—but these variants did not establish a reliable improvement in goal stopping or a fly-wiring advantage. The stop cue and off-route navigation can still fail. All 12 configurations had zero movement-guard events for insufficient signals in this simulation; that reflects its relatively generous 12-source independent-dropout assumptions and should not be generalized to the real scanner.

Three scan windows correspond to roughly 0.73 seconds at the 0.243-second median measured in one uncontrolled Seeed snapshot, before any other processing or motion delay. The simulator samples all three at a stationary position with no latency or aircraft dynamics, so it does not show whether real continuous flight could use this approach.

## Reproduce

With Python, NumPy and SciPy installed, from this directory:

```
OPENBLAS_NUM_THREADS=1 python3 validate_multiscan.py 1301 1311
OPENBLAS_NUM_THREADS=1 python3 test_multiscan.py
```

`multiscan-results.jsonl` contains the held-out-room results and per-room counts; `multiscan-development.jsonl` contains the earlier three-room run. The focused test checks strong-signal scaling, missing-value behavior, and all-inputs-missing guards. The browser viewer remains on the earlier single-scan movement representation and does not incorporate these experimental variants.
