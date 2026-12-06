# Save a one-Seeed position test

`capture_positions.py` is a small local command-line recorder for a future physical test. No recording is started automatically. It reads the scanner's existing localhost stream and saves each completed eight-second sample immediately, so closing a browser cannot erase it. Each sample has a user-supplied location label and a `teach` or `test` tag; it does not infer coordinates, identify the phone, or command a drone.

A local browser interface is also available at http://127.0.0.1:8768 while `capture_page_server.py` is running. It shows scanner status, recording progress, saved samples and a button to compare visits once there are at least two taught positions and one test visit. If needed, start it from this directory with `OPENBLAS_NUM_THREADS=1 python3 capture_page_server.py`. A restart starts a new pseudonym session. The page can list and compare previous saved sessions, but cannot add samples to them or merge their anonymous identities. The session key remains only in memory. The server binds only to localhost; a sandbox may require local socket permission. The page cannot determine phone identity or the user's location.

For a useful comparison, leave radio sources fixed, keep the Seeed's orientation consistent, and choose several known positions. Capture each location as `teach`, then revisit in a different order and capture each as `test`. Location labels supply the ground truth; they are not positions inferred from RSSI. Repeating in another time period would be a stronger test, but a new recorder session deliberately uses different anonymous IDs and this prototype does not support matching across sessions.

When ready, with the existing scanner service on port 8765, run from the project root:

```
python3 outputs/pherom-prototype/capture_positions.py
```

At each position enter, for example, `A teach` or `A test`, and wait for the eight-second capture to finish. Enter `q` to finish. The command prints the local file path. It uses a random key held only in process memory to pseudonymize Wi-Fi and BLE identifiers consistently for that session. The key is not saved; the output has anonymous signal tokens, RSSI measurements, user-supplied labels and relative timing. The files are in `work/radio-position-captures/`, created with owner-only permissions. Pseudonymization is not a guarantee of anonymity; the local radio fingerprints may still be sensitive. BLE address rotation or changing radio availability can break identity continuity even during one session.

The collector rejects an empty capture and removes repeated scanner windows. A focused synthetic check verifies session pseudonyms, de-duplication, removal of raw identifiers and owner-only atomic saving: `cd outputs/pherom-prototype && python3 test_capture_positions.py`. This check does not demonstrate spatial recognition, navigation, or phone identity. The collector requires local access to the scanner service and has not been used to record any new physical movement.

The recorder also rejects incomplete streams instead of saving them as complete visits. For an eight-second capture it requires at least 12 new windows spanning at least four seconds, with a reading in the first two seconds and another in the last two, no gap over one second, and at least three observed signals. These are pragmatic data-quality checks, not evidence that the receiver or sources were stationary. Simulated interruptions at the end and in the middle were rejected without changing earlier saved samples.

With the faster asynchronous firmware, five later direct captures passed with 36, 40, 39, 39 and 40 windows. No sequence numbers were missing within their recorded spans; their largest within-capture gaps were 0.200–0.204 seconds. A separate temporary capture through the page server passed with 39 windows and was deleted. The earlier intermittent incomplete-capture failure did not recur in these checks, so its cause remains unknown. `capture-reliability-result.json` contains only aggregate timing; physical stationarity was not independently checked.

## Evaluate held-out visits

After a session, pass the printed session file path to the evaluator:

```
OPENBLAS_NUM_THREADS=1 python3 outputs/pherom-prototype/evaluate_positions.py /path/to/session.json
```

It selects up to 27 signal mappings using **teaching captures only**, then compares each separate held-out capture with the closest teaching capture using raw features, fly-derived Kenyon and descending representations, and their corresponding shuffled-graph controls. It reports aggregate correct, wrong and unclassified counts and an always-predict-the-most-common-teaching-label baseline. A sample with fewer than three mapped signals or an exact tie between location labels is left unclassified. The basic nearest-capture result may assign a new location to a known one.

When there are at least two usable teaching captures for *each* location, the evaluator also offers an experimental similarity guard. It leaves each teaching visit out in turn, finds its closest same-label teaching neighbor and uses the weakest of those similarities as a threshold. Held-out captures below it are unclassified. The guard is derived only from teaching visits and is not calibrated against real unfamiliar locations: it can still accept a new place or reject a genuine revisit. Counts are not calibrated probabilities and repeated captures in a single room are not independent trials.

For the unguarded nearest-capture result, the evaluator also enumerates distinct permutations of held-out position labels, preserving their counts, and reports how many score at least as well as the observed result. For example, with one test visit at each of two positions, a perfect 2/2 score occurs under one of the two label assignments, so the comparison is intrinsically weak. The calculation runs only for 2–12 held-out visits with at most 5,000 distinct arrangements and at least two different labels. It leaves predictions and unclassified visits fixed and does not retrain the model. It is a descriptive conditional check, not proof of chance performance or a valid significance test when visit order, drift or correlated samples violate exchangeability.

The graph's sensory mapping and activation dynamics are engineering choices; the comparison does not establish a biological advantage. The evaluator prints aggregate counts and omits the labels and signal tokens. `OPENBLAS_NUM_THREADS=1 python3 outputs/pherom-prototype/test_evaluate_positions.py` verifies the split, a simple synthetic match, missing-signal abstention and aggregate-only output. It has not been run on physical location data.

`test_capture_page.py` exercises synthetic captures, immediate saves, comparison of a previously saved file, invalid-path rejection and same-origin protection against an isolated local test server. No actual signal capture is performed by that test.

`validate_live_capture_page.py` separately exercised one actual eight-second Seeed capture through an isolated local test server without requesting physical movement. It received 32 windows containing 382 observations, verified that saved signal keys were pseudonymized and the temporary file was owner-only, then deleted the temporary file. This verifies the capture plumbing once, not the page's location comparison or any real-world position ground truth.

One separate live control assigned arbitrary position labels to successive blocks of the same receiver stream without requesting movement. Both fly-derived and shuffled representations matched both arbitrary held-out labels. With only two held-out blocks and no independent check of stationarity, this is not a performance estimate, but it demonstrates why a small apparent success is not proof of location recognition. See [STATIONARY-CONTROL.md](STATIONARY-CONTROL.md).

A follow-up using eight more blocks and balanced arbitrary relabelings found that the optional similarity guard can still accept many arbitrary labels. This does not measure a real-world false-accept rate; it does reinforce that the guard is not proof of position or phone identity.

## Kenyon comparison for future samples

The evaluator and capture page now include fly-derived and shuffled Kenyon representations in addition to raw and descending outputs. All mappings and any similarity thresholds are still derived only from teaching captures, and results are evaluated on separate test captures. The synthetic test verifies the new paths and missing-signal behavior; no new physical movement or phone identification was performed. Successful recognition would still require genuinely different labeled locations, repeated visits and independent controls.
