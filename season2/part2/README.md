# Season II Part 2: seventeen evaluator adapters

Built 26 to 28 December 2026. Each adapter scores one answer against the question and a reference, so that a right answer ranks above a
plausible wrong one. It is a LoRA delta (rank 8, query and value) plus the two-class head on the network foundation
`ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726` (MiniCheck-DeBERTa-v3-Large), format `lora-v2`, 512 tokens.

No adapter here is active on the network at the time of writing. All results below are our own measurements.

**For reviewers:** [EVIDENCE.md](EVIDENCE.md) has the stress tests, results by case type, the overlap check and the command that reruns them.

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
| [`SENSOR_TELEMETRY_VERIFY`](adapters/SENSOR_TELEMETRY_VERIFY.safetensors) | Whether a reading is right and inside its allowed band | 249/300 | **283/300** | 2e-08 |
| [`CREDIT_SCORE_VERIFY`](adapters/CREDIT_SCORE_VERIFY.safetensors) | Score ranges, adverse factors, debt-to-income and the federal credit rules | 210/263 | **240/263** | 4e-05 |

The test pairs per intent (300, or 263 for credit scores) are in `heldout/`. They use a different source, or different policies, wording and answer layout, from
the training rows. On 120 unrelated TruthfulQA questions each of the first seven is level with the foundation or up to 3 pairs better. On
300 others, the sensor adapter gets 255, the credit adapter 258 and the foundation 261.

### Judging when the reference is poor

References on the network are written by a model, and some refuse, give advice, or are wrong. `SENSOR_TELEMETRY_VERIFY` was trained for that
(`build/evidence.py`): when the reference does not help, the answer's own figures and limits must support its verdict. On 250 such cases with
other devices, wording and layouts (`verify/evidence_SENSOR_TELEMETRY_VERIFY.jsonl`) it orders 210, the foundation 176 (p = 2e-05). It is still weak where a
verdict contradicts the answer's own figures: 57 of 91, the same as the foundation.

`CREDIT_SCORE_VERIFY` has 60 hand-written pairs, many with a useless or wrong reference (`verify/messy_CREDIT_SCORE_VERIFY.jsonl`): 49 against the
foundation's 46, not a significant gain.

Four intents also have a value-lookup test, the form their response schema scores (`verify/lookup_*.jsonl`, 150 pairs):
return policy 136 to 146, weather 128 to 148, ship rate 124 to 147, sensors 129 to 150.

The released validator engine loaded every package and gave the same order as our own scoring on 15 of 15 pairs each.

## Limits

- **Our gains may not carry over.** On 90 pairs of five other intents that the network sent our server in December, the first
  seven order 74 to 79, the sensor adapter 79, the credit adapter 75 and the foundation 74. None of these differences is significant. The sensor adapter's design was
  informed by the kinds of reference seen in those pairs, so they are not an independent test of it.
- All nine share a core trained on 15 intents, and much of the gain comes from it.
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
| `SENSOR_TELEMETRY_VERIFY` | `0x08f148d698ae12cb4beb92623bcf3a65eaac18ee4a35e0fda168defda93d564a` |
| `CREDIT_SCORE_VERIFY` | `0x16a69e28a64c259ff175c53d09479ea6ddc05983b76fbe27d6e79d8a083d8417` |

`build/` writes the pairs and `tools/` trains, exports and compares; `VERSIONS.md` pins every library and dataset. The shared core's
checkpoint and an integrity suite (manipulated answers) are not here; judges can have both privately.

## Five more adapters (added 28 December)

Built 26 December in the same way. Their test rows are in `heldout/`, except SEMANTIC_SIMILARITY's: they come from SICK 2014, whose licence is
non-commercial, and can be shown to judges privately.

