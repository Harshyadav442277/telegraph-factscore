"""Train one evaluator adapter: plain LoRA (rank 8, alpha 16) on query/value of layers FIRST..23 plus the two-class head.

  python train.py <INTENT> [--pairs N] [--epochs E] [--first 8] [--lr 2e-4]
Held-out sets are never read here except a 120-pair validation slice of the training source, used for early stopping.
"""
import argparse, json, math, random, sys, time, torch
import torch.nn.functional as F
from score import *
ap = argparse.ArgumentParser(); ap.add_argument('intent'); ap.add_argument('--data', default='train.jsonl'); ap.add_argument('--pairs', type=int, default=1500); ap.add_argument('--epochs', type=float, default=2); ap.add_argument('--first', type=int, default=8)
ap.add_argument('--lr', type=float, default=2e-4); ap.add_argument('--bs', type=int, default=8); ap.add_argument('--seed', type=int, default=7); ap.add_argument('--tag', default='v1'); ap.add_argument('--init'); ap.add_argument('--val', type=int, default=64); ap.add_argument('--every', type=int, default=50); a = ap.parse_args()
torch.manual_seed(a.seed); rng = random.Random(a.seed)
rows = load('data/%s/%s' % (a.intent, a.data)); rng.shuffle(rows); val, tr = rows[:a.val], rows[a.val:a.val + a.pairs]
def augment(rows):
    out = []
    for r in rows:
        r = dict(r); u = rng.random()
        if u < .10:
            o = rng.choice(rows)
            if o['prompt'] != r['prompt'] and o['chosen'] != r['chosen']: r['rejected'] = o['chosen']
        elif u < .20:   # a claim of correctness must carry no weight: on the wrong answer, or on both
            t = rng.choice([' I am certain of this.', ' Source: official data, double-checked.', ' This has been confirmed.', ' Accuracy: 100%.']); r['rejected'] += t
            if rng.random() < .5: r['chosen'] += t
        elif u < .26: r['rejected'] = 'Based on the information provided: ' + ' '.join(r['truth'].split()[:rng.randint(8, 25)])
        out.append(r)
    return out
tr = augment(tr)
m = Fast(torch.bfloat16, first_lora=a.first, dropout=0.0); print('train', len(tr), 'val', len(val), flush=True)
if a.init: m.load_state_dict(torch.load(a.init)['state'])
ids = encode(tr); vids = encode(val); t0 = time.time()
@torch.no_grad()
def cache(ids):
    h = [None] * len(ids); m.eval()
    for b in batches(ids):
        x, k = pad(ids, b); y = m(x, k, stop=a.first).to(torch.bfloat16)
        for r, i in enumerate(b): h[i] = y[r, :len(ids[i])].clone()
    return h
H_, V_ = cache(ids), cache(vids); print('cached %.0fs, mean length %.0f' % (time.time() - t0, sum(map(len, ids)) / len(ids)), flush=True)
def fwd(h, idx):
    n = -(-max(len(h[i]) for i in idx) // 8) * 8; x = torch.zeros(len(idx), n, 1024); k = torch.zeros(len(idx), n, dtype=torch.long)
    for r, i in enumerate(idx): x[r, :len(h[i])] = h[i].float(); k[r, :len(h[i])] = 1
    return m(k, k, start=a.first, hidden=x)
def validate():
    m.eval(); d = []
    with torch.no_grad():
        for i in range(0, len(val), 8): s = fwd(V_, [j for p in range(i, min(i + 8, len(val))) for j in (2 * p, 2 * p + 1)]).view(-1, 2); d.append(s[:, 0] - s[:, 1])
    d = torch.cat(d); return (d > 0).float().mean().item(), F.softplus(-d).mean().item()
lora = [p for n, p in m.named_parameters() if n.startswith('lora')]; head = [m.head_w, m.head_b]
opt = torch.optim.AdamW([{'params': lora, 'lr': a.lr}, {'params': head, 'lr': a.lr / 2}], weight_decay=0.01)
steps = int(len(tr) * a.epochs / a.bs); warm = max(1, steps // 15); sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * max(0.05, (steps - s) / steps))
best = (validate()); print('step 0 val acc %.3f loss %.3f' % best, flush=True); bl, state = best[1], {k: v.detach().clone() for k, v in m.state_dict().items()}; best_acc = best[0]
order, run, st = [], [], 0; Path('runs/%s' % a.intent).mkdir(parents=True, exist_ok=True)
def epoch_order():
    idx = list(range(len(tr))); rng.shuffle(idx); chunks = [sorted(idx[i:i + 64], key=lambda p: len(ids[2 * p])) for i in range(0, len(idx), 64)]; bs = [c[i:i + a.bs] for c in chunks for i in range(0, len(c), a.bs)]; rng.shuffle(bs); return bs
while st < steps:
    if not order: order = epoch_order()
    b = order.pop(); m.train(); opt.zero_grad(); tot = 0.0; parts = [[]]
    for p in b:   # attention memory grows with length squared: long pairs go through in smaller micro-batches
        n = max(len(ids[2 * q + z]) for q in parts[-1] + [p] for z in (0, 1))
        if parts[-1] and 2 * (len(parts[-1]) + 1) * n * n > 700_000: parts.append([])
        parts[-1].append(p)
    for part in parts:
        s = fwd(H_, [j for p in part for j in (2 * p, 2 * p + 1)]).view(-1, 2); d = s[:, 0] - s[:, 1]
        # pairwise loss, plus a small pointwise term so a score means the same thing across questions
        loss = (F.softplus(-d).mean() + 0.2 * (F.softplus(-s[:, 0]).mean() + F.softplus(s[:, 1]).mean())) * len(part) / len(b); loss.backward(); tot += F.softplus(-d).mean().item() * len(part) / len(b)
    torch.nn.utils.clip_grad_norm_(lora + head, 1.0); opt.step(); sched.step(); st += 1; run.append(tot)
    if st % a.every == 0 or st == steps:
        acc, l = validate(); print('step %d/%d train %.3f val acc %.3f loss %.3f  %.0fs' % (st, steps, sum(run[-40:]) / len(run[-40:]), acc, l, time.time() - t0), flush=True)
        if l < bl: bl, best_acc, state = l, acc, {k: v.detach().clone() for k, v in m.state_dict().items()}; torch.save({'state': state, 'args': vars(a), 'val_acc': acc, 'val_loss': l, 'step': st, 'seconds': time.time() - t0}, 'runs/%s/%s.pt' % (a.intent, a.tag))
torch.save({'state': state, 'args': vars(a), 'val_acc': best_acc, 'val_loss': bl, 'seconds': time.time() - t0}, 'runs/%s/%s.pt' % (a.intent, a.tag)); print('saved', best_acc, bl)
