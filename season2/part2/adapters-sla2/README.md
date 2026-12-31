# SLA_COMPLIANCE, status-page round (1 January 2027)

LoRA on all layers of `minicheck-deberta-v3-large`, one run continued from the package in `../adapters-r3/`, with new rows that work uptime or
resolution time out from listed status-page incidents (`sla2.py`; every service, incident and number invented). The earlier package is unchanged.

The 15 public pairs the network sent on 30 December were **read before training**. No pair was copied or reworded, but the kinds of row and some
answer field names (`uptime_pct`, `sla_target_pct`, `incidents_excluded` and others) follow them.

| Test | Bare foundation | Earlier package | This package |
|---|---|---|---|
| New status-page pairs, 400 (our generator, other wordings and names) | 300 | 356 | 376 |
| Earlier held-out family pairs, 300 | 221 | 287 | 283 |
| Unrelated questions, 300 | 261 | 243 | 244 |
| Real public pairs, batches of 28, 29 and 30 December, 32-bit floats | 13, 13, 15 | 14, 14, 14 | 14, 14, 15 |

This package in the released engine: 14 of 15 (29 December) and 15 of 15 (30 December).

Limits: the large gain is on our own generator's pairs. On the real pairs it is one or two questions in 45 over the earlier package and over the bare
foundation. It orders fewer unrelated questions than the bare foundation.
