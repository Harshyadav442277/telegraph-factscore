# Season II Part 2: seven evaluator adapters

Built 26 December 2026. Each adapter scores one answer against the question and a reference, so that a right answer ranks above a
plausible wrong one. It is a LoRA delta (rank 8, query and value) plus the two-class head on the network foundation
`ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726` (MiniCheck-DeBERTa-v3-Large), format `lora-v2`, 512 tokens.

No adapter here is active on the network at the time of writing. All results below are our own measurements.

## Results: pairs ordered correctly

| Intent | What it measures | Bare foundation | Adapter | Exact McNemar p |
|---|---|---:|---:|---:|
| [`FARE_RULE_VERIFY`](adapters/FARE_RULE_VERIFY.safetensors) | Baggage, change cost and refund under a fare | 240/300 | **269/300** | 2e-06 |
| [`WEATHER_FORECAST_VERIFY`](adapters/WEATHER_FORECAST_VERIFY.safetensors) | Whether a forecast verified against the station record | 231/300 | **266/300** | 2e-07 |
| [`CARRIER_SERVICEABILITY`](adapters/CARRIER_SERVICEABILITY.safetensors) | Whether a carrier takes a parcel, and the blocking reason | 224/300 | **250/300** | 0.0002 |
| [`ENTITY_EXTRACTION`](adapters/ENTITY_EXTRACTION.safetensors) | Missed, invented, mistyped or badly cut entities | 245/300 | **269/300** | 0.0005 |
| [`COMMERCE_PURCHASE_VERIFY`](adapters/COMMERCE_PURCHASE_VERIFY.safetensors) | Whether a claimed purchase matches the merchant record | 243/300 | **259/300** | 0.03 |
| [`SHIP_RATE_ETA`](adapters/SHIP_RATE_ETA.safetensors) | Rate, delivery date and choice of carrier | 163/300 | **203/300** | 0.0001 |
| [`RETURN_POLICY_VERIFY`](adapters/RETURN_POLICY_VERIFY.safetensors) | Whether an item is returnable and the refund due | 208/300 | **241/300** | 9e-06 |

The 300 test pairs per intent are in `heldout/`. They use a different source, or different policies, wording and answer layout, from
the training rows. On 120 unrelated TruthfulQA questions each adapter is level with the foundation or up to 3 pairs better.

Three intents also have a value-lookup test, the form their response schema scores (`verify/lookup_*.jsonl`, 150 pairs):
return policy 136 to 146, weather 128 to 148, ship rate 124 to 147.

The released validator engine loaded every package and gave the same order as our own scoring on 15 of 15 pairs each.

## Limits

- **Our gains may not carry over.** On 90 pairs of five other intents that the network sent our server in December, these adapters
  order 74 to 79 and the foundation 74, a difference too small to be significant.
- All seven share a core trained on 15 intents, and much of the gain comes from it.
- For the rule-computed intents, one author wrote both the training and the test builder.
- `COMMERCE_PURCHASE_VERIFY` is the weakest result (p = 0.03). `SHIP_RATE_ETA` is right on 68% of pairs. Derived arithmetic is weak.
- English only. Text beyond 512 tokens is cut, as on the node.

## Try one

1. Download a package and check its Keccak-256 against the table below.
2. Load it on the foundation with Telegraph's reference executor (`adapterexec`), or with `tools/score.py`.
3. Score rows of `heldout/<INTENT>.jsonl` as `### Task:\n{prompt}\n\n### Reference:\n{truth}\n\n### Answer:\n{answer}`, with the prompt cut to
   400 characters and the reference to 700. A pair is right when `chosen` scores above `rejected`.

| Intent | Keccak-256 |
|---|---|
| `FARE_RULE_VERIFY` | `0xf3c927f10289331cd334c246c6bcaa5980b8bf8c45b4eb46138f2e91c743b65c` |
| `WEATHER_FORECAST_VERIFY` | `0x099885de04076bed40a42da06ea7b75afb6df4b82680c4a969cc486ca577b2c8` |
| `CARRIER_SERVICEABILITY` | `0x8555e3d7eb63b5512135cf01d2d46b908d9b2d5611c36ef3d07c0fd4e232bc02` |
| `ENTITY_EXTRACTION` | `0xc85ed98339f1bbb3b532f4542274cf185d4d78d5ff5d22424b6348366a50f446` |
| `COMMERCE_PURCHASE_VERIFY` | `0x6709ccfd3ab8c38f8253641ac66f0608e3e4885ad5f57b90ca4b97b784ced70d` |
| `SHIP_RATE_ETA` | `0x56195c109d964cf6318ffbbc1e5756fa0f26c121ae169a7aa2539cf22a84a949` |
| `RETURN_POLICY_VERIFY` | `0xcbee5b143891f9ef10f8b98dd872ab9e1336a0e16cd7ec16aaaedc38d8b5b873` |

`build/` writes the pairs and `tools/` trains, exports and compares; `VERSIONS.md` pins every library and dataset. The shared core's
checkpoint and an integrity suite (manipulated answers) are not here; judges can have both privately.

## Sources and disclosure

- Entities: WNUT-17 (CC BY 4.0), tweets for training, Reddit and Stack Exchange for the test. Weather: NOAA daily records from
  vega-datasets, Seattle for training, New York for the test. The other five are computed from records our builders invent; the
  merchants, carriers and orders in them are not real.
- The same wallet runs the miner LiveCert. It does not serve these seven intents. No training row contains a miner's answer, name, wallet or
  field layout, and none comes from the evaluation pool.
