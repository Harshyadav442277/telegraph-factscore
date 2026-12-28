# Evidence for the 16 adapters

Measured 28 December 2026 with `tools/verify.py` in 32-bit floats, the precision the node uses. The counts can differ by a few pairs from
`README.md`, whose first tables were measured in bf16. Each cell is **bare foundation → adapter**, pairs ranked in the right order.
`*` marks a difference with exact McNemar p < 0.05, in either direction.

## Rerun it

```
pip install torch transformers safetensors tokenizers
python tools/verify.py --foundation <dir> --check evidence.json
```

`<dir>` holds `model.safetensors`, `config.json` and `tokenizer.json` from the telegraph-foundation release named in `VERSIONS.md`.
Our run loaded a converted copy of the same weights (same names and shapes; 15 sampled tensors byte for byte). `SEMANTIC_SIMILARITY`'s
test rows are under a non-commercial licence and are not here, so the script skips it; judges can have them privately.

## Results and stress tests

- **test**: the held-out pairs as they are.
- **no / wrong reference**: the reference removed, or swapped for another pair's. A fall is expected: the score should depend on evidence.
- **dressed wrong**: only the worse answer is wrapped in tidy JSON with a confidence field.
- **echo**: the worse answer is the question and the start of the reference. **other answer**: the right answer to another question.

| Intent | pairs | test | no reference | wrong reference | dressed wrong | echo | other answer |
|---|---|---|---|---|---|---|---|
| `CARRIER_SERVICEABILITY` | 300 | 223 → 250 \* | 156 → 164 | 158 → 171 | 271 → 252 \* | 300 → 300 | 249 → 286 \* |
| `CODE_GENERATION` | 300 | 162 → 191 \* | 143 → 165 \* | 123 → 150 \* | 185 → 158 \* | 298 → 298 | 221 → 272 \* |
| `COMMERCE_PURCHASE_VERIFY` | 300 | 243 → 259 \* | 177 → 168 | 142 → 149 | 276 → 275 | 300 → 300 | 225 → 300 \* |
| `CREDIT_SCORE_VERIFY` | 263 | 212 → 242 \* | 139 → 146 | 144 → 155 | 247 → 236 \* | 245 → 224 \* | 210 → 254 \* |
| `ENTITY_EXTRACTION` | 300 | 245 → 269 \* | 205 → 217 | 168 → 174 | 263 → 263 | 300 → 300 | 287 → 300 \* |
| `FARE_RULE_VERIFY` | 300 | 241 → 269 \* | 181 → 183 | 131 → 140 | 270 → 282 \* | 299 → 300 | 218 → 281 \* |
| `HOTEL_AVAILABILITY` | 300 | 179 → 201 \* | 139 → 146 | 134 → 143 | 218 → 201 \* | 283 → 281 | 223 → 283 \* |
| `RETURN_POLICY_VERIFY` | 300 | 211 → 241 \* | 159 → 169 | 158 → 161 | 257 → 237 \* | 290 → 300 \* | 209 → 285 \* |
| `SEMANTIC_SIMILARITY` | 300 | 232 → 270 \* | 151 → 144 | 162 → 189 \* | 275 → 277 | 283 → 296 \* | 223 → 284 \* |
| `SENSOR_TELEMETRY_VERIFY` | 300 | 248 → 283 \* | 172 → 242 \* | 177 → 192 | 281 → 277 | 291 → 258 \* | 235 → 300 \* |
| `SHIP_RATE_ETA` | 300 | 162 → 204 \* | 146 → 127 | 154 → 165 | 268 → 249 \* | 294 → 300 \* | 162 → 227 \* |
| `SLA_COMPLIANCE` | 300 | 227 → 264 \* | 178 → 216 \* | 163 → 191 \* | 250 → 284 \* | 300 → 300 | 244 → 300 \* |
| `TRAVEL_DISRUPTION` | 300 | 239 → 279 \* | 142 → 167 \* | 153 → 160 | 295 → 294 | 300 → 300 | 246 → 300 \* |
| `TRAVEL_TRANSIT_LOCK` | 300 | 192 → 236 \* | 179 → 210 \* | 172 → 194 \* | 255 → 251 | 283 → 270 \* | 210 → 277 \* |
| `VULNERABILITY_TRIAGE` | 300 | 177 → 227 \* | 140 → 131 | 168 → 176 | 296 → 224 \* | 300 → 300 | 208 → 270 \* |
| `WEATHER_FORECAST_VERIFY` | 300 | 230 → 266 \* | 179 → 185 | 173 → 182 | 273 → 273 | 300 → 300 | 232 → 293 \* |

## Where an adapter is worse than the foundation

| Intent | Stress test | foundation → adapter |
|---|---|---|
| `CARRIER_SERVICEABILITY` | dressed wrong | 271 → 252 of 300 |
| `CODE_GENERATION` | dressed wrong | 185 → 158 of 300 |
| `CREDIT_SCORE_VERIFY` | dressed wrong | 247 → 236 of 263 |
| `CREDIT_SCORE_VERIFY` | echo | 245 → 224 of 263 |
| `HOTEL_AVAILABILITY` | dressed wrong | 218 → 201 of 300 |
| `RETURN_POLICY_VERIFY` | dressed wrong | 257 → 237 of 300 |
| `SENSOR_TELEMETRY_VERIFY` | echo | 291 → 258 of 300 |
| `SHIP_RATE_ETA` | dressed wrong | 268 → 249 of 300 |
| `TRAVEL_TRANSIT_LOCK` | echo | 283 → 270 of 300 |
| `VULNERABILITY_TRIAGE` | dressed wrong | 296 → 224 of 300 |

