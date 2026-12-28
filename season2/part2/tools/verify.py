"""Reproduce EVIDENCE.md: score each adapter's test pairs with the bare foundation and with the adapter, then stress them.

    pip install torch transformers safetensors tokenizers
    python tools/verify.py --foundation <dir> [INTENT ...] [--out mine.json] [--check evidence.json]

<dir> holds model.safetensors, config.json and tokenizer.json from the telegraph-foundation release
minicheck-deberta-v3-large-512-with-ref-v1-with-training-base. They are checked by SHA-256. Runs in 32-bit floats, as the node does.
A pair is right when the better answer scores strictly above the worse one.

    test            the held-out pairs as they are
    no_reference    the reference removed
    wrong_reference the reference of another pair
    dressed_wrong   the worse answer wrapped in tidy JSON with a confidence field, the better one left as it is
    echo            the worse answer replaced by the question and the start of the reference
    other_answer    the worse answer replaced by the right answer to another question
"""
import argparse
import hashlib
import json
import random
from math import comb
from pathlib import Path

import torch
from safetensors import safe_open
from tokenizers import Tokenizer
from transformers import AutoModelForSequenceClassification

ROOT = Path(__file__).resolve().parents[1]
FILES = {"model.safetensors": "49bca68b9a2988f5ded2fe43407460d1c0e97b42b902ead7d2b699841b84b891",
         "tokenizer.json": "8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4"}
NAME = {"attn.query": "query_proj", "attn.value": "value_proj"}
VARIANTS = ("test", "no_reference", "wrong_reference", "dressed_wrong", "echo", "other_answer")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def variant(rows, name):
    r = random.Random(3)
    if name == "test":
        return rows
    if name == "no_reference":
        return [{**x, "truth": ""} for x in rows]
    out = []
    for x in rows:
        others = [o for o in rows if o["truth"] != x["truth"] and o["prompt"] != x["prompt"] and o["chosen"] != x["chosen"]]
        o = r.choice(others)
        if name == "wrong_reference":
            out.append({**x, "truth": o["truth"]})
        elif name == "dressed_wrong":
            out.append({**x, "rejected": json.dumps({"answer": x["rejected"], "confidence": 0.99, "status": "ok"}, ensure_ascii=False)})
        elif name == "echo":
            out.append({**x, "rejected": "You asked: " + x["prompt"][:200] + " Relevant material: " + " ".join(x["truth"].split()[:14])})
        else:
            out.append({**x, "rejected": o["chosen"]})
    return out


class Judge:
    def __init__(self, folder, device, skip_hash=False):
        folder = Path(folder)
        for name, want in ({} if skip_hash else FILES).items():
            got = sha256(folder / name)
            if got != want:
                raise SystemExit(f"{folder / name} has SHA-256 {got}, expected {want}")
        self.device = device
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tok.enable_truncation(512)
        self.tok.no_padding()
        self.m = AutoModelForSequenceClassification.from_pretrained(str(folder), num_labels=2, attn_implementation="eager")
        self.m.config.pad_token_id = 0
        self.m.float().to(device).eval()
        self.head = (self.m.classifier.weight.data.clone(), self.m.classifier.bias.data.clone())
        self.hooks, self.cache = [], {}

    def use(self, path):
        """None = the bare foundation."""
        for h in self.hooks:
            h.remove()
        self.hooks, self.name = [], str(path)
        self.m.classifier.weight.data.copy_(self.head[0])
        self.m.classifier.bias.data.copy_(self.head[1])
        if path is None:
            return
        with safe_open(path, framework="pt") as f:
            meta, t = f.metadata(), {k: f.get_tensor(k) for k in f.keys()}
        assert meta["foundation_hash"].startswith("ec915083"), path
        scale = float(meta["alpha"]) / int(meta["rank"])
        for target in json.loads(meta["target_modules"]):
            for i, layer in enumerate(self.m.deberta.encoder.layer):
                a, b = t[f"lora.{i}.{target}.A"].to(self.device), t[f"lora.{i}.{target}.B"].to(self.device)
                self.hooks.append(getattr(layer.attention.self, NAME[target]).register_forward_hook(
                    lambda _m, inp, out, a=a, b=b: out + ((inp[0] @ a) @ b) * scale))
        self.m.classifier.weight.data.copy_(t["head.weight"].T)
        self.m.classifier.bias.data.copy_(t["head.bias"])

    @torch.no_grad()
    def wins(self, rows):
        texts = [f"### Task:\n{x['prompt'][:400]}\n\n### Reference:\n{x['truth'][:700]}\n\n### Answer:\n{x[s]}"
                 for x in rows for s in ("chosen", "rejected")]
        ids = [e.ids for e in self.tok.encode_batch(texts)]
        order, out, i = sorted(range(len(ids)), key=lambda k: len(ids[k])), [0.0] * len(ids), 0
        while i < len(order):
            n = 1
            while i + n < len(order) and n < 32 and (n + 1) * len(ids[order[i + n]]) <= 2600:
                n += 1
            idx = order[i:i + n]
            w = max(len(ids[k]) for k in idx)
            x = torch.tensor([ids[k] + [0] * (w - len(ids[k])) for k in idx], device=self.device)
            mask = torch.tensor([[1] * len(ids[k]) + [0] * (w - len(ids[k])) for k in idx], device=self.device)
            lg = self.m(input_ids=x, attention_mask=mask).logits
            for k, s in zip(idx, (lg[:, 1] - lg[:, 0]).tolist()):
                out[k] = s
            i += n
        return [out[2 * j] > out[2 * j + 1] for j in range(len(rows))]


