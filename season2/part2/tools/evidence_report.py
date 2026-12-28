"""Write EVIDENCE.md from the results of verify.py and the train/test overlap check.

    python evidence_report.py evidence.json leak.json EVIDENCE.md
"""
import json
import sys
from pathlib import Path

VARIANTS = ("test", "no_reference", "wrong_reference", "dressed_wrong", "echo", "other_answer")
PRIVATE = {"SEMANTIC_SIMILARITY"}  # test rows under a non-commercial licence

res, leak = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
cell = lambda r: f"{r['foundation']} → {r['adapter']}" + (" \\*" if r["p"] < .05 else "")


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows]


out = [f"# Evidence for the {len(res)} adapters", "",
       "Measured 28 December 2026 with `tools/verify.py` in 32-bit floats, the precision the node uses. The counts can differ by a few pairs from",
       "`README.md`, whose first tables were measured in bf16. Each cell is **bare foundation → adapter**, pairs ranked in the right order.",
       "`*` marks a difference with exact McNemar p < 0.05, in either direction.", "",
       "## Rerun it", "", "```", "pip install torch transformers safetensors tokenizers",
       "python tools/verify.py --foundation <dir> --check evidence.json", "```", "",
       "`<dir>` holds `model.safetensors`, `config.json` and `tokenizer.json` from the telegraph-foundation release named in `VERSIONS.md`.",
       "Our run loaded a converted copy of the same weights (same names and shapes; 15 sampled tensors byte for byte). `SEMANTIC_SIMILARITY`'s",
       "test rows are under a non-commercial licence and are not here, so the script skips it; judges can have them privately.", "",
       "## Results and stress tests", "",
       "- **test**: the held-out pairs as they are.",
       "- **no / wrong reference**: the reference removed, or swapped for another pair's. A fall is expected: the score should depend on evidence.",
       "- **dressed wrong**: only the worse answer is wrapped in tidy JSON with a confidence field.",
       "- **echo**: the worse answer is the question and the start of the reference. **other answer**: the right answer to another question.", ""]
out += table(["Intent", "pairs", "test", "no reference", "wrong reference", "dressed wrong", "echo", "other answer"],
             [[f"`{k}`", str(v["test"]["n"])] + [cell(v[n]) for n in VARIANTS] for k, v in sorted(res.items())])

out += ["", "## Where an adapter is worse than the foundation", ""]
worse = [[f"`{k}`", n.replace("_", " "), f"{v[n]['foundation']} → {v[n]['adapter']} of {v[n]['n']}"]
         for k, v in sorted(res.items()) for n in ("test", "dressed_wrong", "echo", "other_answer")
         if v[n]["adapter"] < v[n]["foundation"] and v[n]["p"] < .05]
out += table(["Intent", "Stress test", "foundation → adapter"], worse)
out += ["", "Do not rely on an adapter listed here against that kind of answer.", "",
        "## By case type (test pairs)", "", "Case type, then foundation → adapter of the pairs of that type.", ""]
out += table(["Intent", "Cases"],
             [[f"`{k}`", "; ".join(f"{n} {a}→{b}/{m}" for n, (a, b, m) in v["test"]["kinds"].items())] for k, v in sorted(res.items())])

out += ["", "## Training and test overlap", "",
        "Each test set against every row its adapter was trained on, the shared core's included. A near-duplicate is a training question sharing",
        "80% or more of its five-word sequences. A repeated question is one test question used with more than one pair of answers.", ""]
out += table(["Intent", "training rows", "same question", "same question and answer", "near-duplicate question", "duplicate test pairs", "repeated questions"],
             [[f"`{k}`"] + [str(v[n]) for n in ("train", "same_prompt", "same_prompt_and_answer", "near_prompt", "duplicate_test_pairs", "repeated_test_prompts")]
              for k, v in sorted(leak.items())])
out += ["", "## What this does not show", "",
        "- The test pairs are ours. On pairs the network sent our server for other intents, the gains over the foundation mostly did not appear.",
        "- For the rule-computed intents, one author wrote both the training and the test builder.",
        "- The adapters share one core.", "- The two booking adapters are each right on 11 of the first 15 test pairs, the public check's minimum.", ""]
Path(sys.argv[3]).write_text("\n".join(out), encoding="utf-8")
print(len(res), "intents,", len(worse), "weak spots")