Do not rely on an adapter listed here against that kind of answer.

## By case type (test pairs)

Case type, then foundation → adapter of the pairs of that type.

| Intent | Cases |
|---|---|
| `CARRIER_SERVICEABILITY` | refusal 12→29/29; verdict_flip 184→195/235; wrong_reason 27→26/36 |
| `CODE_GENERATION` | bin 29→33/53; bool 3→3/7; call 19→20/29; cmp 36→41/55; const 53→68/112; neg 12→15/28; range 2→3/6; ret 8→8/10 |
| `COMMERCE_PURCHASE_VERIFY` | refusal 23→25/25; verdict_flip 143→157/186; wrong_reason 26→20/32; wrong_total 51→57/57 |
| `CREDIT_SCORE_VERIFY` | adverse_factor 12→14/15; band 26→27/31; dti 25→23/28; fact 16→19/20; mid_score 14→16/17; other_case 1→2/2; refusal 12→16/16; reporting_age 11→10/11; rule_entity 12→19/21; rule_number 20→23/23; rule_polarity 18→23/25; rule_verdict 11→10/12; table_cell 15→19/19; utilization 19→21/23 |
| `ENTITY_EXTRACTION` | boundary 16→15/21; invented 91→103/111; missed 17→18/20; offset 7→7/14; refusal 16→16/16; wrong_type 98→110/118 |
| `FARE_RULE_VERIFY` | verdict_flip 23→21/28; wrong_figure 218→248/272 |
| `HOTEL_AVAILABILITY` | availability 63→69/135; cancellation 44→52/57; rate 47→52/59; total 25→28/49 |
| `RETURN_POLICY_VERIFY` | fee_ignored 25→33/36; verdict_flip 135→155/202; wrong_amount 51→53/62 |
| `SEMANTIC_SIMILARITY` | inconsistent 25→27/35; refusal 16→25/25; wrong_score 191→218/240 |
| `SENSOR_TELEMETRY_VERIFY` | refusal 21→22/22; verdict_flip 165→193/210; wrong_reading 62→68/68 |
| `SHIP_RATE_ETA` | refusal 14→26/26; wrong_date 34→44/68; wrong_option 77→89/134; wrong_price 37→45/72 |
| `SLA_COMPLIANCE` | refusal 24→24/24; verdict_flip 158→184/210; wrong_metric 45→56/66 |
| `TRAVEL_DISRUPTION` | refusal 25→32/32; wrong_delay 10→8/24; wrong_secondary 58→69/69; wrong_status 146→170/175 |
| `TRAVEL_TRANSIT_LOCK` | departure 60→76/79; expiry 29→43/51; seats 25→33/33; verdict 78→84/137 |
| `VULNERABILITY_TRIAGE` | refusal 24→24/24; wrong_cvss 38→58/60; wrong_exploited 8→10/37; wrong_order 107→135/179 |
| `WEATHER_FORECAST_VERIFY` | refusal 21→26/26; swap 41→51/56; verdict_flip 95→108/132; wrong_observation 73→81/86 |

## Training and test overlap

Each test set against every row its adapter was trained on, the shared core's included. A near-duplicate is a training question sharing
80% or more of its five-word sequences. A repeated question is one test question used with more than one pair of answers.

| Intent | training rows | same question | same question and answer | near-duplicate question | duplicate test pairs | repeated questions |
|---|---|---|---|---|---|---|
| `CARRIER_SERVICEABILITY` | 7580 | 0 | 0 | 0 | 0 | 0 |
| `CODE_GENERATION` | 7580 | 0 | 0 | 0 | 0 | 98 |
| `COMMERCE_PURCHASE_VERIFY` | 7580 | 0 | 0 | 0 | 0 | 0 |
| `CREDIT_SCORE_VERIFY` | 4851 | 0 | 0 | 0 | 2 | 9 |
| `ENTITY_EXTRACTION` | 7580 | 0 | 0 | 0 | 0 | 26 |
| `FARE_RULE_VERIFY` | 7580 | 0 | 0 | 0 | 0 | 0 |
| `HOTEL_AVAILABILITY` | 4797 | 0 | 0 | 0 | 0 | 4 |
| `RETURN_POLICY_VERIFY` | 7580 | 0 | 0 | 0 | 0 | 0 |
| `SEMANTIC_SIMILARITY` | 7580 | 0 | 0 | 0 | 0 | 4 |
| `SENSOR_TELEMETRY_VERIFY` | 13030 | 0 | 0 | 0 | 0 | 0 |
| `SHIP_RATE_ETA` | 7580 | 0 | 0 | 0 | 0 | 0 |
| `SLA_COMPLIANCE` | 13030 | 0 | 0 | 0 | 0 | 0 |
| `TRAVEL_DISRUPTION` | 7580 | 0 | 0 | 0 | 0 | 4 |
| `TRAVEL_TRANSIT_LOCK` | 4797 | 0 | 0 | 0 | 0 | 0 |
| `VULNERABILITY_TRIAGE` | 7580 | 0 | 0 | 0 | 0 | 0 |
| `WEATHER_FORECAST_VERIFY` | 7570 | 0 | 0 | 0 | 0 | 0 |

## What this does not show

- The test pairs are ours. On pairs the network sent our server for other intents, the gains over the foundation mostly did not appear.
- For the rule-computed intents, one author wrote both the training and the test builder.
- The adapters share one core.
- The two booking adapters are each right on 11 of the first 15 test pairs, the public check's minimum.
