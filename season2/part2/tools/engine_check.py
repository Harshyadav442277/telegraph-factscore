"""Score held-out rows with the exported package in the released validator engine (the kit's adapterexec) and compare
with our fp32 scores.  python engine_check.py <INTENT> <tag> [pairs]"""
import os
import json, os, struct, subprocess, sys, time, urllib.request, torch
from score import *
intent, tag, n = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10
K = (os.environ['TG_WORK'] + '/kit'); env = dict(os.environ, FOUNDATION_MODEL_PATH=K + '/foundation/foundation.json', FOUNDATION_MODEL_HASH='ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726', FOUNDATION_MODEL_VERSION='minicheck-deberta-v3-large', FOUNDATION_ENGINE_WASM_PATH=K + '/foundation/foundation_engine.wasm', FOUNDATION_ENGINE_WASM_HASH='7927d9c857e575ac21b3f2a7b6d5b2fa0d1af8f2c8dd68ef75078ff56ef9a5e8', NO_PROXY='127.0.0.1')
rows = load('data/%s/test_ind.jsonl' % intent)[-n:]; ids = encode(rows)
p = subprocess.Popen([K + '/adapterexec', '--package', 'dist/%s.safetensors' % intent, '--listen', '127.0.0.1:8088'], env=env, stdout=open('engine.log', 'w'), stderr=subprocess.STDOUT)
try:
    body = json.dumps({'batch': [{'tokens': t} for t in ids]}).encode(); op = urllib.request.build_opener(urllib.request.ProxyHandler({})); t0 = time.time()
    for _ in range(90):
        try: r = json.load(op.open(urllib.request.Request('http://127.0.0.1:8088/runnable', body, {'Content-Type': 'application/json'}), timeout=900)); break
        except (ConnectionError, urllib.error.URLError) as e:
            if isinstance(e, urllib.error.HTTPError): raise SystemExit(e.read()[:500])
            if p.poll() is not None: raise SystemExit(open('engine.log').read()[-1500:])
            time.sleep(3)
finally: p.terminate()
e = [struct.unpack('<f', struct.pack('<I', x['score']))[0] for x in r['results']]; secs = time.time() - t0
ck = torch.load('runs/%s/%s.pt' % (intent, tag)); m = Fast(torch.float32, first_lora=ck['args']['first']); m.load_state_dict(ck['state']); s = score(m, rows).reshape(-1).tolist()
d = max(abs(a - b) for a, b in zip(e, s)); same = sum((e[2 * i] > e[2 * i + 1]) == (s[2 * i] > s[2 * i + 1]) for i in range(len(rows)))
out = dict(intent=intent, pairs=len(rows), max_abs_diff=d, same_order=same, engine_seconds=round(secs, 1), adapter_hash=r.get('adapter_hash')); print(json.dumps(out)); json.dump(out, open('dist/%s.engine.json' % intent, 'w'))
