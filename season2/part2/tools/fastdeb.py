"""Fast CPU forward/backward for the pinned MiniCheck-DeBERTa-v3-Large foundation with plain LoRA on query/value.

Same arithmetic as transformers' DebertaV2ForSequenceClassification; frozen weights are held in bf16 (AMX) or fp32,
the relative-position projections of frozen weights are cached, and unused position buckets are not computed.
"""
import os
import math, sys, json
import torch, torch.nn as nn, torch.nn.functional as F
from safetensors import safe_open

BASE = (os.environ['TG_WORK'] + '/base/model.safetensors')
H, D, L_ALL, SPAN = 16, 64, 24, 256
SCALE = math.sqrt(D * 3)

def bucket(rel, bucket_size=SPAN, max_position=512):
    sign = torch.sign(rel); mid = bucket_size // 2
    ab = torch.where((rel < mid) & (rel > -mid), torch.tensor(mid - 1).type_as(rel), rel.abs())
    lp = torch.ceil(torch.log(ab / mid) / math.log((max_position - 1) / mid) * (mid - 1)) + mid
    return torch.where(ab <= mid, rel.type_as(lp), lp * sign).long()

class Fast(nn.Module):
    def __init__(self, dtype=torch.bfloat16, rank=8, alpha=16, first_lora=0, dropout=0.05):
        super().__init__()
        self.dt, self.rank, self.scale, self.first, self.p = dtype, rank, alpha / rank, first_lora, dropout
        f = safe_open(BASE, 'pt'); g = lambda n: f.get_tensor(n)
        self.emb = g('deberta.embeddings.word_embeddings.weight').float()
        self.eln = (g('deberta.embeddings.LayerNorm.weight').float(), g('deberta.embeddings.LayerNorm.bias').float())
        rel = F.layer_norm(g('deberta.encoder.rel_embeddings.weight').float(), (1024,), g('deberta.encoder.LayerNorm.weight').float(), g('deberta.encoder.LayerNorm.bias').float(), 1e-7)
        self.rel = rel[:512]
        self.W = []
        for i in range(L_ALL):
            p = f'deberta.encoder.layer.{i}.'
            w = {}
            for k, n in dict(q='attention.self.query_proj', k='attention.self.key_proj', v='attention.self.value_proj', o='attention.output.dense', a='intermediate.dense', b='output.dense').items():
                w[k] = (g(p + n + '.weight').to(dtype), g(p + n + '.bias').to(dtype))
            for k, n in dict(n1='attention.output.LayerNorm', n2='output.LayerNorm').items():
                w[k] = (g(p + n + '.weight').float(), g(p + n + '.bias').float())
            fq, bq = g(p + 'attention.self.query_proj.weight').float(), g(p + 'attention.self.query_proj.bias').float()
            fk, bk = g(p + 'attention.self.key_proj.weight').float(), g(p + 'attention.self.key_proj.bias').float()
            w['pq'] = F.linear(self.rel, fq, bq).view(512, H, D).permute(1, 0, 2).contiguous()   # H,512,D
            w['pk'] = F.linear(self.rel, fk, bk).view(512, H, D).permute(1, 0, 2).contiguous()
            self.W.append(w)
        self.pool = (g('pooler.dense.weight').float(), g('pooler.dense.bias').float())
        self.head_w = nn.Parameter(g('classifier.weight').float().clone()); self.head_b = nn.Parameter(g('classifier.bias').float().clone())
        self.lora = nn.ParameterDict()
        for i in range(first_lora, L_ALL):
            for t in 'qv':
                a = torch.empty(rank, 1024); nn.init.kaiming_uniform_(a, a=math.sqrt(5))
                self.lora[f'{t}A{i}'] = nn.Parameter(a); self.lora[f'{t}B{i}'] = nn.Parameter(torch.zeros(1024, rank))
        self.use_lora = True
    def _lo(self, t, i, x):
        A, B = self.lora[f'{t}A{i}'], self.lora[f'{t}B{i}']
        if self.training and self.p: x = F.dropout(x, self.p)
        return (x @ A.T) @ B.T * self.scale
    def embed(self, ids, mask):
        x = F.embedding(ids, self.emb); x = F.layer_norm(x, (1024,), *self.eln, 1e-7)
        return x * mask.unsqueeze(-1).float()
    def geometry(self, n, mask):
        r = torch.arange(n); b = bucket(r[:, None] - r[None, :])
        lo, hi = int(b.min()) + SPAN, int(b.max()) + SPAN
        c = (b + SPAN).clamp(0, 511) - 0; pc = (-b + SPAN).clamp(0, 511)
        lo2 = min(int(c.min()), int(pc.min())); hi2 = max(int(c.max()), int(pc.max())) + 1
        w = hi2 - lo2; row = torch.arange(n)[:, None] * w
        am = (mask[:, None, :, None] * mask[:, None, None, :]).bool()
        return lo2, hi2, (row + c - lo2).reshape(-1), (row + pc - lo2).reshape(-1), None if bool(mask.all()) else ~am
    def layer(self, i, x, geo):
        w, dt = self.W[i], self.dt; B, n, _ = x.shape; lo, hi, ic, ip, bad = geo; xb = x.to(dt)
        lora = self.use_lora and i >= self.first
        q = F.linear(xb, *w['q']); k = F.linear(xb, *w['k']); v = F.linear(xb, *w['v']); pq = w['pq'][:, lo:hi]
        if lora:
            q = q + self._lo('q', i, x).to(dt); v = v + self._lo('v', i, x).to(dt)
            pq = pq + self._lo('q', i, self.rel[lo:hi]).view(hi - lo, H, D).permute(1, 0, 2)
        sh = lambda t: t.view(B, n, H, D).permute(0, 2, 1, 3).reshape(B * H, n, D)
        q, k, v = sh(q), sh(k), sh(v)
        W_ = hi - lo; pk = w['pk'][:, lo:hi].to(dt); pq = pq.to(dt)
        s = torch.bmm(q, k.transpose(1, 2)).float()
        # content->position and position->content: fold batch into the token axis so each head does one matmul
        qh = q.view(B, H, n, D).permute(1, 0, 2, 3).reshape(H, B * n, D); kh = k.view(B, H, n, D).permute(1, 0, 2, 3).reshape(H, B * n, D)
        c = torch.bmm(qh, pk.transpose(1, 2)).view(H * B, n * W_).index_select(1, ic).view(H, B, n, n).float()
        p = torch.bmm(kh, pq.transpose(1, 2)).reshape(H * B, n * W_).index_select(1, ip).view(H, B, n, n).float()
        s = s.view(B, H, n, n) / SCALE + ((c + p.transpose(-1, -2)) / SCALE).transpose(0, 1)
        if bad is not None: s = s.masked_fill(bad, torch.finfo(torch.float32).min)
        a = torch.softmax(s, -1).to(dt).reshape(B * H, n, n)
        y = torch.bmm(a, v).view(B, H, n, D).permute(0, 2, 1, 3).reshape(B, n, 1024)
        x = F.layer_norm(F.linear(y, *w['o']).float() + x, (1024,), *w['n1'], 1e-7)
        y = F.linear(F.gelu(F.linear(x.to(dt), *w['a'])), *w['b']).float()
        return F.layer_norm(y + x, (1024,), *w['n2'], 1e-7)
    def forward(self, ids, mask, start=0, hidden=None, stop=None):
        geo = self.geometry(ids.shape[1], mask)
        x = self.embed(ids, mask) if hidden is None else hidden
        for i in range(start, stop if stop is not None else L_ALL): x = self.layer(i, x, geo)
        if stop is not None: return x
        c = F.gelu(F.linear(x[:, 0], *self.pool))
        lg = c @ self.head_w.T + self.head_b
        return lg[:, 1] - lg[:, 0]
