# Continuous synthetic scent following

This tests a cheaper point-agent alternative to four outward-and-return probes. A simulated leader records eight radio windows at the stationary goal. The follower starts elsewhere with a random heading. Each step it averages four synthetic windows and compares the current fingerprint's similarity to the stored goal scent with the previous step. If the score falls, it turns 90 degrees, alternating left and right on successive turns; otherwise it continues forward. A perfect wall sensor and reflection are assumed. The follower does not receive the goal position or identify an individual target signal. There is no stop rule.

The frozen-input control follows the same rules, but receives readings from its initial location regardless of movement. Each pair shares the same 365 starting positions across 20 synthetic rooms, random seeds and noise/missing draws. Every run takes 60 steps of 0.2 m; true goal distance is used only for evaluation.

| Similarity representation | Input | Mean improvement in goal distance | Starts ending closer |
| --- | --- | ---: | ---: |
| Fly-derived | Spatial | 0.069 m | 187/365 |
| Fly-derived | Frozen | -0.052 m | 170/365 |
| Shuffled network | Spatial | -0.062 m | 164/365 |
| Shuffled network | Frozen | -0.111 m | 169/365 |
| Raw fingerprint | Spatial | 0.139 m | 186/365 |
| Raw fingerprint | Frozen | -0.103 m | 170/365 |

Median travel was 12 m in each condition, compared with 72 m in the earlier probe experiment, but the experiments use different rooms, budgets and behavior and are not a direct controlled efficiency comparison. Each run requested 240 synthetic observation windows, a nominal minimum of 48 seconds at 0.2 seconds per window, excluding movement time. The median run turned about 29 times in 60 steps, consistent with frequent score fluctuations. Small mean differences do not demonstrate reliable homing or a fly-wiring advantage; starts within a room are correlated, one shuffled graph was used, and there are no confidence intervals or actual BLE/Wi-Fi channel scheduling.

This is an engineered 2D point agent with instantaneous wall detection, independent synthetic noise and dropout, and no arrival, body dynamics or flight test. It does not use a real phone or a physical Seeed route. The experiment indicates that this simple continuous rule needs improvement, not that radio scent tracking is impossible.

Reproduce with [validate_scent_casting.py](validate_scent_casting.py); per-room results: [scent-casting-results.json](scent-casting-results.json).

## Noise-calibrated turns

A follow-up estimates a turning margin from 32 independent, stationary destination comparisons (four synthetic windows each). The margin is the 75th percentile of absolute changes between successive calibration scores. During movement, the follower turns only if similarity falls by more than this margin. The margin is calculated separately for each room and representation; the test uses 20 newly seeded rooms and the same starts and random seeds across conditions. The leader's calibration requires 128 additional windows—at least 25.6 seconds at the nominal window rate, excluding other setup.

| Representation | Margin | Spatial: mean improvement / ending closer | Frozen: mean improvement / ending closer | Median turns, spatial |
| --- | --- | ---: | ---: | ---: |
| Fly-derived | None | -0.052 m / 185 of 376 | -0.137 m / 184 | 29 |
| Fly-derived | Calibrated | 0.032 m / 192 of 376 | -0.017 m / 188 | 9 |
| Shuffled | None | -0.022 m / 193 of 376 | -0.219 m / 175 | 29 |
| Shuffled | Calibrated | -0.023 m / 201 of 376 | -0.004 m / 185 | 11 |
| Raw | None | 0.086 m / 210 of 376 | -0.055 m / 182 | 29 |
| Raw | Calibrated | 0.016 m / 192 of 376 | -0.131 m / 185 | 22 |

The threshold reduced turns, especially for the two network representations, but did not establish reliable homing or a wiring advantage. Calibration uses a simplified synthetic signal model and independent missing observations; a margin estimated at the destination may not represent noise elsewhere. The controller still has perfect wall feedback, consumes four windows per step, and lacks arrival detection or physical flight. Starts in the same room are correlated; no significance estimate is claimed.

Reproduce with [validate_casting_threshold.py](validate_casting_threshold.py); results: [casting-threshold-results.json](casting-threshold-results.json).
