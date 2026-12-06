# Following a taught sequence of radio scents

A synthetic leader walks an L-shaped path to a fixed target and records eight radio windows at each of 25 points. The follower starts elsewhere, with no goal coordinates or identity supplied to its controller. At each step it matches its current fingerprint against the saved sequence, advances a monotonic estimated trail index, and seeks the scent two indices ahead using the local odometry-based gradient estimator. Historical readings are re-scored against the currently selected scent. The first eight movements are exploratory. No actual Seeed movement or phone identification is involved.

The frozen-input control samples the follower's original position regardless of its simulated movement. A separate ablation ignores intermediate trail scents and seeks only the final destination fingerprint. All conditions share the same 375 starts in 20 newly seeded synthetic rooms, random seeds and radio draws. Each run makes 60 movements and has no stopping rule. “Ever near” means the simulator saw the point within 0.7 m of the goal at least once; it is not a recognized arrival.

| Representation | Memory | Input | Mean goal-distance improvement | Ending closer | Ever near |
| --- | --- | --- | ---: | ---: | ---: |
| Fly-derived Kenyon | Sequence | Spatial | 0.665 m | 252/375 | 87/375 |
| Fly-derived Kenyon | Sequence | Frozen | -0.164 m | 159/375 | 38/375 |
| Fly-derived Kenyon | Destination only | Spatial | 0.596 m | 244/375 | 87/375 |
| Shuffled Kenyon | Sequence | Spatial | 0.714 m | 264/375 | 94/375 |
| Shuffled Kenyon | Destination only | Spatial | 0.763 m | 259/375 | 102/375 |
| Raw | Sequence | Spatial | 1.015 m | 286/375 | 93/375 |
| Raw | Destination only | Spatial | 1.158 m | 302/375 | 101/375 |

Frozen controls for every condition and per-room results are in [sequence-ablation-results.json](sequence-ablation-results.json). The fly-derived sequence has a spatial-input effect in this idealized setup, but the destination-only ablation performs similarly and the shuffled and raw controls also work. These results do **not** establish that intermediate breadcrumbs improve the follower, that it retraces the leader's path, or that fly anatomy is superior. At the very first match, 53 of 375 fly-derived starts were assigned within two indices of the end; by the final step, 248 of 375 had advanced that far. The monotonic index can jump ahead on a misleading match and cannot correct backward, so its value is not proof of true route progress.

This is a 2D point agent with perfect heading, odometry and wall sensing, independent synthetic noise and missing signals, and a simplified stationary radio field. Teaching requests 200 synthetic windows and following requests 240 more; at 0.2 seconds per window this is at least 88 seconds, excluding movement. It has no stopping rule or flight physics. Starts within each room are correlated; no uncertainty intervals or physical navigation claims are established.

Reproduce with [validate_sequence_ablation.py](validate_sequence_ablation.py); the sequence implementation is [validate_sequence_gradient.py](validate_sequence_gradient.py).

## Limiting sequence-index jumps

A follow-up allows an unrestricted first match, because the follower may start anywhere. Thereafter the bounded matcher changes its estimated trail index by at most one point per movement step and can move backward. The earlier matcher advanced monotonically without a rate limit. The same 378 starts in 20 new synthetic rooms are used for both, with matched noise seeds. Thus the comparison changes both the rate limit and the ability to move backward.

The index-error metric compares the estimated trail index with the index of the geometrically nearest taught point, averaged over the run. Ground-truth positions are used only for that evaluation; being far off the trail or near a bend makes nearest-index error an imperfect proxy for correct recognition.

| Scent encoding | Matcher | Mean index error (of 25 points) | Mean distance to trail | Mean improvement toward goal | Ever within 0.7 m |
| --- | --- | ---: | ---: | ---: | ---: |
| Fly-derived Kenyon | Unbounded | 8.70 | 2.40 m | 0.676 m | 71/378 |
| Fly-derived Kenyon | Bounded | 5.64 | 2.39 m | 0.492 m | 77/378 |
| Shuffled Kenyon | Unbounded | 8.82 | 2.38 m | 0.770 m | 87/378 |
| Shuffled Kenyon | Bounded | 5.29 | 2.40 m | 0.487 m | 70/378 |
| Raw | Unbounded | 9.29 | 2.24 m | 0.966 m | 51/378 |
| Raw | Bounded | 4.84 | 2.17 m | 0.839 m | 47/378 |

