# Telegraph evaluators (Season II)

Evaluator adapters for the Telegraph protocol, built by the owner of wallet
`0xdAd201ef02f5C1FBB8f9e931AE9B7c1bF493A39e`. An adapter is a LoRA delta on the network's
MiniCheck-DeBERTa-v3-Large foundation (512 tokens). It scores a (question, answer) pair, so the
network can rank a correct answer above a faulty one.

## The two submitted evaluators

Node status read from `GET https://devnode.telegraphprotocol.com/api/wasm` on 2026-12-04 22:52 UTC. Both adapters were the
canonical champion for their intent until 2026-12-04 20:17 UTC, when the node changed its foundation model and superseded every
adapter built on the old one (96 registrations, 68 families, ours included). Neither has been re-evaluated on the new foundation.

| Registration | Intent | Node status | Node eval score | File |
|---|---|---|---:|---|
| **315** | `TEXT_SUMMARIZATION` | was canonical champion until 2026-12-04 20:17 UTC; now superseded (`foundation_updated`) | 0.9565 (23 hidden pairs) | [`season2/minicheck/TEXT_SUMMARIZATION/v1/`](season2/minicheck/TEXT_SUMMARIZATION/v1/TEXT_SUMMARIZATION.safetensors) |
| **348** | `FACT_CHECK` | was canonical champion until 2026-12-04 20:17 UTC; now superseded (`foundation_updated`) | 0.7667 (30 hidden pairs) | [`season2/minicheck/FACT_CHECK/v2b/`](season2/minicheck/FACT_CHECK/v2b/FACT_CHECK.safetensors) |

Held-out results on pairs never used in training (a win means the correct answer scores above a
faulty one; the same pairs for every judge):

| Intent | This adapter | Generic network adapter | Bare foundation |
|---|---:|---:|---:|
| `TEXT_SUMMARIZATION` (400 pairs) | **96.0%** | 82.5% | 81.25% |
| `FACT_CHECK` (800 pairs) | **89.5%** (716/800) | 57.0% | 54.5% |

The `TEXT_SUMMARIZATION` adapter catches summaries that miss the main point 52/52 times against
12/52 for the generic adapter. The `FACT_CHECK` v2b file is the v2 weights repackaged with
`max_tokens` 511 and was not re-measured separately.

### Known limits

- Inputs over 512 tokens are cut, so a fault late in a long input can be missed.
- `FACT_CHECK` gets some bare verdicts wrong: for "The capital of Nigeria is Lagos" it scored
  `{"verdict": "True"}` (-2.88) above `{"verdict": "False"}` (-4.07). The generic adapter got that pair right.
- The runnable URLs in both registrations were temporary Cloudflare tunnels and no longer answer.
  The node had already evaluated and activated both adapters.
- The held-out pairs are not public.

### Disclosure

The same wallet runs the Track 1 miner LiveCert (registration 6126), which the `FACT_CHECK` adapter
scores. The adapters contain no miner slug, wallet or field-name special case. On 2026-12-01 the
miner's default fact-check reply was changed after running this adapter locally; the miner
submission discloses it.

## Layout

```text
season2/minicheck/<INTENT>/<version>/<INTENT>.safetensors   adapter files, one per intent and version
season2/minicheck/README.md                                  how the files are named and registered
season2/comparator/                                          exact comparator for 31 deterministic intents
season2/adapter/                                             training recipes and verification scripts
SEASON1.md                                                   Season I WASM evaluator (registration 1725, rejected)
```

Adapter files are immutable: register the Keccak-256 of the exact bytes. The files in
`season2/minicheck/` stay at the commits the submission links pin
(`605332925335259ff22d4f5bf41c4e2456af6162` for 315, `d57e9189721a6e09e2b68a4d88a1b3a83aba11dc` for 348).

## More

The submission text, the measurements and the full registration table (40 registrations; 315 and 348 were the
only ones active, until the 2026-12-04 foundation update) are in the miner repository:
[`track2/SUBMISSION_PACK.md`](https://github.com/Harshyadav442277/miner/blob/main/track2/SUBMISSION_PACK.md).

License: [MIT](LICENSE).
