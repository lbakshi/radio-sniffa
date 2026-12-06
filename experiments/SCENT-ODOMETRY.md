# Estimating a scent gradient from recent movement

This synthetic point-agent experiment replaces the prior turn-on-decline rule with a local regression. The leader records eight noisy windows at a stationary goal. The follower keeps the last 12 scent-similarity scores and its own simulated positions, fits a regularized local slope of score against displacement, and moves toward the estimated increasing direction with an alternating 30-degree exploration offset. It starts with eight exploratory movements. This is an engineered gradient estimate, not a reconstructed fly circuit. It assumes perfect heading, odometry and wall reflection; the true goal position is used only to score results. It receives no explicit goal coordinate or known target identity at runtime.

The negative control moves identically according to its own decisions, but its readings are generated from its original position, removing spatial information. Each pair uses the same 369 starts in 20 synthetic rooms and the same random seeds. Each run takes 60 movements, 0.2 m each, and uses four synthetic windows per decision. Median travel was 12 m. There is no arrival detection; being closer after 60 steps is not the same as finding or stopping at the target.

| Representation | Input | Mean improvement in goal distance | Starts ending closer |
| --- | --- | ---: | ---: |
| Fly-derived | Spatial | -0.101 m | 179/369 |
| Fly-derived | Frozen | -0.113 m | 167/369 |
| Shuffled network | Spatial | 0.128 m | 189/369 |
| Shuffled network | Frozen | -0.173 m | 155/369 |
| Raw fingerprint | Spatial | 1.063 m | 295/369 |
| Raw fingerprint | Frozen | -0.201 m | 160/369 |

The raw method shows a stronger spatial-input effect in this simplified model; the current fly-derived descending representation does not. These are paired starts clustered within 20 synthetic rooms, not independent real-world tests. The method assumes stationary sources, a known destination fingerprint, ideal movement and a simplified radio field with independent noise/dropout; real Seeed availability and delayed Wi-Fi results are not represented. Four windows per step require at least 0.8 s of listening, or at least 48 s per run, before movement and setup time. It is not simulated flight or real phone navigation.

Reproduce with [validate_scent_odometry.py](validate_scent_odometry.py); per-room results are in [scent-odometry-results.json](scent-odometry-results.json).

## Using Kenyon-cell activity as the scent representation

The same motion-based gradient estimator was tested using sparse Kenyon-cell activity rather than the full descending output. A shuffled input-to-Kenyon graph and raw fingerprints are controls. Ten rooms repeat seeds from the previous test and ten use new seeds; each method sees the same 375 starts across those 20 rooms. The turn and local-gradient rules remain engineered, and the follower still has perfect heading, odometry and wall reflection.

| Scent representation | Input | Mean improvement in goal distance | Starts ending closer |
| --- | --- | ---: | ---: |
| Fly-derived Kenyon activity | Spatial | 0.669 m | 254/375 |
| Fly-derived Kenyon activity | Frozen | -0.192 m | 161/375 |
| Shuffled Kenyon graph | Spatial | 0.566 m | 247/375 |
| Shuffled Kenyon graph | Frozen | -0.183 m | 158/375 |
| Raw fingerprint | Spatial | 1.000 m | 298/375 |
| Raw fingerprint | Frozen | -0.227 m | 157/375 |

In this synthetic model, the earlier fly-derived sensory layer gives the engineered gradient rule a useful spatial signal relative to its frozen-input control. The shuffled graph also works, and the raw baseline performs better; the result does not demonstrate an advantage for fly anatomy. These are correlated starts in 20 synthetic rooms, one graph shuffle, no confidence intervals, and a single simplified propagation model. The controller does not know when to stop, and its goal memory, four windows per decision, ideal odometry and wall feedback are still assumptions. This is not physical Seeed navigation or simulated flight.

Reproduce with [validate_kc_odometry.py](validate_kc_odometry.py); per-room results: [kc-odometry-results.json](kc-odometry-results.json).
