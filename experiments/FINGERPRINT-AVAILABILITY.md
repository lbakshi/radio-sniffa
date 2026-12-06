# Can the Seeed form a fingerprint at 0.2 seconds?

In a new 25-second stationary capture, I used the first 20 windows to select the six most frequently observed BLE identifiers and six most frequently observed Wi-Fi identifiers. Selection used only those initial windows. The remaining 105 windows were grouped into nonoverlapping blocks. For each block I counted how many of the 12 selected identifiers appeared at least once. At least three channels is the minimum required by several of the existing experimental matching rules; meeting that count does not imply the fingerprint can identify a location.

| Listening block | Blocks | Median identifiers seen | Blocks with ≥3 | Blocks with ≥6 |
| --- | ---: | ---: | ---: | ---: |
| 1 window, nominally 0.2 s | 105 | 2 | 46/105 | 7/105 |
| 4 windows, nominally 0.8 s | 26 | 5 | 26/26 | 10/26 |
| 8 windows, nominally 1.6 s | 13 | 10 | 13/13 | 12/13 |

Accumulating windows improves channel availability in this one capture, at the cost of older and nonsimultaneous readings. Wi-Fi is scanned asynchronously: a reported observation can reflect an earlier scan. These measurements do not test a moving receiver, distinguish locations, establish that the phone is present, or prove that a 1.6-second fingerprint is reliable. The selected identifiers are the best observed in the warmup and may not be the phone or stay stable; they and the raw readings were not saved. Counts from different block sizes overlap in time and are not independent trials.

Reproduce with [measure_fingerprint_availability.py](measure_fingerprint_availability.py); the aggregate is [fingerprint-availability.json](fingerprint-availability.json).
