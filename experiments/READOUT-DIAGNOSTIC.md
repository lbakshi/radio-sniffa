# Why changing the radio input barely changes steering

The existing simulated-flight controller trains a two-axis readout on the leader's trail directions. In 20 previously tested synthetic rooms, the mean cosine similarity between distinct training-location activations of the FlyWire-derived descending layer was 0.953; in 20 newly seeded rooms it was 0.941. These are highly similar normalized activity vectors. This is consistent with a limited input-dependent signal, but does not by itself prove why navigation fails.

I tested one simple adjustment: subtract the mean training activation and fit a centered ridge readout with an intercept. The same data and regularization were used for the baseline and centered versions. In each room, a correct-location input was also compared with a cyclically shifted, wrong-location input. Scores are mean cosine with the true goal direction, averaged over eligible starting points; larger is better.

| Synthetic rooms | Starts | Existing, correct | Existing, wrong | Centered, correct | Centered, wrong |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previously examined seeds | 598 | 0.3771 | 0.3767 | 0.3764 | 0.3768 |
| New seeds | 611 | 0.2954 | 0.2843 | 0.2934 | 0.2830 |

Centering did not improve the direction score or materially increase the benefit of the correct reading. It is therefore not adopted in the flight controller. These are initial-bearing tests, not full navigation trials; starts within each room are correlated.

A separate separation diagnostic sampled two noisy readings at each of 24 locations in each new room. Mean normalized raw-feature squared error was 0.0030 within a location and 0.0100 across locations, calculated on channels observed in both readings. The corresponding circuit-vector cosine was 0.9676 within a location and 0.9569 across locations. The synthetic raw signal contains a location-dependent difference, and the circuit retains a small difference in this metric; this does not establish that the difference is usable for navigation or carries through to real hardware.

The tested channel assignment, unsigned dynamics, synthetic propagation, and supervised readout are all engineered, not an experimentally validated fly motor circuit. Further improvements must be evaluated against raw and shuffled controls and held-out physical measurements.

Reproduce with [validate_centered_readout.py](validate_centered_readout.py) and [validate_fingerprint_separation.py](validate_fingerprint_separation.py). Per-room results: [centered-readout-results.jsonl](centered-readout-results.jsonl) and [fingerprint-separation.json](fingerprint-separation.json).
