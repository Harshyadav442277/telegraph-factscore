# MiniCheck-with-reference adapters (foundation `ec915083…`)

Two lora-v2 adapters rebuilt on the organisers' fine-tuned foundation, `minicheck-deberta-v3-large-512-with-ref-v1`
(released 2026-12-04 19:52 UTC; manifest SHA-256 `ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726`).
The earlier adapters in `../minicheck/` were built for `675c4647…` and were superseded by the node on 2026-12-04 20:17 UTC.
They do not fit this foundation.

| Intent family | File | Keccak-256 (registered hash) | SHA-256 | max_tokens |
|---|---|---|---|---|
| `TEXT_SUMMARIZATION` | `TEXT_SUMMARIZATION/v1/TEXT_SUMMARIZATION.safetensors` | `0x09af5fb0e388d4687476bbbfd39756e7d96b31bb60e81bc0e42d58e5f636256e` | `a2c9e0bb…ecdc1dbf` | 512 |
| `SANCTIONS_SCREENING_MATCH` | `SANCTIONS_SCREENING_MATCH/v1/SANCTIONS_SCREENING_MATCH.safetensors` | `0x841deaf25245dd624e8e1c18d27c231aac79308c7735837e5c0f847d2e3def5c` | `eed079cf…d5164c1f` | 512 |
| `FACT_CHECK` | `FACT_CHECK/v1/FACT_CHECK.safetensors` | `0x72531318bf986d365db00a9501f29dbeb51473ad5637d6c84abb72d5b486ea43` | `b6b39f76…554cd940` | 511 |

Both: rank 8, alpha 16, LoRA on the query and value projections of all 24 layers plus a trained two-class head, class `judgment`.

## Results: local, not yet seen by the node

Pairs held out from training (a win is the better answer scoring strictly above the worse). "Foundation alone" is the
released foundation with its own `head.safetensors`, no adapter. Torch bf16 unless stated.

Template A, `### Task / ### Answer` (what the kit's `render` produces and what our earlier adapters were scored in):

| Held-out set | Foundation alone | This adapter |
|---|---|---|
| TEXT_SUMMARIZATION, 400 pairs | 84.75% | **97.75%** |
| TEXT_SUMMARIZATION bills, 400 pairs | 86.00% | **96.00%** |
| TEXT_SUMMARIZATION probe, 200 pairs | 85.50% | **100%** |
| FACT_CHECK, 800 pairs | 78.63% | **89.62%** |

Template B, `### Task / ### Reference / ### Answer` (the foundation's training template, task cut to 400 characters, reference to
700). Our pairs have no reference field, so the **chosen answer** stands in as the reference; this measures template
robustness only and was never used in training:

| Held-out set | Foundation alone | This adapter |
|---|---|---|
| TEXT_SUMMARIZATION, 400 pairs | 86.00% | **97.50%** |
| TEXT_SUMMARIZATION bills, 400 pairs | 83.25% | **96.00%** |
| TEXT_SUMMARIZATION probe, 200 pairs | 87.50% | **99.50%** |
| FACT_CHECK, 800 pairs | 96.50% | **99.38%** |

Through the released engine (`adapterexec` on `ec915083…`, template A, f32 score bits from the executor's reply): TEXT_SUMMARIZATION
100/100 probe, 119/120 test, 115/120 bills; FACT_CHECK 133/150 (88.7%). These agree with the torch numbers within sampling.

What is **not** known: which template the node uses when it ranks adapters, and the node's own win rate. The node's hidden
sample is about 30 pairs, so a local edge of a few points says little about one round.

## Training

Pairs: `TEXT_SUMMARIZATION` 2,000 of the 3,972 in `data/TEXT_SUMMARIZATION/train.jsonl`, 250 optimiser steps, checkpoint of step 200
(lowest validation loss). `FACT_CHECK` 4,000 of 6,000, 500 steps, step 500. Both from a fresh LoRA, batch 8 x 8 steps, lr 1e-4, on a
4 GB laptop GPU (15 and 32 minutes). Validation picks the checkpoint; the held-out sets above were not used for selection.
No evaluation-pool row is in any training file: the wallet `0xdAd2…a39e` has uploaded none (`GET /api/evalpool/submissions/mine`,
2026-12-05 06:10 IST, 0 rows for both `_GENERAL` intents).

## Rebuild

1. Download the foundation release, check `SHA256SUMS`.
2. `tools/extract_ft.py` rebuilds PyTorch weights from the ONNX graph (the release ships no PyTorch checkpoint) and checks them
   against the graph's own score on three inputs; the worst difference was 7.4e-6.
3. Train and export with the kit's `float_runtime` / `export_adapter.py`, loading the rebuilt weights instead of the pinned base
   (`tools/common.py` shows the change; `engine_eval.py` needs its two helpers and `MINICHECK_SNAPSHOT` set). The exporter reads the new manifest unchanged.
4. `adapterbuild` and `adapterexec` of the kit at `a2f02cd5` refuse the new manifest (`head` key) and do not know our two intents.
   `tools/kit-ref-foundation.patch` adds the two manifest fields and lists the intents in the compiled class table; both are
   judgment per `GET /engine/v1/intents/<id>`. It changes nothing else.
5. `tools/engine_eval.py` scores pairs through a running `adapterexec`.

## Limits

- 512 tokens; longer inputs are cut. The reference template cuts the task to 400 characters, which removes most of a long source.
- FACT_CHECK and TEXT_SUMMARIZATION data are ours; the node's hidden pairs come from other contributors.
- `FACT_CHECK` uses max_tokens 511 as the earlier registered package did. The reason for 511 is not recorded.

## SANCTIONS_SCREENING_MATCH (added 2026-12-05)

Trained on pairs built by `tools/build_sanctions_fields.py` from the public lists (OFAC SDN, OFAC non-SDN, UN, UK, EU; 33,902 parties). Pair types follow the failure modes contributors
report for this intent in telegraphprotocol/bounties#78: one field of the answer (program set, canonical name, entry id, birth year, country) replaced by another real entity's value; a birth-year and country check against details in the question; the right entry credited to the wrong list; a hit claimed for an unlisted name. Seven answer styles, two of them held out of training; entities disjoint across splits; answer lengths equalised.

Local held-out, foundation alone vs this adapter (torch bf16): 600 pairs 58.0% vs **78.8%**; 400 pairs in two unseen styles 57.5% vs **74.3%**. By type (600-pair set): birth-year/country checks 113/116, name swap 63/65, wrong list 37/37, unlisted false hit 82/82, program swap 111/191 (58%), entry-id swap 49/81 (60%), year swap 13/20, country swap 5/8. A first attempt on pairs whose only signal was the name stayed at chance for 500 steps (49.7-52.7% validation); the foundation cannot tell a listed name from an unlisted one without the list. The node's result is not known.