The bounded matcher reduced this nearest-index error, but did not materially reduce average distance from the trail and reduced mean goal progress in these runs. It does not demonstrate faithful breadcrumb following. The “ever within” column is an evaluation-only near pass, not a detected stop. Frozen-input controls are included in [sequence-tracking-results.json](sequence-tracking-results.json). These are correlated starts in synthetic rooms, with ideal odometry, wall sensing, simplified independent radio noise and no flight or arrival rule.

Reproduce with [validate_sequence_tracking.py](validate_sequence_tracking.py).

## Multiple possible sequence positions

Another matcher maintains weights over all 25 trail indices instead of committing immediately to one. Its engineered transition rule assigns 60% weight to staying and 20% to moving one index in either direction; similarity scores update those weights. The score scaling differs between raw and Kenyon representations and was chosen for this experiment, not calibrated to real probabilities. The controller uses the highest-weight index and looks two scents ahead. This is a model of uncertainty, not a validated belief or a fly circuit reconstruction.

The comparison uses 366 paired starts in 20 new synthetic rooms, the same movement policy and the same seeds for each matcher. Index error is the distance in index units to the geometrically nearest trail point, averaged over the run; it is only an imperfect evaluation proxy.

| Encoding | Matcher | Mean index error | Mean distance to trail | Mean improvement toward goal | Ever within 0.7 m |
| --- | --- | ---: | ---: | ---: | ---: |
| Fly-derived Kenyon | Bounded | 5.62 | 2.25 m | 0.402 m | 60/366 |
| Fly-derived Kenyon | Multiple-position weights | 5.73 | 2.24 m | 0.362 m | 56/366 |
| Shuffled Kenyon | Bounded | 5.46 | 2.20 m | 0.469 m | 59/366 |
| Shuffled Kenyon | Multiple-position weights | 5.41 | 2.20 m | 0.499 m | 57/366 |
| Raw | Bounded | 5.45 | 2.02 m | 0.887 m | 53/366 |
| Raw | Multiple-position weights | 5.91 | 2.03 m | 0.826 m | 51/366 |

In this setup, maintaining multiple candidates did not materially improve trail proximity or the fly-derived index estimate. The comparison does not rule out better-calibrated methods: parameters and transitions were not tuned, samples within rooms are correlated, and the simplified radio field, ideal odometry and lack of stopping still apply. Frozen-input controls and per-room outcomes are in [sequence-belief-results.json](sequence-belief-results.json); reproduce with [validate_sequence_belief.py](validate_sequence_belief.py).

## Stationary radio attenuation across partitions

A further synthetic test adds two fixed, room-spanning radio attenuators: 6 dB is subtracted when the receiver and source lie on opposite sides of the vertical partition, and 4 dB across the horizontal partition. They affect signal strength only; the point agent can move through them, so they are not modeled physical walls. The same simplified field, target, route, starts and noise seeds are used with and without attenuation. The bounded matcher is used. The leader and follower both experience the same stationary attenuation.

| Encoding | Field | Mean goal-distance improvement | Ending closer | Ever within 0.7 m | Mean distance to trail |
| --- | --- | ---: | ---: | ---: | ---: |
| Fly-derived Kenyon | Standard | 0.616 m | 253/379 | 74/379 | 2.07 m |
| Fly-derived Kenyon | Partitioned radio | 0.570 m | 239/379 | 93/379 | 1.99 m |
| Shuffled Kenyon | Standard | 0.653 m | 251/379 | 91/379 | 2.06 m |
| Shuffled Kenyon | Partitioned radio | 0.650 m | 249/379 | 102/379 | 1.96 m |
| Raw | Standard | 0.881 m | 281/379 | 62/379 | 1.93 m |
| Raw | Partitioned radio | 1.095 m | 300/379 | 123/379 | 1.77 m |

The spatial effect remained under this particular attenuation rule, and the raw method improved on these metrics. The added discontinuities can create artificial radio landmarks; this is not evidence that walls improve real performance. There are 20 new synthetic rooms and 379 correlated starts per condition, one shuffled graph, no uncertainty interval, no physical collision model, no independent test of radio propagation, and no detected stop. Frozen-input controls and room-level results are in [sequence-partition-results.json](sequence-partition-results.json). Reproduce with [validate_sequence_partitions.py](validate_sequence_partitions.py).

