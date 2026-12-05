# FACT_CHECK v3s25

LoRA-v2 delta on the network foundation `ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726` (MiniCheck-DeBERTa-v3-Large), max_tokens 511.

- keccak256 `0xd3f5c22a105aa00cfd9e728e82a91fa3817c2e4a2ed6501f8df76636ba88e5cc`
- sha256 `895a31797ffc718b4e1340bc90adbf56348aba38dca3ef25867157b87c788db1`, 3,162,920 bytes
- `adapterbuild lora --score` with the released engine: loaded, scored twice with identical bits (`0xbfc987d0`).

## What it is

Trained on FEVER pairs rendered as Task / Reference / Answer (the shape the node scores), 4,800 pairs, step 600. The package is then scaled toward the foundation:
LoRA B x 0.25, classifier head interpolated 25% toward the foundation's head. Scaling was chosen on dev sets because the unscaled model lost to the bare foundation on independent data.

## What it measured (torch, reference template; the engine matched torch on all 150 pairs compared for an earlier adapter)

| set | pairs | foundation alone | this package | fixed / broke |
|---|---|---|---|---|
| TruthfulQA, dev | 400 | 86.8% | 88.3% | 8 / 2 |
| Climate-FEVER, dev | 400 | 97.0% | 98.3% | 6 / 1 |
| TruthfulQA, fresh (scored once) | 347 | 85.6% | 87.0% | 6 / 1 |
| Climate-FEVER, fresh | 100 | 100% | 100% | 0 / 0 |

About +1.3 points over the foundation on independent data. The node's rule needs a candidate to beat the foundation by 2 pairs on 30, so this is a small edge, not a likely champion.

## Disclosure

The author wallet also operates a Track 1 miner (LiveCert). No miner slug, wallet or field-name special case is in this adapter. TruthfulQA (Apache-2.0) and Climate-FEVER were used for evaluation only, never training.
No row of the node's evaluation pool is in the training data; the answer shapes were chosen after decoding the node's public 15-pair gate once, for format only.
