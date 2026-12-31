# SHIP_RATE_ETA, second try (31 December 2026)

LoRA rank 16 on all layers of `minicheck-deberta-v3-large`. It was taught published postal prices, then those prices inside full shipping records mixed
with general and earlier shipping rows. Three training stages, the last added after seeing the second stage's result. The package in `../adapters/` is
the earlier one and is unchanged.

The 15 public pairs the network had sent for this intent were **read before training**. No pair was copied or reworded. The record layout and the
constant values in `tariff2.py` (dataset title, update date, fetch date, two addresses) follow those pairs; the prices come only from the tables.

Price sources, read 31 December 2026:
- La Poste, "Tarifs postaux Entreprises et Collectivites 2026", data.laposte.fr, Licence Ouverte 2.0.
- Taiwan (Chunghwa Post) parcel and express rates, post.gov.tw; declared-value fees, data.gov.tw dataset 161463, Government Open Data License.

| Test | Bare foundation | Earlier package | This package |
|---|---|---|---|
| Real public pairs, 15, released engine | 9 | 8 | 14 |
| New price pairs from the same tables, 600 | 314 | 304 | 510 |
| Earlier held-out shipping pairs, 300 | 153 | 199 | 213 |
| Unrelated questions, 300 | 261 | 256 | 248 |

Limits: we had set 540 of 600 price pairs and 251 of 300 unrelated questions as the bar, and it misses both. The new price pairs ask the same table
cells the training did, in new records: this measures recall of those tables, not pricing in general. It judges unrelated questions worse than the
bare foundation. It covers only the tables named above.
