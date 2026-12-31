# CODE_GENERATION, mutation round (1 January 2027)

LoRA on all layers of `minicheck-deberta-v3-large`, one run continued from the package in `../adapters-r3/`, with 14,000 pairs of documented
functions from the Python standard library and installed packages, each against one single-edit mutant of itself (`code2.py`). Labels come from the
edit, not from running the code, so a few mutants may be equivalent to the original.

The 30 public pairs the network had sent for this intent were **read** before this run. No pair was copied or reworded.

| Test | Bare foundation | Earlier package | This package |
|---|---|---|---|
| Real public pairs, two batches of 15, 32-bit floats | 9, 7 | 11, 10 | 13, 12 |
| Mutant pairs from packages not used in training, 400 | 253 | 256 | 318 |
| HumanEval pairs, mutants checked by running them, 300 | 158 | 233 | 247 |
| Unrelated questions, 300 | 261 | 246 | 249 |

This package in the released engine: 13 of 15 and 12 of 15.

Limits: it orders fewer unrelated questions than the bare foundation. Some real pairs are decided by a very small margin.
