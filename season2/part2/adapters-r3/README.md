# Third round, 30 December 2026

Family versions of a general starting adapter: LoRA rank 8 on all 24 layers of `minicheck-deberta-v3-large`, one run per family. The packages in
`../adapters/` are the earlier round and are unchanged. Training rows are invented or from public datasets; no pair the network sent us was trained on.

Right of 15 public pairs, scored by the released engine (the same pairs chose which families to publish, so this is a check, not an unseen test).
Right of 300 held-out family pairs and 300 unrelated questions, scored on a GPU; "base" is the bare foundation.

| Intent | Public 15 | Family 300 (base) | Unrelated 300 (base 261) |
|---|---|---|---|
| VULNERABILITY_TRIAGE | 12 | 276 (170) | 250 |
| CODE_GENERATION | 11 | 234 (155) | 246 |
| SENSOR_TELEMETRY_VERIFY | 13 | 283 (249) | 251 |
| SLA_COMPLIANCE | 14 | 287 (221) | 243 |
| CARRIER_SERVICEABILITY | 12 | 253 (228) | 247 |

Limit: all five judge unrelated free-form questions worse than the bare foundation (11 to 18 fewer of 300).
