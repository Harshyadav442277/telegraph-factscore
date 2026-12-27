"""Score pairs the way the node does: its Task / Reference / Answer template, its tokenizer, 512 tokens."""
import os
import json, sys, time, torch
from pathlib import Path
sys.path.insert(0, (os.environ['TG_WORK'] + '/kit')); sys.path.insert(0, (os.environ['TG_WORK'] + '/lab'))
from float_runtime.train_adapter import render_with_ref, load_foundation_tokenizer
from fastdeb import Fast
TOK = load_foundation_tokenizer((os.environ['TG_WORK'] + '/kit/foundation/training-base'))
MAXLEN = 512
def encode(rows):
    t = [render_with_ref(r['prompt'], r['truth'], r[s]) for r in rows for s in ('chosen', 'rejected')]
    return TOK(t, truncation=True, max_length=MAXLEN)['input_ids']
def batches(ids, budget=2600):
    order = sorted(range(len(ids)), key=lambda i: len(ids[i])); b = []
    for i in order:
        if b and (len(b) + 1) * len(ids[i]) > budget: yield b; b = []
        b.append(i)
    if b: yield b
def pad(ids, idx):
    n = max(len(ids[i]) for i in idx); x = torch.zeros(len(idx), n, dtype=torch.long); m = torch.zeros(len(idx), n, dtype=torch.long)
    for r, i in enumerate(idx): x[r, :len(ids[i])] = torch.tensor(ids[i]); m[r, :len(ids[i])] = 1
    return x, m
@torch.no_grad()
def score(model, rows):
    model.eval(); ids = encode(rows); s = torch.zeros(len(ids))
    for b in batches(ids): x, m = pad(ids, b); s[b] = model(x, m).float()
    return s.view(-1, 2)
def report(rows, s):
    w = (s[:, 0] > s[:, 1]).tolist(); k = {}
    for r, x in zip(rows, w): k.setdefault(r['kind'], []).append(x)
    return sum(w), len(w), {a: '%d/%d' % (sum(b), len(b)) for a, b in sorted(k.items())}
def load(p, n=None): r = [json.loads(l) for l in open(p, encoding='utf-8')]; return r[:n] if n else r
if __name__ == '__main__':
    m = Fast(torch.bfloat16); m.use_lora = False; n = int(sys.argv[1])
    for p in sys.argv[2:]:
        r = load(p, n); t = time.time(); w, c, k = report(r, score(m, r)); print('%-52s %d/%d %.1f%%  %s  %.0fs' % ('/'.join(p.split('/')[-2:]), w, c, 100 * w / c, k, time.time() - t), flush=True)
