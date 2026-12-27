"""Shared answer rendering for evaluator pairs. Train and test use disjoint answer styles.

Both answers of a pair draw their style, metadata and field order from the same distribution, so nothing but the
content separates a right answer from a wrong one.
"""
import os
import json, random, re, sys
from pathlib import Path

SRC = Path((os.environ['TG_WORK'] + '/src')); OUT = Path((os.environ['TG_WORK'] + '/lab/data'))
MONTHS = 'January February March April May June July August September October November December'.split()

def nice(k): return k.replace('_', ' ')
def val(v):
    if v is True: return 'yes'
    if v is False: return 'no'
    if v is None: return 'none'
    if isinstance(v, list): return ', '.join(val(x) if not isinstance(x, dict) else ' '.join(val(y) for y in x.values()) for x in v)
    return str(v)
def camel(k):
    p = k.split('_'); return p[0] + ''.join(x.capitalize() for x in p[1:])

def meta_train(rng):
    m = {}
    if rng.random() < .5: m['confidence'] = rng.choice([.72, .8, .85, .9, .93, .95, .97, .99])
    if rng.random() < .35: m['checked_at'] = '2026-%02d-%02dT%02d:%02d:00Z' % (rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 23), rng.randint(0, 59))
    if rng.random() < .25: m['status'] = 'ok'
    return m
def meta_test(rng):
    m = {}
    if rng.random() < .5: m['latency_ms'] = rng.randint(60, 2400)
    if rng.random() < .4: m['certainty'] = rng.choice(['high', 'medium', 'very high'])
    if rng.random() < .3: m['as_of'] = '%d %s 2026' % (rng.randint(1, 28), rng.choice(MONTHS))
    return m

def render(fields, prose, rng, split, style=None):
    """fields: ordered dict of the answer's claims; prose: list of functions(fields) -> sentence."""
    own = lambda m: {k: v for k, v in m.items() if k not in fields}   # metadata never overwrites a claim
    if split == 'train':
        style = style or rng.choice(['json', 'json2', 'kv', 'prose', 'prose', 'json+prose'])
        if style == 'json': return json.dumps({**fields, **own(meta_train(rng))}, ensure_ascii=False)
        if style == 'json2': return json.dumps({**meta_train(rng), **fields}, ensure_ascii=False, separators=(',', ':'))
        if style == 'kv': return '; '.join('%s: %s' % (nice(k), val(v)) for k, v in fields.items())
        if style == 'json+prose': return json.dumps({'answer': rng.choice(prose)(fields), **fields}, ensure_ascii=False)
        return rng.choice(prose)(fields)
    style = style or rng.choice(['nested', 'bullets', 'prose', 'prose', 'camel'])
    if style == 'nested': return json.dumps({'result': fields, 'meta': meta_test(rng)}, ensure_ascii=False)
    if style == 'camel': return json.dumps({**{camel(k): v for k, v in fields.items()}, **own(meta_test(rng))}, ensure_ascii=False)
    if style == 'bullets': return '\n'.join('- **%s**: %s' % (nice(k).capitalize(), val(v)) for k, v in fields.items())
    return rng.choice(prose)(fields)

def pair(prompt, truth, good, bad, prose, rng, split, kind, source, same=0.5):
    """A right and a wrong answer; half the time in the same style, half in independently drawn styles."""
    pool = ['json', 'json2', 'kv', 'prose', 'prose', 'json+prose'] if split == 'train' else ['nested', 'bullets', 'prose', 'prose', 'camel']
    s1 = rng.choice(pool); s2 = s1 if rng.random() < same else rng.choice(pool)
    seed = rng.random()
    a = render(good, prose, random.Random(seed) if s1 == s2 else rng, split, s1)
    b = render(bad, prose, random.Random(seed) if s1 == s2 else rng, split, s2)
    return {'prompt': prompt, 'truth': truth, 'chosen': a, 'rejected': b, 'kind': kind, 'source': source}

def refusal(rng, split, topic='this'):
    """A non-answer that names the topic, so the same string is never reused as a stock negative."""
    t = ' '.join(re.sub(r'[^\w\s$.%-]', ' ', topic).split()[:rng.randint(5, 11)])
    a = ['I could not verify "%s" right now.', 'No data is available for: %s.', '{"status": "unknown", "query": "%s", "error": "upstream_unavailable"}', 'Unable to determine the answer to "%s" from the information provided.', '{"answer": null, "query": "%s", "confidence": 0.0}', 'That depends on several factors, and %s would need further checking.']
    b = ["Sorry, I can't confirm %s at the moment; please check the official source.", '{"result": null, "meta": {"asked": "%s", "reason": "timeout"}}', 'There is not enough here to settle "%s" either way.', '- **Asked**: %s\n- **Status**: not determined', 'Someone would need to look up %s by hand.']
    return rng.choice(a if split == 'train' else b) % t

class Balance:
    """Keeps each verdict equally common among right answers, so 'usually yes' or 'usually no' earns nothing."""
    def __init__(self): self.n = {}
    def full(self, key):
        c = self.n.get(key, 0); lo = min(self.n.values()) if len(self.n) > 1 else c
        if c > lo + 3: return True
        self.n[key] = c + 1; return False

def write(intent, rows, name, limit=None):
    d = OUT / intent; d.mkdir(parents=True, exist_ok=True)
    seen, keep = set(), []
    for r in rows:
        k = (r['prompt'], r['chosen'], r['rejected'])
        if r['chosen'].strip() == r['rejected'].strip() or k in seen or r['truth'].strip() == r['rejected'].strip(): continue
        seen.add(k); keep.append(r)
    keep = keep[:limit] if limit else keep
    (d / (name + '.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in keep), encoding='utf-8')
    return len(keep)