## Replaying Seeed signal availability

A further test uses a fresh 25-second stationary Seeed capture to obtain anonymous present/absent patterns for six BLE and six Wi-Fi identifiers selected during the first 20 windows. It replays contiguous four- or eight-window segments of those patterns into the synthetic trail experiment; identifiers, actual RSSI values and individual masks are not saved. The 25 taught trail points each use eight windows and each of the 60 following decisions uses four. The same 379 starts in 20 new synthetic rooms are used for every condition. Within each availability condition, spatial and frozen controls share random seeds; noise draws differ between availability conditions.

| Encoding | Availability | Input | Mean goal-distance improvement | Ending closer | Ever within 0.7 m |
| --- | --- | --- | ---: | ---: | ---: |
| Fly-derived Kenyon | Ideal 75% independent | Spatial | 0.517 m | 237/379 | 70/379 |
| Fly-derived Kenyon | Ideal | Frozen | -0.082 m | 166/379 | 44/379 |
| Fly-derived Kenyon | Seeed-pattern replay | Spatial | 0.099 m | 198/379 | 33/379 |
| Fly-derived Kenyon | Seeed-pattern replay | Frozen | -0.053 m | 178/379 | 33/379 |
| Shuffled Kenyon | Seeed-pattern replay | Spatial | 0.230 m | 212/379 | 37/379 |
| Shuffled Kenyon | Seeed-pattern replay | Frozen | -0.253 m | 148/379 | 26/379 |
| Raw | Seeed-pattern replay | Spatial | 0.629 m | 251/379 | 54/379 |
| Raw | Seeed-pattern replay | Frozen | -0.150 m | 165/379 | 34/379 |

The fly-derived effect was smaller with this capture's sparse availability than with the idealized condition. This is not a physical navigation result: only presence patterns came from the Seeed; radio strengths and positions remain synthetic. Short mask segments are reused independently between decisions, the selected identifiers are the most available in the warmup, and asynchronous Wi-Fi observations are optimistically treated as current at the synthetic position. This does not validate a phone identity, stopping, flight, or real room generalization. The unlisted ideal shuffled and raw controls and room-level results are in [sequence-availability-results.json](sequence-availability-results.json).

Reproduce with [validate_sequence_availability.py](validate_sequence_availability.py) while the local scanner is live; because a new presence sample is collected, exact numbers will vary.

## Longer listening under Seeed availability

This follow-up uses a new 25-second stationary Seeed capture for anonymous presence patterns and compares four, eight and sixteen windows per follower decision. All runs share 374 starts in 20 new synthetic rooms and use the bounded trail matcher. The taught trail still uses eight windows at each of 25 points. The follower moves 60 times; “ever near” is an evaluation-only pass within 0.7 m, not a detected stop.

| Encoding | Windows per decision | Mean progress: spatial / frozen | Ending closer: spatial / frozen | Ever near: spatial |
| --- | ---: | ---: | ---: | ---: |
| Fly-derived Kenyon | 4 | 0.141 / -0.041 m | 197 / 185 | 50/374 |
| Fly-derived Kenyon | 8 | 0.174 / -0.048 m | 201 / 169 | 49/374 |
| Fly-derived Kenyon | 16 | 0.282 / -0.016 m | 210 / 182 | 53/374 |
| Raw | 4 | 0.456 / -0.117 m | 239 / 164 | 33/374 |
| Raw | 8 | 0.592 / -0.173 m | 253 / 149 | 48/374 |
| Raw | 16 | 0.607 / -0.082 m | 249 / 173 | 40/374 |

The sixteen-window fly-derived condition made more mean progress in this sample, but it still did not reliably approach or recognize the destination. Listening alone requires at least 48, 96, or 192 seconds respectively during following, plus at least 40 seconds for the 200 teaching windows, at a nominal 0.2 seconds per window; movement and scan latency add time. Changing the number of windows also changes noise draws and trajectories, so the rows do not isolate a clean causal effect of time alone.

Only presence patterns came from the Seeed; strengths and room positions are synthetic. Short mask segments are reused independently between decisions; Wi-Fi observations are optimistically treated as fresh, and no movement during listening is modeled. The follower still has perfect odometry and wall sensing and no stop rule or flight. Individual masks and identifiers are not stored. Reproduce with [validate_sequence_listening.py](validate_sequence_listening.py); aggregates and per-room outcomes are in [sequence-listening-results.json](sequence-listening-results.json).

