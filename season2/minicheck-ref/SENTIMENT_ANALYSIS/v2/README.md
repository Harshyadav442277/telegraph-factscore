# SENTIMENT_ANALYSIS adapter v2 (2026-12-08)

LoRA delta (rank 8) on the MiniCheck-DeBERTa-v3-Large foundation `ec915083...`, max_tokens 511.
Keccak-256 `0x1304c0adb5a4f445ca1fd99991f70df1e69657f731ea625579c663e9a423f07a`.

Pairs ordered correctly (torch, 2026-12-08), against the same foundation with no adapter:

| Set | Foundation | v1 | v2 |
|---|---|---|---|
| Node's saved public pairs | 38/45 | 40/45 | 42/45 |
| Movie-critic lines, held out | 231/300 | 265/300 | 285/300 |
| Tweets, held out | 207/300 | 220/300 | 248/300 |
| Product reviews, held out | 388/400 | 390/400 | 391/400 |
| Product reviews, other reference wording | 193/200 | 197/200 | 194/200 |

Limits: the held-out rows use the same answer wording as training. The saved pairs were never trained on, but they
guided which domains were added, so 42/45 is optimistic. v1 scored 25 of 30 on the node, equal to the foundation.

Training data: `stanfordnlp/sst2` train (licence listed as unknown), `cardiffnlp/tweet_eval` sentiment train
(CC BY 3.0, under Twitter's terms) and our own Amazon-review pairs. No dataset text is included here.
