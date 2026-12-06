# Should the follower trust a repeated bearing?

A follower could compare its suggested bearing across several radio windows and hold its position if the suggestions disagree. I tested that idea in a synthetic L-trail task. At each of 20 new room layouts, the leader teaches 25 trail points using eight scans each. The follower has eight independently generated scans at each test start. Each scan independently produces a direction; their vector-average length is an agreement score between 0 and 1. A suggested bearing is offered only when at least four scans are valid and the agreement exceeds a threshold. Truth is used only to score the offered directions.

The table shows the strictest preselected threshold, 0.995. A bearing is “toward” when it has a positive component toward the goal, and “strongly away” when its cosine is less than -0.5. These categories leave a middle range uncounted. The baseline offers a bearing at every eligible location. Counts do not represent independent rooms or real hardware tests.

| Controller and synthetic set | Bearings offered | Toward | Strongly away | Mean bearing cosine |
| --- | ---: | ---: | ---: | ---: |
| Fly-derived, first set, all | 606/606 | 419 | 111 | 0.316 |
| Fly-derived, first set, agreement ≥ 0.995 | 103/606 | 82 | 11 | 0.471 |
| Fly-derived, new set, all | 601/601 | 420 | 94 | 0.282 |
| Fly-derived, new set, agreement ≥ 0.995 | 132/601 | 99 | 14 | 0.364 |
| Raw, new set, all | 601/601 | 411 | 118 | 0.298 |
| Raw, new set, agreement ≥ 0.995 | 100/601 | 63 | 30 | 0.267 |

The strict agreement filter improves the average fly-derived bearing in these synthetic sets but rejects most locations and still allows confidently wrong directions. On the raw baseline in the new set, it makes the mean bearing worse. Agreement is therefore **not a calibrated probability of correctness** or a reliable safety guarantee; it is an exploratory hold heuristic. No autonomous flight, arrival or physical validation was performed here. Eight separate synthetic windows also cost time and assume independently missing samples, unlike actual scanner scheduling.

The full results include all tested thresholds and per-room counts: [first set](agreement-confidence-results.json), [new set](agreement-confidence-confirmation.json). Reproduce with [validate_agreement_confidence.py](validate_agreement_confidence.py), optionally passing the first room seed (5101 or 7101).
