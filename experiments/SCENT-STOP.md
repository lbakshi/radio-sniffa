# Can destination scent trigger a stop?

The destination-fingerprint probe experiment moved toward a matching synthetic radio mixture but had no arrival rule. This follow-up adds one. The leader records eight simulated radio windows at the goal and four at each labeled trail point more than 1.5 m away. For each method, the 95th percentile of its far-point similarities is the stop threshold. A run holds position after a candidate match, and stops only after three consecutive matching decisions; each decision averages four independent simulated windows. The follower's true position is not used to decide when to stop.

A simulated stop is correct only if its position is within 0.7 m of the goal; other stops are false. Each run has at most 20 cycles of destination checking and active four-direction probing. In 20 newly seeded stationary-source rooms, with 2 dB independent noise and 25% independently missing readings, the outcomes were:

| Similarity method | Correct stops | False stops | Timeouts | Starts |
| --- | ---: | ---: | ---: | ---: |
| Fly-derived descending activity | 3 | 106 | 271 | 380 |
| Shuffled network | 5 | 94 | 281 | 380 |
| Raw shared-channel fingerprints | 3 | 134 | 243 | 380 |

Only 15 of 20 rooms provided at least four sufficiently distant leader-trail calibration points. Runs in the other five are counted as timeouts, because no threshold can be established. The methods share starts and random seeds; locations within a room are correlated. These counts depend on the arbitrary 95th percentile, three confirmations, noisy synthetic field, and movement policy; a different detector might perform differently.

The result does not support autonomous stopping. The repeated comparisons produce many false matches even though the threshold uses far-location examples. The experiment has known shared heading and idealized perfect motion, but no real phone identity, physical Seeed data, temporal noise correlation, drone, or Flybody flight. The active-probe method is also expensive in movement and sensing; see [SCENT-PROBE.md](SCENT-PROBE.md).

Run [validate_scent_stop.py](validate_scent_stop.py); room-level counts are in [scent-stop-results.json](scent-stop-results.json).
