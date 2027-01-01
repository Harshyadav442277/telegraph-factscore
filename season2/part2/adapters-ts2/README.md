# TEXT_SUMMARIZATION, reference round (1 January 2027)

LoRA on `minicheck-deberta-v3-large`, one run continued from `../../minicheck-ref/TEXT_SUMMARIZATION/v1/` (registration 802), which was trained
without reference answers. The new rows carry a reference: that run's own summaries, and the same with one fact changed or swapped for another
document's (`ts2.py`).

| Test | Bare foundation | Earlier package | This package |
|---|---|---|---|
| Real public pairs, 15, released engine | not run | 14 | 14 |
| Same 15, 32-bit floats | 11 | 14 | 14 |
| Held-out pairs of the earlier run, 800 | 666 | 757 | 768 |
| New changed-fact pairs, 400 (held-out documents) | 364 | 385 | 390 |
| Unrelated questions, 300 | 261 | 258 | 267 |

Limits: no gain on the 15 real pairs. The gain on the new pairs is not statistically significant (McNemar p = 0.23), which was one of the four
conditions set before training; the other three were met.
