# Seeed scanner cadence experiment

The user requested 0.2-second windows. The scanner's firmware set a 200 ms minimum loop duration, but a fresh 15-second host-side measurement found a median of 0.2427 s between received windows. In each check below, the collector measured timestamps when the local Mac monitor completed a window. It did not save signal identifiers or individual RSSI readings.

| Scanner build | Median received interval | Median BLE / Wi-Fi observations per window |
|---|---:|---:|
| Previous working build: 200 ms loop minimum, 60 ms Wi-Fi dwell | 0.2427 s | 8 / 1 |
| Candidate: 155 ms loop minimum, 60 ms Wi-Fi dwell | 0.2427 s | 8 / 2 |
| Candidate: 155 ms loop minimum, 20 ms Wi-Fi dwell | 0.2427 s | 9 / 1.5 |

Each condition was measured for 15 seconds at a different time. Signal counts change with the environment and cannot establish equal detection quality or the effect of dwell time. Both candidate uploads were hash-verified. Neither produced a measurable cadence improvement in these checks, so the previous working scanner build was re-uploaded and hash-verified. An isolated eight-second capture afterward received 33 windows and 477 observations; its temporary data file was deleted. The scanner is therefore restored to the earlier temporary radio firmware, **not** to the device's original pre-experiment firmware. The pre-experiment flash backup remains in `work/backup/esp32s3-original.bin`.

At that point, the synchronous Wi-Fi scan or radio coexistence appeared potentially involved, but those tests alone did not establish the bottleneck. The 0.2427 s numbers above are host receipt intervals, not direct measurement of Wi-Fi dwell or device processing time.

## Device timing and asynchronous scan

The monitor was updated to preserve the scanner's device timestamps, and a temporary instrumented firmware was used to time the stages. Over 62 windows, the device loop median was 243 ms, with 242 ms spent inside the synchronous Wi-Fi scan and approximately 1 ms in subsequent processing and output. The Mac received windows at a 0.2427-second median. This identifies the blocking scan call as the dominant measured stage in that build; it does not explain the internals of the driver or radio coexistence.

The device now runs the new `scanner_async/scanner_async.ino` build. BLE remains passive and windows are emitted about every 200 ms. Wi-Fi channel scans run asynchronously and results are included when each scan completes. Thus a Wi-Fi result may reflect a scan started in an earlier window, and a window with no Wi-Fi result does not mean there are no access points. Channels 1–11 are scanned sequentially; **this is not a full Wi-Fi scan every 0.2 seconds**, nor a guarantee that any BLE advertiser appears every window.

A 45-second live measurement found 224 windows, a 0.2000-second median host interval (0.1944–0.2053 s observed), zero missing sequence numbers in the collector, and a 200 ms median device loop. Aggregate Wi-Fi observations occurred at 11.49/s and BLE observations at 40.09/s in that run. For context, the earlier 15-second synchronous baseline had 10.27 Wi-Fi and 38.47 BLE observations per second. These are uncontrolled measurements at different times, not proof of equivalent detection probability or coverage. The 45-second sample does not establish long-term timing reliability.

The live heat grid, fly-circuit diagnostic and capture page were checked after the change. Of four isolated eight-second page-capture attempts on the new build, one was rejected as incomplete for a reason not yet isolated, and three passed (39, 39 and 25 windows); a separate direct capture also passed with 39 windows. The completeness guard prevented the rejected sample being saved. The faster firmware therefore meets the approximate 0.2-second window target in the measured stream, but capture reliability and individual Wi-Fi freshness need more testing. Temporary test captures were deleted.

A follow-up collected five direct eight-second captures, yielding 36–40 windows each with no missing sequence numbers within their spans; a subsequent isolated page capture passed with 39 windows. The earlier rejected capture did not recur, so its cause remains unknown. A stricter recorder guard now rejects gaps over one second even when the beginning and end of a capture contain readings. See [POSITION-CAPTURE.md](POSITION-CAPTURE.md).

The previous working scanner firmware remains available in `work/buildtmp`, and the separate pre-experiment flash backup remains in `work/backup/esp32s3-original.bin`.

`cadence-current.json`, `cadence-fast.json`, and `cadence-short-dwell.json` contain only aggregates. `measure_cadence.py` reproduces a 15-second measurement against the running local monitor; it does not reflash the device.
The new measurements are `cadence-profile.json`, `cadence-profile-baseline.json`, `cadence-async.json`, `cadence-async-repeat.json`, and `cadence-async-long.json`; `measure_cadence.py --duration 45` reproduces the longer aggregate check.