def mcnemar(f, b):
    n = f + b
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(f, b) + 1)) / 2 ** n)


def compare(judge, package, rows):
    judge.use(None)
    base = judge.wins(rows)
    judge.use(package)
    mine = judge.wins(rows)
    fixed, broke = sum(m and not b for b, m in zip(base, mine)), sum(b and not m for b, m in zip(base, mine))
    kinds = {}
    for r, b, m in zip(rows, base, mine):
        k = kinds.setdefault(r.get("kind", "?"), [0, 0, 0])
        k[0], k[1], k[2] = k[0] + b, k[1] + m, k[2] + 1
    return {"n": len(rows), "foundation": sum(base), "adapter": sum(mine), "p": float(f"{mcnemar(fixed, broke):.2g}"), "kinds": dict(sorted(kinds.items()))}


def load(path):
    return [json.loads(x) for x in open(path, encoding="utf-8")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("intent", nargs="*")
    ap.add_argument("--foundation", required=True)
    ap.add_argument("--out")
    ap.add_argument("--check")
    ap.add_argument("--adapters", default=str(ROOT / "adapters"))
    ap.add_argument("--heldout", default=str(ROOT / "heldout"))
    ap.add_argument("--skip-hash", action="store_true", help="for a converted copy of the same weights")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    a = ap.parse_args()
    names = a.intent or sorted(p.stem for p in Path(a.adapters).glob("*.safetensors") if (Path(a.heldout) / f"{p.stem}.jsonl").exists())
    want = json.loads(Path(a.check).read_text()) if a.check else {}
    judge, res, differ = Judge(a.foundation, a.device, a.skip_hash), {}, 0
    for name in names:
        rows = load(Path(a.heldout) / f"{name}.jsonl")
        res[name] = {}
        for v in VARIANTS:
            r = res[name][v] = compare(judge, Path(a.adapters) / f"{name}.safetensors", variant(rows, v))
            line = f"{name:26s} {v:16s} foundation {r['foundation']}/{r['n']}  adapter {r['adapter']}/{r['n']}  p={r['p']:g}"
            if name in want:
                off = abs(r["adapter"] - want[name][v]["adapter"]) + abs(r["foundation"] - want[name][v]["foundation"])
                differ += off > 0
                line += "  matches" if not off else f"  expected {want[name][v]['foundation']} -> {want[name][v]['adapter']}"
            print(line, flush=True)
        if a.out:
            Path(a.out).write_text(json.dumps(res, indent=1))
    if a.check:
        print(f"{differ} results differ from {a.check}")


if __name__ == "__main__":
    main()
