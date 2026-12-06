# Live stationary scent memory

The concept viewer now has a real Seeed sensory-memory demonstration. It requires no movement: when started, the local service uses 16 consecutive windows to fix the radio-to-input assignments, then six nonoverlapping eight-window blocks as memory. Each subsequent eight-window block is compared with the nearest stored example using raw features, modeled Kenyon-cell activity, and modeled descending activity. Scores are cosine similarities, not probabilities. When a sequence gap is observed the service resets and learns again; stale input shows a waiting state. Identifiers and samples are held only in local process memory, and the API returns only aggregate values.

A live check reached the comparing state using six stored blocks and 27 mapped signals. One subsequent block reported cosine similarities 0.9397 (raw), 0.8692 (Kenyon) and 1.0000 (descending, rounded to four decimals). These are one uncontrolled observation from a fixed receiver, not evidence of a recognizable phone or another location. A high descending score can reflect the model's previously observed low separation between different inputs, and is not proof of strong recognition. No real follower is controlled by this service.

The six memory blocks and their subsequent comparison are drawn from the same continuing stream. This demonstrates the data path and same-stream comparison, not the ability to distinguish rooms, locate a phone, infer direction, or follow a trail. Real validation requires labeled, separate location visits and negative controls.

The memory service is [live_scent_server.py](live_scent_server.py), served locally at port 8770. It relies on the scanner monitor on port 8765; restarting the service discards the memory and begins learning again. The synthetic unit check covers learning, identifier omission, sequence-gap reset, and stale state, but does not prove location recognition.

## Artificial mismatch control

The live display now shows one shuffled-channel control beside each real-reading score. The same random permutation is applied to each strength/presence pair, then compared with the same stored memory. This is an artificial altered input, not a reading from a different position. A live check after the service relearned its automatic memory produced these paired similarities for one block: raw 0.9502 versus shuffled 0.6385; Kenyon 0.8972 versus 0.2477; descending 0.9991 versus 0.9970. The near-identical descending scores make its apparent 1.00 match especially uninformative in this sample. These are single-block observations, not independent tests or calibrated accuracy.

The control is recomputed with each block and discarded; no identifiers or individual radio measurements are returned by the API. Restarting this temporary service resets its memory and starts another automatic learning period.

## Twenty consecutive live comparisons

A subsequent check collected aggregate scores from 20 consecutive nonoverlapping live blocks over 30.45 seconds, using the already learned memory. Each block was compared with one newly scrambled artificial control. The API rounds each similarity to four decimal places. No individual block or identifier was saved.

| Representation | Mean live similarity | Mean scrambled similarity | Live score greater than scrambled |
| --- | ---: | ---: | ---: |
| Raw | 0.9212 | 0.6692 | 20/20 |
| Kenyon model | 0.7502 | 0.1575 | 20/20 |
| Descending model | 0.9960 | 0.9391 | 16/20 |

The descending representation has a much smaller average separation in this sample. These blocks share one memory, one room and one uncontrolled interval; they are not independent physical experiments. The shuffled control is not a different room, and the results do not show a fly-wiring advantage, phone identification, or spatial navigation. Reproduce the aggregate measurement with [measure_live_scent_contrast.py](measure_live_scent_contrast.py); the saved aggregate is [live-scent-contrast.json](live-scent-contrast.json).
