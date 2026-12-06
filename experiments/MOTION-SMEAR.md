# Moving while collecting a fingerprint

Using a fresh 25-second stationary Seeed capture only for signal-presence patterns, this synthetic test compares three cases at the same 350 end positions in ten simulated rooms. Each destination bearing uses eight 0.2-second windows; the synthetic receiver either stays still, moves at 0.5 m/s in a randomly assigned direction during collection, or moves with Wi-Fi observations additionally delayed by a hypothetical 0.8 seconds. The delay is an experimental assumption, not a measured Wi-Fi latency. The test clips simulated paths at room boundaries.

The leader provides a dense 66-point coordinate-labeled synthetic grid. The models receive accumulated fingerprints, not test positions. The correct-reading score is the cosine between predicted bearing and true goal direction, with 1 meaning toward it; the wrong-reading control cyclically substitutes a reading from another test point. All 350 actual/shifted pairs were usable here.

| Synthetic sampling condition | Fly-derived: correct / wrong | Raw: correct / wrong |
| --- | ---: | ---: |
| Stationary | 0.681 / 0.560 | 0.785 / 0.435 |
| Moving | 0.699 / 0.565 | 0.806 / 0.466 |
| Moving, extra hypothetical Wi-Fi delay | 0.704 / 0.536 | 0.805 / 0.465 |

This particular simulation did **not** show a degradation from movement or the chosen added delay; its small changes should not be interpreted as evidence that motion helps. The synthetic field, noise, arbitrary random travel directions and one short replayed availability capture determine the outcome. The test does not model realistic multipath, true scan latency, orientation, flight, or arrival, and does not measure the physical phone's position. Positions within rooms are correlated, with only ten independent room seeds. No device identifiers or real signal strengths are saved.

Reproduce with [validate_motion_smear.py](validate_motion_smear.py); per-room results are in [motion-smear-results.json](motion-smear-results.json).
