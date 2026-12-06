# Follow-up: calibrating the fly sensory layer

The earlier model selected the 22 strongest Kenyon-cell responses globally. Cells with consistently large responses could dominate this sparse code even if their responses changed little across the room. This test asks whether normalizing each cell's activation using the mean and standard deviation of its responses at teaching positions improves the resulting sensorimotor policy. The calibrated model still selects 22 cells per reading. This normalization is an engineering choice; it is not an inferred biological rule.

## Method

`validate_calibration.py` compares calibrated and uncalibrated fly-wired and row-shuffled encoders, plus a raw-radio baseline. Every controller is trained separately for each of ten stationary synthetic rooms (seeds 301–310, distinct from the previous 101–110). Each room has 66 labeled teaching points and 67 different test starts. The closest test start is approximately 5 cm from a teaching point. Each method receives the same input transformation and, within each test run, the same random seed for sensor noise and missing-data masks. The environment's emitters do not move.

Success is reaching within 0.7 m of the known goal in at most 180 straight point-mass steps. The goal is used to generate supervised movement labels and evaluate success, not as a runtime input. Test radio values come from the synthetic field, not the ESP32. For the noisy condition, independent Gaussian noise with a 2 dB standard deviation is added to every synthetic source measurement during both training and testing. This model is not a complete representation of BLE/Wi-Fi radio noise. A separate condition independently hides each source with 25% probability in each reading; that simplification is not a model of actual Wi-Fi channel scheduling or BLE advertising. There are no obstacles, altitude, drone dynamics, antenna direction, or unknown pose. Results are exploratory: the input transformation and other parameters were chosen during earlier simulator development.

## Results: nearest-pattern readout

| Synthetic condition | Fly wiring | Calibrated fly | Calibrated shuffled wiring | Raw fingerprints | Raw, missing-aware |
|---|---:|---:|---:|---:|---:|
| No noise or missing readings | 48.4% | 36.1% | 40.9% | 76.3% | 49.9% |
| 2 dB noise | 37.0% | 44.9% | 46.4% | 50.1% | 36.9% |
| 2 dB noise + 25% missing | 25.8% | 30.4% | 31.0% | 4.5% | 27.6% |

Each rate covers 670 starts grouped into ten rooms; starts within the same room are not independent experiments. In the noisy condition, calibrated fly wiring outscored calibrated shuffled wiring in four rooms, tied in one, and lost in five. Per-room counts and all linear-readout results are in `calibration-results.jsonl`.

The missing-aware raw baseline compares signal-strength features observed in both samples and requires at least three matches; unlike the ordinary raw baseline, it does not treat missing signals as matching measured zeros. Calibration helped the fly model under these artificial noisy conditions, but hurt its nearest-pattern performance without noise. It did **not** beat the calibrated shuffled control in any aggregate condition. Under 25% missing readings, it slightly exceeded the missing-aware raw baseline, but these exploratory results use a single shuffled matrix and arbitrary simulation parameters. Therefore it is not a demonstrated fly-connectome advantage, and this experiment does not establish a dependable radio-guided follower. It remains an interesting candidate for a properly separated real-data study.

## Reproduce

From any directory, run:

```
OPENBLAS_NUM_THREADS=1 python3 /path/to/pherom-prototype/validate_calibration.py
```

It requires NumPy and reads `fly_matrix.csv` next to the script. The saved JSON lines were produced with this script. For a defensible next result, acquire separate live sessions with stationary emitters, held-out spatial regions, realistic missing readings, repeated shuffles and actual Seeed timing; evaluate the trained controller against a raw-signal baseline and a non-learning rule.

## Live sensor snapshot

A single already-running Seeed snapshot contained 20 sampling windows spanning 4.61 seconds. It contained 34 distinct observed BLE addresses; 21 appeared in at least five windows, and the median within-address RSSI standard deviation among those 21 was 2.5 dB. It contained 45 observed Wi-Fi access-point identifiers, none with five observations in those 20 windows. Wi-Fi scanning rotates through channels, so sparse Wi-Fi observations are expected at this window length. This is a short observational snapshot: device movement and environmental changes were not controlled, addresses can rotate, and it is not a room survey or a characterization of all radio conditions. No device identifiers from the snapshot were saved in this report.
