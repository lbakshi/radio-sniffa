# Repeated scans on a single taught trail

This experiment tests the requested leader-trail idea without requiring a user to move hardware. In each of 20 new synthetic stationary-source rooms, a leader follows an L-shaped path to a stationary target. Its 25 path points are labeled with the direction of its next movement. Each test uses 612 eligible starts across the 20 rooms; the follower receives a simulated reading, not its position. True position is used only to score its first commanded bearing toward the goal. A cyclically shifted reading from another start is the wrong-location control.

Both methods use the same readings and trail labels. The fly-derived method uses the existing descending-pathway encoder and ridge readout; the raw method matches the four closest radio fingerprints and votes with their recorded directions. The one-scan condition takes the first of the eight readings used in the eight-scan condition. Averaging includes only samples where a channel was observed. Readings use 2 dB synthetic noise and a 25% independent missing probability. Eight scans at each decision require additional sensing time; no fresh eight-scan bearing every 0.2 seconds has been established.

| Scans per point | Controller | Correct-reading bearing cosine | Wrong-location reading |
| --- | --- | ---: | ---: |
| 1 | Fly-derived | 0.2823 | 0.2579 |
| 8 | Fly-derived | 0.2636 | 0.2541 |
| 1 | Raw matching | 0.2737 | 0.2516 |
| 8 | Raw matching | 0.2885 | 0.2147 |

One means straight toward the target; zero means perpendicular. In this experiment eight readings did not improve the fly-derived initial bearing. Raw matching had a larger gap between correct and wrong inputs with eight readings, though its absolute bearing improved only slightly. This is an exploratory synthetic comparison; observations within a room are correlated, the methods use different readouts, and no confidence intervals or complete navigation tests are included. It does not show a connectome advantage or establish real-world performance. Direction labels and a shared heading frame are supplied by the leader.

Reproduce with [validate_trail_averaging.py](validate_trail_averaging.py); per-room results are in [trail-averaging-results.json](trail-averaging-results.json).
