# Following a destination's radio fingerprint

This is a synthetic active-search experiment closer to the scent idea. A leader records eight noisy radio windows at a destination. A follower starts elsewhere and compares the radio mixture at four surrounding probe positions with that stored destination fingerprint, then moves toward the most similar probe. It repeats this 20 times. The controller receives no target coordinate or individual target identity; a common heading frame and idealized movement are supplied. The simulated target and other radio sources remain stationary. This tests a destination scent, not the full leader trail.

The fly-derived and shuffled methods score cosine similarity after their respective descending-pathway encodings. The raw method scores differences on shared observed radio channels. For each method the frozen-input control receives radio readings from the starting location regardless of its simulated motion. Controllers use the same random seed, room, starts, noise draws and missing-channel draws, though their physical paths can differ. True position is used only to evaluate distance to goal.

| Method | Input | Mean improvement in goal distance | Starts ending closer |
| --- | --- | ---: | ---: |
| Fly-derived | Spatial | 0.052 m | 97/189 |
| Fly-derived | Frozen control | -0.114 m | 88/189 |
| Shuffled network | Spatial | 0.339 m | 114/189 |
| Shuffled network | Frozen control | -0.203 m | 75/189 |
| Raw fingerprint | Spatial | 0.627 m | 134/189 |
| Raw fingerprint | Frozen control | -0.191 m | 77/189 |

Each result covers the same ten synthetic rooms and 189 starts. These starts share room conditions; no significance estimate is claimed. The single shuffled network and different raw similarity metric do not establish why the fly-derived method did poorly or prove a biological conclusion. The raw field is an idealized simulation with independent noise and missing observations; unlike the prior target-gradient experiment, temporal correlation was not included.

All methods traveled a median of 72 m due to the outward-and-return probes, and used 320 synthetic windows per start plus eight for the leader. There is no autonomous arrival rule, physical flight, or real Seeed measurement. At a 0.2-second window cadence, the follower's requested windows alone require 64 seconds; fresh radio observations per window are not guaranteed. The result supports further testing of raw fingerprint similarity as a baseline, while the current fly-derived encoding remains weak.

Reproduce with [validate_scent_probe.py](validate_scent_probe.py); per-room results are in [scent-probe-results.json](scent-probe-results.json).
