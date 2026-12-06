# Static field with a mapped grid: initial bearing

This is a synthetic follow-up to the single-trail experiment. A person is assumed to carry one receiver to 66 known positions in a room, collect radio fingerprints, and label the direction from each position to a known goal. The goal and 12 emitters remain fixed. This is substantially more supervision than a blind walk: the training coordinates, goal coordinate and a shared heading frame are supplied, not inferred from radio.

In each of ten synthetic rooms, the goal and 35 test starts are drawn independently. Test positions are at least 0.35 m from every teaching point and more than 1 m from the goal. Each point gets eight independent simulated scans with 2 dB noise and 25% independently missing signal readings; means use only observations actually present. Training and testing have separate random draws. A simulator-granted stable signal identity and a simplified smooth-plus-fluctuating field are assumed. This averaging requires eight scans per decision, not a demonstrated fresh bearing every 0.2 s. Room geometry, obstructions, changing orientation and real scan scheduling are not modeled.

The fly-derived and shuffled descending models use a learned ridge readout from each encoding to training directions. The raw baseline averages the goal directions of the four closest fingerprints. Each sees the same training and test data. To check whether the radio fingerprint matters, the wrong-fingerprint control cyclically reassigns another test point's reading to each point, and an action-only control always emits the average taught direction. True test coordinates are used only to score the command.

| Controller | Correct fingerprint: mean cosine | Wrong fingerprint | Mean taught direction |
|---|---:|---:|---:|
| Fly-derived descending model | 0.670 | 0.501 | 0.546 |
| Shuffled descending model | 0.775 | 0.437 | 0.546 |
| Raw four-neighbor matching | 0.940 | 0.352 | 0.546 |

Cosine 1 is directly toward the goal and 0 is perpendicular. The fly-derived model had a positive component toward the goal for 310/350 test starts and exceeded its wrong-fingerprint mean in all ten rooms. The raw baseline did so for 348/350 starts. These starts share just ten synthetic environments and cannot be treated as independent real-world trials. The raw and graph methods also use different readouts, so this is a practical comparison, not a clean experiment isolating wiring alone. The correct-fingerprint improvement shows that this synthetic mapped field contains usable directional information under these assumptions; it does not demonstrate a fly-wiring advantage, a working stopping rule, a complete trajectory, phone identification or physical-room navigation.

Results and per-room metrics are in `grid-bearing-results.jsonl`. Reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_grid_bearing.py`. The next meaningful physical check would use independent, labeled visits with one Seeed, compare against the same wrong-location and action-only controls, and measure fresh scan availability and bearing error without assuming the synthetic field's behavior.

## Full synthetic point-agent runs

We extended the same ten rooms and 350 starts into repeated 0.14 m point-agent movements, with up to 180 decisions. Each movement uses eight fresh synthetic scans; a separate stop detector takes three additional independent target readings per decision and stops after three consecutive threshold matches. The target identity is supplied. The threshold assumes 12 labeled readings at the goal and 12 at a point 1 m away; nine of ten rooms met the threshold-calibration rule. In the uncalibrated room no stop is allowed. Ground truth is used only after a stop to score whether it lies within 0.7 m of the goal.

| Movement method | Correct stops | False stops | Timeouts | Entered goal area without correct stop |
|---|---:|---:|---:|---:|
| Fly-derived descending model | 31/350 | 47/350 | 272/350 | 47/350 |
| Shuffled descending model | 47/350 | 48/350 | 255/350 | 76/350 |
| Raw fingerprint matching | 165/350 | 40/350 | 145/350 | 104/350 |
| Always use mean taught direction | 12/350 | 24/350 | 314/350 | 39/350 |

Near-pass counts overlap the false-stop and timeout columns. These are the same simulated rooms used for the initial-bearing test, not a new independent evaluation. The follower has perfect heading and instantaneous obstacle-free movement, the field is idealized, and the physical scanner's channel schedule is not modeled. Eleven separate synthetic observations per movement decision are more sensing than the requested 0.2-second cadence could generally guarantee. Stop decisions and target identity remain engineered assumptions. This is not a FlyGym body or flight test, and it does not prove real navigation or a connectome advantage. The raw method and graph methods use different readouts.

The complete per-room counts are in `grid-run-results.jsonl`; reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_grid_runs.py`.

## One synthetic window per decision

To approach the requested fast cadence, a further test uses just **one** synthetic radio window for both steering features and the target RSSI at each decision. A target missing from a window breaks the three-consecutive-reading stop condition; fewer than three visible radio features holds the agent in place. Training still averages eight synthetic windows per mapped point, and target threshold calibration still uses 12 near and 12 far readings. The same ten newly seeded synthetic rooms and 350 starts are used for both conditions below.

| Controller | One window: correct / false / timeout | Earlier multi-window method: correct / false / timeout |
|---|---:|---:|
| Fly-derived descending | 46 / 30 / 274 | 56 / 27 / 267 |
| Shuffled descending | 31 / 34 / 285 | 42 / 16 / 292 |
| Raw matching | 49 / 52 / 249 | 171 / 57 / 122 |
| Mean taught direction | 6 / 27 / 317 | 14 / 15 / 321 |

All ten rooms calibrated. These are complete-run outcomes, not independent biological experiments. The two conditions differ in both sensing and the stop decision: the multi-window method uses eight feature scans and a separate median of three target scans per decision, while the single-window method shares one reading for both. Noise draws and resulting trajectories differ, so the table does not isolate the causal contribution of scan count alone. The observed fly/shuffled difference in this small synthetic set is not evidence of a biological advantage.

One simulated window still unrealistically grants each of 12 sources an independent 75% probability of observation. It does not reproduce Wi-Fi channel cycling, address changes or correlated BLE advertising. A later asynchronous scanner measured approximately 0.2-second output windows, but Wi-Fi scans complete asynchronously and individual sources are not refreshed every window; see [CADENCE-EXPERIMENT.md](CADENCE-EXPERIMENT.md). This remains neither a flight nor a real-room navigation test. `grid-cadence-results.jsonl` has per-room counts; reproduce with `OPENBLAS_NUM_THREADS=1 python3 validate_grid_cadence.py`.
