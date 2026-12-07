# CHAT_COMPLETION c2 (first attempt, trained without the node's chat pairs)

LoRA-v2 delta on the network foundation `ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726`, max_tokens 511.

- keccak256 `0c26469f5e151b0b235c6d057a32ea394ff6b4471f5aa4b17a6730f137d19e82`
- sha256 `a21acae18e07caf5187f2487b5dcc850d34396f2b6e8c4f1878af187f1956cc4`

## Purpose and honesty

No chat adapter of ours has been registered before, so the node's chat pair format was unknown. This registration is the first of two: it is expected to be weak, and one of its purposes
is to receive the node's public 15-pair gate check so a second adapter can be trained on the real format. It is not claimed to be a champion candidate.

## Training and measurements (torch, reference template, 600 pairs each unless stated)

Trained on 6,008 pairs from NVIDIA HelpSteer2 (CC BY 4.0) and Anthropic HH-RLHF helpful-base (MIT), length-balanced, plain and JSON-wrapped answers, noisy Reference (40% "N/A", 30% an unrelated answer, 30% the chosen answer).
Evaluation only (never trained on): UltraFeedback test_prefs (MIT), HH-RLHF helpful-base test, HelpSteer2 validation (78 pairs).

| set (Reference "N/A") | foundation alone | this adapter |
|---|---|---|
| UltraFeedback test | 55.3% | 56.7% |
| HH-RLHF test | 51.8% | 56.0% |
| HelpSteer2 val (78) | 59.0% | 60.3% |
| UltraFeedback, JSON-wrapped answers | 51.8% | 52.2% |

With the chosen answer as the Reference it scores 98-100%: it largely learned to agree with the Reference. The author wallet also operates a Track 1 miner (LiveCert); no miner slug, wallet or field-name case is in the data.