## Rolling eight-window fingerprints

To test a faster update, this experiment compares two eight-window strategies using a new stationary Seeed availability capture. The **block** strategy collects eight windows at each position before moving. The **rolling** strategy starts with eight stationary windows, then incorporates one new window and moves 0.2 m each 0.2-second step, retaining seven older windows. The latter mixes simulated readings from earlier positions. Both use the same 377 starts in 20 new synthetic rooms and the bounded matcher; each spatial-input run has a frozen-reading control. Signal strengths and locations remain synthetic.

| Encoding | Strategy | Mean progress: spatial / frozen | Ending closer: spatial / frozen | Ever within 0.7 m: spatial |
| --- | --- | ---: | ---: | ---: |
| Fly-derived Kenyon | Eight-window blocks | 0.202 / -0.187 m | 217 / 164 | 46/377 |
| Fly-derived Kenyon | Rolling eight windows | -0.048 / -0.057 m | 172 / 177 | 32/377 |
| Raw | Eight-window blocks | 0.528 / -0.137 m | 245 / 173 | 50/377 |
| Raw | Rolling eight windows | 0.165 / -0.063 m | 204 / 180 | 38/377 |

In this sample the faster rolling strategy reduced the effect of spatial readings, especially for the fly-derived representation. The two strategies differ in sampling pattern, observation count, mask reuse and noise draws, so the difference cannot be attributed to motion blur alone. The rolling simulation assumes 0.2 m movement every 0.2 seconds (1 m/s), perfect odometry and instantaneous signal sampling. It replays contiguous availability masks but optimistically treats Wi-Fi reports as fresh at their modeled positions.

The follower requests 68 windows for the rolling run (eight warmup plus 60 updates), nominally 13.6 seconds, versus 480 windows or 96 seconds for eight-window blocks; both also require the same 200-window taught trail, nominally 40 seconds. Movement and scan timing are simplified. Starts share rooms, the captured masks come from one uncontrolled stationary sample, and “ever near” is not a detected stop. This is not a physical navigation or flight test.

Reproduce with [validate_sequence_rolling.py](validate_sequence_rolling.py); per-room results are in [sequence-rolling-results.json](sequence-rolling-results.json).

## Rolling fingerprints at different speeds

The same rolling eight-window strategy was tested at 0.05, 0.10 and 0.20 m per 0.2-second update (nominally 0.25, 0.50 and 1.00 m/s). Each run has the same 60 updates, so slower runs travel less distance. A new 25-second stationary Seeed capture supplies anonymous signal-presence patterns; strengths, movement and positions are synthetic. All conditions use the same 375 starts in 20 new synthetic rooms, with a frozen-reading control for each speed. The gradient estimator's regularization is held fixed, so slower movement also changes the scale of the spatial evidence relative to that estimator.

| Encoding | Speed | Mean progress: spatial / frozen | Ending closer: spatial / frozen | Median travel |
| --- | ---: | ---: | ---: | ---: |
| Fly-derived Kenyon | 0.25 m/s | 0.011 / -0.017 m | 190 / 177 | 3 m |
| Fly-derived Kenyon | 0.50 m/s | -0.050 / -0.075 m | 175 / 170 | 6 m |
| Fly-derived Kenyon | 1.00 m/s | 0.014 / -0.111 m | 190 / 174 | 12 m |
| Raw | 0.25 m/s | 0.028 / -0.026 m | 193 / 178 | 3 m |
| Raw | 0.50 m/s | -0.027 / -0.060 m | 180 / 164 | 6 m |
| Raw | 1.00 m/s | 0.123 / -0.107 m | 195 / 165 | 12 m |

Slower movement did not produce a clear improvement over the frozen control in this fixed-duration test. Because the runs cover different distances, share correlated starts within rooms, and use a fixed estimator scale, it does not establish whether slower movement would help given equal travel distance or a retuned controller. The model still assumes ideal odometry and wall sensing, current Wi-Fi reports, independent synthetic signal-strength noise, no arrival detector and no flight. Masks come from one short, fixed-receiver sample and are not saved.

Reproduce with [validate_rolling_speed.py](validate_rolling_speed.py); room-level results are in [rolling-speed-results.json](rolling-speed-results.json).
