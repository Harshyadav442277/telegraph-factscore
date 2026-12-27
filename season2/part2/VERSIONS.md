# Exact versions used on 26 December 2026

Python 3.13.18
numpy                      2.5.3
onnxruntime                1.29.0
peft                       0.22.0
pycryptodome               4.8.0
safetensors                0.8.0
scipy                      1.18.1
tokenizers                 0.23.3
torch                      2.16.0
transformers               5.27.1
go version go1.27.5 linux/amd64

## Kit
https://github.com/telegraphprotocol/telegraph-wasm-baseline
702b82c89e62d7811e9764179a8ab7d2333a083a

## Local change to the kit (golang.org was unreachable, so its official GitHub mirrors were used)
diff --git a/go.mod b/go.mod
index 44899b1..ba7ee81 100644
--- a/go.mod
+++ b/go.mod
@@ -18,3 +18,7 @@ require (
 	golang.org/x/crypto v0.48.0 // indirect
 	golang.org/x/sys v0.44.0 // indirect
 )
+
+replace golang.org/x/crypto => github.com/golang/crypto v0.48.0
+
+replace golang.org/x/sys => github.com/golang/sys v0.44.0

## Datasets: repository and commit
https://github.com/hate-alert/HateXplain 01d742279dac941981f53806154481c0e15ee686
https://github.com/LIAAD/KeywordExtractor-Datasets 8cd1e18ab750143e2075457ef5e0481754e3e966
https://github.com/jkoppel/QuixBugs 4257f44b0ff1181dedaedee6a447e133219fcebf
https://github.com/sylinrl/TruthfulQA d71c110897f5d31c5d7f309e7bc316c152f6f031
https://github.com/tonmcg/US_County_Level_Election_Results_08-24 8cccc82f9235dced94a76d143c59a43f4a6bf979
https://github.com/firehol/blocklist-ipsets 7198c2c481f5759b76b9dd454796b95c5ab6c528
https://github.com/brmson/dataset-sts e1d3375f5b3bc24f21aa4e46f96eb379e9fc1081
https://github.com/leondz/emerging_entities_17 e52a2d2a71ac1a051ca2d532eef28653c5c02603
https://github.com/f1db/f1db 6a6eda17a50854734cf50ed35a71638a87be8ffd
https://github.com/openai/grade-school-math 3101c7d5072418e28b9008a6636bde82a006892c
https://github.com/openai/human-eval b9453e8f1865df0a0057a1383767caa400acfbcf
https://github.com/martj42/international_results ca84241bb3eed854a1956a2fab442fe4daad40dd
https://github.com/keisks/jfleg ee06ff806a208aba815ac45313f4e750a48330a5
https://github.com/cisagov/kev-data 2907ab2297f5f3350e92cc0e1359bcc703371a57
https://github.com/jpatokal/openflights 2e38b7b630b1ad1341e36357ede6eb8b8247d544
https://github.com/google-research-datasets/paws 02b29f3af1143620d1b7f352247e65c0bdd2ec18
https://github.com/datasets/s-and-p-500-companies-financials a2d8df2dceb53c7eb55ea9b046e0b080a3edcd8c
https://github.com/smartbugs/smartbugs-curated 230e649123477eff332742a59a1c7cc6dc286cab
https://github.com/PolyAI-LDN/task-specific-datasets 57ec275d8078af65b7731c2a98be812d844a6d6b
https://github.com/vega/vega-datasets 26a83be04c055de257b9807d189a8ee409a14935
mbpp.jsonl sha256 ccf64ceae9c5403bf50a044cb6d505bfd2a2963ee58338ba268fd65beab92a9f (google-research/google-research, mbpp/)

## Foundation files (telegraphprotocol/telegraph-foundation, release minicheck-deberta-v3-large-512-with-ref-v1-with-training-base)
49bca68b9a2988f5ded2fe43407460d1c0e97b42b902ead7d2b699841b84b891  model.safetensors
ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726  foundation.json
8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4  tokenizer.json
5116f3a0490b00a695ef87f14eb7c33a38ae8970115e5fcdab226c29ebf0512d  config.json
7927d9c857e575ac21b3f2a7b6d5b2fa0d1af8f2c8dd68ef75078ff56ef9a5e8  foundation_engine.wasm
