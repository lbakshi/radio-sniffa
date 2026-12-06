# Synthetic bearing with Seeed observation patterns

This experiment combines a new 25-second stationary Seeed capture with the synthetic labeled-grid bearing test. The first 20 real windows select six frequently observed BLE and six Wi-Fi identifiers; the following windows provide only their present/absent patterns. No identifiers, RSSI readings, or individual masks are saved. The synthetic model reuses contiguous segments of those masks independently at each simulated point. Thus this is **not** a real room survey: synthetic RSSI and propagation still provide all spatial information.

Ten synthetic rooms each supply 66 labeled teaching points and 35 test starts. Each teaching fingerprint uses eight windows. At a test start the controller uses either one or eight windows. The fly-derived controller uses a trained descending-pathway readout; the raw baseline uses shared-channel fingerprint matching. The test requires at least three observed channels to offer a bearing. A cyclically shifted, wrong-location reading is the control. Bearing cosine is scored against the true goal direction; higher is better. The score columns include only starts for which both actual and shifted inputs produce valid bearings, which is a selected subset when coverage is low.

| Availability model | Decision windows | Controller | Valid bearings | Paired score: correct / wrong reading |
| --- | ---: | --- | ---: | ---: |
| Seeed patterns | 1 | Fly-derived | 181/350 | 0.492 / 0.424 (102 paired) |
| Seeed patterns | 1 | Raw | 181/350 | 0.639 / 0.328 (102 paired) |
| Seeed patterns | 8 | Fly-derived | 350/350 | 0.597 / 0.419 |
| Seeed patterns | 8 | Raw | 350/350 | 0.720 / 0.327 |
| 75% independent availability | 1 | Fly-derived | 350/350 | 0.577 / 0.417 |
| 75% independent availability | 1 | Raw | 350/350 | 0.772 / 0.339 |
| 75% independent availability | 8 | Fly-derived | 350/350 | 0.653 / 0.421 |
| 75% independent availability | 8 | Raw | 350/350 | 0.816 / 0.346 |

Observed availability sharply reduced one-window coverage in this sample. Eight-window accumulation restored coverage in these synthetic runs, but costs roughly 1.6 seconds of listening and assumes the receiver stays sufficiently stationary. The simulation optimistically treats delayed Wi-Fi reports as though they were fresh at the synthetic position, and the replayed masks come from one short stationary capture, not independent rooms. Starts share the same ten synthetic fields; these scores are not independent real-world validation. The single-window scores are evaluated on fewer, potentially easier starts, so their scores are not directly comparable to eight-window scores.

The follower is given a dense coordinate-labeled grid and an ideal shared heading; no actual iPhone is identified. There is no flight or stopping test. Reproduce with [validate_observed_availability.py](validate_observed_availability.py) while the local scanner is live; results are in [observed-availability-results.json](observed-availability-results.json).
