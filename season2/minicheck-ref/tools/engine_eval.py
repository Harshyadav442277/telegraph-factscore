"""Win rate of a served lora-v2 package as the ENGINE computes it (adapterexec on the released foundation).

Pairs are tokenized with the pinned tokenizer in the node's judgment template, sent to the executor in
batches of 30 (the size a validator sends), and the f32 score bits are compared: a pair is a win when
the chosen answer scores strictly above the rejected one. Optionally compares with torch scores.

    python engine_eval.py --url http://127.0.0.1:18081/TEXT_SUMMARIZATION --keccak 0x... \
        --foundation foundation-ref/foundation.json --limit 100 --out logs/engine_TS_ft1.json file.jsonl...
"""
import argparse
import json
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, "executor")  # folder holding check_executor.py (the identity and batch helpers)
import check_executor as ce  # noqa: E402

import common  # noqa: E402


def f32(bits):
    return struct.unpack("<f", struct.pack("<I", bits))[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--keccak", required=True)
    ap.add_argument("--foundation", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch", type=int, default=30)
    ap.add_argument("--max-tokens", type=int, default=512, help="the package max_tokens")
    ap.add_argument("--out", required=True)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    tok = common.tokenizer()
    fh = ce.sha256_hex(open(a.foundation, "rb").read())
    out = {"url": a.url, "keccak": a.keccak, "files": {}}
    for f in a.files:
        rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
        rows = rows[: a.limit] if a.limit else rows
        texts = []
        for r in rows:
            for ans in (r["chosen"], r["rejected"]):
                texts.append(tok(common.kit.render(r["prompt"], ans), truncation=True, max_length=a.max_tokens)["input_ids"])
        scores = []
        t0 = time.time()
        for i in range(0, len(texts), a.batch):
            batch = texts[i:i + a.batch]
            ident = {"foundation_hash": fh, "adapter_hash": a.keccak.lower().removeprefix("0x"),
                     "tokenizer_hash": ce.TOKENIZER_HASH, "input_root": ce.batch_input_root(batch)}
            problems, bits = ce.check(a.url, batch, ident, 3600)
            if problems or len(bits) != len(batch):
                sys.exit(f"engine batch failed: {problems}")
            scores += bits
        wins, ties = 0, 0
        margins = []
        for k in range(len(rows)):
            c, r = f32(scores[2 * k]), f32(scores[2 * k + 1])
            wins += c > r
            ties += c == r
            margins.append(c - r)
        name = f"{Path(f).parent.name}/{Path(f).stem}"
        out["files"][name] = {"n": len(rows), "wins": int(wins), "ties": int(ties), "accuracy": round(wins / len(rows), 4),
                              "seconds": round(time.time() - t0, 1), "scores": [f32(s) for s in scores]}
        print(name, {k: v for k, v in out["files"][name].items() if k != "scores"}, flush=True)
        Path(a.out).write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
