# HOTEL_AVAILABILITY, second try (31 December 2026)

LoRA rank 8 on layers 8 to 23 of `minicheck-deberta-v3-large`, one run from our general start, with new rows that ask which room types are still
free from total, booked and closed counts (`hotel2.py`; every record invented). The package in `../adapters/` is the earlier one and is unchanged.

The 15 public pairs the network sent for this intent were **read before training**, to choose the kind of row. No pair was copied or reworded. They
are therefore a check, not an unseen test.

| Test | Bare foundation | Earlier package | This package |
|---|---|---|---|
| Real public pairs, 15, 32-bit floats | 11 | 11 | 12 |
| New counting pairs, 300 | 210 | 253 | 269 |
| Unrelated questions, 300 | 261 | 270 | 269 |
| Other families' public pairs, 194 | 149 | 152 | 151 |

Limits: we had set 285 of 300 counting pairs and 152 of 194 as the bar, and it misses both. Price lookups with no reference cannot be judged better
than chance.
