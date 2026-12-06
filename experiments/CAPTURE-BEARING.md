# Offline bearing evaluation for future Seeed captures

This evaluator provides a concrete next step after real labeled captures exist; it does not collect new data or command a drone. Supply a session from the local position recorder and a separate JSON geometry file containing the coordinates of labeled positions and a goal label. [bearing-geometry-example.json](bearing-geometry-example.json) is a fictional example; its coordinates are not measurements of the user's room.

The recorder assigns the teach/test split from the operator’s choice; it cannot verify that a test capture was made on a separate return visit or at the stated location. Capture windows retain elapsed time within a recording, not absolute capture times or physical position. Do not interpret a result as independent validation unless the operator actually moves away and returns for each test visit. Reusing a recording or capturing the same visit twice can inflate apparent performance.

The evaluator selects signal-to-input mappings using teaching captures only. Each held-out capture is matched to its nearest taught fingerprint using raw inputs, fly-derived Kenyon activity, and shuffled Kenyon activity. The assumed map gives a vector from the predicted taught position toward the supplied goal. The held-out visit label and its supplied coordinates are used only to score that vector against the true goal bearing. A cyclic shift of the predictions across scorable held-out visits gives an other-reading control; an average taught direction is another baseline. For only one scorable visit, the shifted control is unavailable. Shifted readings may come from the same physical position, so they are a weak control when labels repeat.

Results report aggregate cosine (1 = directly toward the supplied goal; 0 = perpendicular), counts with a positive component toward it, and unclassified/unscorable counts. The evaluator omits individual labels, coordinates and signal identifiers in its output. It rejects captures with fewer than three mapped signals, ambiguous ties, and cases where the predicted position is the goal and no direction can be formed. It does not reject every out-of-map fingerprint, establish a calibrated confidence, identify a phone, infer coordinates, provide heading, or test closed-loop navigation. A common coordinate/heading frame and measured coordinates for teaching and test labels are assumed. Captures from a different pseudonym session cannot be matched.

Example invocation, once the user has collected and labeled a real session and supplied real geometry:

```
OPENBLAS_NUM_THREADS=1 python3 outputs/pherom-prototype/evaluate_capture_bearing.py /path/to/session.json /path/to/geometry.json
```

The test [test_capture_bearing.py](test_capture_bearing.py) uses synthetic data to check held-out predictions, the shifted-input baseline, missing-signal abstention and aggregate-only output. No real movement or real-room performance evaluation was performed for this addition.

## Capture-page form

The local capture page at http://127.0.0.1:8768 now has an optional “test a bearing” section for the **current** session. Once there are at least two taught positions and a held-out visit, enter measured X/Y coordinates in meters and select a taught goal. The page shows aggregate raw, Kenyon and shuffled-Kenyon scores and the shifted-reading control when available. Coordinates are held in the page and sent only to the localhost capture service for the calculation; they are not saved by this feature. Reloading the page clears the coordinate entries. Earlier saved sessions remain available through the command-line evaluator.

The endpoint rejects requests from a different origin and returns aggregate results without individual identifiers or coordinates. Synthetic local-server tests cover the origin check, valid and invalid geometry, unchanged saved captures and aggregate-only output. These tests do not establish real-world bearing accuracy.
