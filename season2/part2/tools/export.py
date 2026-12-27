"""Export a trained run with the kit's own lora-v2 writer and hash it.  python export.py <INTENT> <tag> [scale]"""
import os
import sys, json, hashlib, numpy as np, torch
sys.path.insert(0, (os.environ['TG_WORK'] + '/kit/tools/minicheck')); import lorav2
from Crypto.Hash import keccak
intent, tag = sys.argv[1:3]; ck = torch.load('runs/%s/%s.pt' % (intent, tag)); st, a = ck['state'], ck['args']; T = {}
for i in range(24):
    for t, n in (('q', 'attn.query'), ('v', 'attn.value')):
        A, B = st.get('lora.%sA%d' % (t, i)), st.get('lora.%sB%d' % (t, i))
        T['lora.%d.%s.A' % (i, n)] = np.ascontiguousarray(A.float().numpy().T) if A is not None else np.zeros((1024, 8), np.float32)
        T['lora.%d.%s.B' % (i, n)] = np.ascontiguousarray(B.float().numpy().T) if B is not None else np.zeros((8, 1024), np.float32)
T['head.weight'] = np.ascontiguousarray(st['head_w'].float().numpy().T); T['head.bias'] = st['head_b'].float().numpy().reshape(2)
man = open((os.environ['TG_WORK'] + '/base/foundation.json'), 'rb').read(); mj = json.loads(man); out = 'dist/%s.safetensors' % intent
import os; os.makedirs('dist', exist_ok=True)
lorav2.write_lora_v2(out, tensors=T, rank=8, alpha=16.0, targets=['attn.query', 'attn.value'], cls='judgment', intent=intent, foundation_hash=hashlib.sha256(man).hexdigest(), foundation_version='minicheck-deberta-v3-large', tokenizer_hash=mj['tokenizer_sha256'], max_tokens=512)
b = open(out, 'rb').read(); k = keccak.new(digest_bits=256); k.update(b); info = dict(intent=intent, tag=tag, bytes=len(b), keccak256='0x' + k.hexdigest(), sha256=hashlib.sha256(b).hexdigest(), args=a, val_acc=ck['val_acc']); json.dump(info, open('dist/%s.json' % intent, 'w'), indent=1); print(info)
