# Broader calibration for destination recognition

A prior synthetic test had many false stops when the follower compared its readings with the leader's recorded destination fingerprint. This test keeps the same 20-cycle active-probe follower and three consecutive radio-match stop rule, and compares three threshold calibrations on 20 newly seeded rooms:

- **Trail 95th:** the 95th percentile of scores at labeled leader-trail points more than 1.5 m from the goal.
- **Trail maximum:** the maximum of those same scores, a stricter threshold.
- **Grid maximum:** the maximum score at labeled far points from a room-wide grid of up to 66 locations, excluding points within 1.5 m of the goal.

Every calibration point uses four synthetic windows; the destination memory uses eight. A physical grid survey would require much more labeled movement than a single trail. A 0.7 m radius defines a correct stop, and true positions are used for evaluation and for selecting calibration points, not as runtime controller inputs. Each method sees the same 376 starts across the 20 rooms. There is independent synthetic noise and dropout, but no realistic device orientation, obstructions, changing addresses, or flight dynamics.

| Controller | Calibration | Correct | False | Timeout | Rooms calibrated |
| --- | --- | ---: | ---: | ---: | ---: |
| Fly-derived | Trail 95th | 3 | 95 | 278 | 17/20 |
| Fly-derived | Trail maximum | 1 | 54 | 321 | 17/20 |
| Fly-derived | Grid maximum | 1 | 11 | 364 | 20/20 |
| Raw fingerprint | Trail 95th | 9 | 131 | 236 | 17/20 |
| Raw fingerprint | Trail maximum | 9 | 88 | 279 | 17/20 |
| Raw fingerprint | Grid maximum | 14 | 63 | 299 | 20/20 |

Uncalibrated rooms contribute timeouts. In this sample, stricter and broader background calibration reduced false stops but often made the follower fail to stop at all; even the broad raw calibration had 63 false stops. Since the grid changes both the sampled points and the threshold, and the follow-on paths change with each rule, this does not isolate a single causal effect. These are correlated starts in synthetic rooms, not real flight trials. None of these configurations establishes a usable autonomous stop rule.

Reproduce with [validate_scent_calibration.py](validate_scent_calibration.py). Room-level results: [scent-calibration-results.json](scent-calibration-results.json). The original trail-95 study is preserved in [SCENT-STOP.md](SCENT-STOP.md).
