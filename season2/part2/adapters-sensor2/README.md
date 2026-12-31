# SENSOR_TELEMETRY_VERIFY, second try (31 December 2026)

LoRA rank 8 on all layers of `minicheck-deberta-v3-large`, one run continued from the package in `../adapters-r3/`, with new rows that must be
decided from the question and answer alone: the tolerance verdict, the unit asked for, a possible magnitude, the sensor asked for (`sensor2.py`;
every device and number invented). The earlier package is unchanged.

The 30 public pairs the network had sent for this intent were **read before training**. No pair was copied or reworded, but the kinds of row and some
answer field names (`design_target_c`, `thermal_band` and others) and the `-other` id suffix follow them.

| Test | Bare foundation | Earlier package | This package |
|---|---|---|---|
| Real public pairs, two batches of 15, released engine | 12, 10 | 13, 12 | 13, 11 |
| New pairs without a usable reference, 400 (our generator) | 225 | 278 | 324 |
| Held-out family pairs, 300 | 249 | 283 | 282 |
| Unrelated questions, 300 | 261 | 251 | 255 |

Limit: the gain on our own generated pairs does **not** show on the real pairs, where this package is no better than the earlier one.
