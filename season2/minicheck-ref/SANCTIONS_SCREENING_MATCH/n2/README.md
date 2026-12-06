# SANCTIONS_SCREENING_MATCH n2

LoRA-v2 delta on the network foundation `ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726`, max_tokens 511.

- keccak256 `0x76e5cc301f85f35af38d45bd7596fd29a1fc86b6b3e7e2362e759a9d762b8e7e`
- sha256 `db86c97cbce129a8f0fbf4a27e8900660ba5b8d933466757c322207c43670efc`, 3,162,936 bytes

## Training

9,000 pairs in the node's Task / Reference / Answer shape: 7,000 built from the public OFAC SDN, OFAC non-SDN, UN, UK and EU lists (listed and unlisted names, 50/50; wrong rejected answers
are a flipped verdict, an answer that cites a different entity, a fabricated hit, a wrong entry id, or a refusal/junk answer; the Reference is deliberately noisy) plus 2,000 field-level pairs
(birth date, country, program, entry id) from a second builder over the same lists. Entities named in the 15 public gate pairs were excluded.

## What it measured (torch, reference template; torch matched the engine on every pair checked for an earlier adapter)

| set | pairs | foundation alone | n2 |
|---|---|---|---|
| node public gate pairs (evaluation only, never trained on) | 15 | 11 | **13** |
| held-out entities, same builder | 600 | 63.3% (n1 run) | 92.2% |
| same builder, unseen answer styles | 600 | 62.0% (n1 run) | 94.0% |
| field-level pairs, independent builder (in the training mix, so not independent) | 600 / 400 | 86.0% / 80.5% | 99.8% / 97.5% |
| **pure listed-or-not, independent builder** | 600 / 400 | 50.5% / 60.3% | **50.8% / 47.0%** |

## Limits (read these)

- It does **not** know the sanctions lists. On pure listed-or-not pairs it is at chance and prefers the "listed" answer (194 of 214 listed-correct, 37 of 214 unlisted-correct); the foundation has the opposite lean.
  Its edge is on structure: an answer citing the wrong entity, a refusal, a wrong entry id, a flipped verdict over the same entity, birth-date contradictions.
- Trained entities score about the same as held-out ones, so it did not memorise the lists.
- The 15-pair gate result is a noisy signal (13 vs 11).
- The author wallet also operates a Track 1 miner (LiveCert); no miner slug, wallet or field-name case is in the data.