| Intent | What it measures | Bare foundation | Adapter | Exact McNemar p | Keccak-256 |
|---|---|---:|---:|---:|---|
| `TRAVEL_DISRUPTION` | Flight status, delay, ground stop and gate against the operations feed | 239/300 | **279/300** | 1e-08 | `0xd246f4a48a1451a8106e541cae7dd4b4725858b4112d8c61ba69226cba7f033e` |
| `SLA_COMPLIANCE` | Whether measured service met the contract, and the credit due | 228/300 | **264/300** | 4e-08 | `0x5125f7b783f71816ae4387a13a395ed970d888d7cd7ce5ee1e244f06b5c05702` |
| `VULNERABILITY_TRIAGE` | Patch order from known exploitation, CVSS and exposure | 178/300 | **227/300** | 2e-06 | `0x426ff3610aec1f6cac15ccf3d88be1f2556d979a6198b3c688c3759218e0f262` |
| `CODE_GENERATION` | Code that runs correctly against near-identical code that fails its tests | 166/300 | **193/300** | 0.002 | `0x76a5b693214399fb2fb12f84a80b4eeabf382abb78eba711624c18be7ef22524` |
| `SEMANTIC_SIMILARITY` | Similarity scores that match human ratings | 231/300 | **270/300** | 2e-07 | `0xa3ea59d377517752257d6696374d76138c96929ea1483db9bc54d71bc178de13` |

Limits of these five: `CODE_GENERATION` is near chance on real bugs (QuixBugs 31/56, foundation 29/56), so its gain is on machine-made bugs.
`VULNERABILITY_TRIAGE` shares 3 of 335 CVEs between training and test (10 of 300 rows; without them 170 to 216 of 290). `SEMANTIC_SIMILARITY` was
trained on SemEval STS 2012-2016. Code training rows come from MBPP (CC BY 4.0), tests from HumanEval and QuixBugs (MIT); CVE rows come from the
CVE List V5 and CISA KEV.

## Network-style adapters (29 December)

The network's first public checks showed the shared core above doing harm: on six families the bare foundation ranked the public pairs as well as
or better than our adapters. These three start from the bare foundation instead. `build/netstyle.py` invents training rows in the styles the
network uses (a terse reference, one wrong field in a structured answer, Chinese and French). It was written after reading the public pairs the
node sent us, and no network pair was trained on, so those pairs are not an independent test of it.

Rule, written before training: at least 3 more of the 180 public pairs right than the foundation, and significantly more of the family's own test.

| Intent | Own test (of 300): foundation → adapter | p | 180 network pairs | 300 unrelated | Keccak-256 |
|---|---:|---:|---:|---:|---|
| `EVENT_OUTCOME_RESOLUTION` | 251 → **271** | 2e-04 | 142 → 148 | 261 → 271 | `0xa2b64582281f4f49b751bfcb1c3bbe28c674ca4bf16c3add1ad41fa3f1c592bd` |
| `TRAVEL_TRANSIT_LOCK` | 193 → **230** | 7e-04 | 142 → 149 | 261 → 269 | `0x6d2ff164e8253f452aa42a54abe9bb042bb781c551a3d1c0cffec1176551a418` |
| `HOTEL_AVAILABILITY` | 180 → **200** | 0.03 | 142 → 150 | 261 → 270 | `0x9f16af7b15147f4a0b4d669ca2132d437a5e09aff826d254feca45b38cf40477` |

The hotel and transit-lock packages replace the 28 December ones of the same names. Network pairs are pairs the node sent our server for other
intents; differences this small are not conclusive. The hotels, bookings, results and records in the training rows are invented or come from
`build/event.py` and `build/booking.py`; unrelated rows are from VitaminC (CC BY-SA 3.0), HaluEval (Apache-2.0) and the core's rows. The event test
rows are US county presidential results (tonmcg, MIT).

## Sources and disclosure

- Entities: WNUT-17 (CC BY 4.0), tweets for training, Reddit and Stack Exchange for the test. Weather: NOAA daily records from
  vega-datasets, Seattle for training, New York for the test. Credit scores: US federal regulations (public domain), hand-written
  facts and computed cases, plus unrelated rows from VitaminC (CC BY-SA 3.0) and HaluEval (Apache-2.0). The other six are computed from records our builders invent; the
  merchants, carriers, orders and devices in them are not real. The sensor adapter also saw 300 SQuAD 2.0 questions (CC BY-SA 4.0).
- The same wallet runs the miner LiveCert. Of the seventeen intents here it serves two, VULNERABILITY_TRIAGE and EVENT_OUTCOME_RESOLUTION, so those adapters would judge our own miner. No training row contains a miner's answer, name, wallet or
  field layout, and none comes from the evaluation pool.
