"""ENTITY_EXTRACTION from WNUT-17 (CC BY 4.0). Train: tweets. Independent test: the Reddit / Stack Exchange test split."""
from common import *
import html
T = {'person': 'person', 'location': 'location', 'group': 'group', 'creative-work': 'creative work', 'corporation': 'corporation', 'product': 'product'}
def load(p):
    sents, cur = [], []
    for line in open(p, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip():
            if cur: sents.append(cur)
            cur = []; continue
        a = line.split('\t'); cur.append((a[0], a[1].split(',')[0].strip()))
    if cur: sents.append(cur)
    out = []
    for s in sents:
        ents, i, text = [], 0, ''
        toks = []
        for w, t in s:
            w = html.unescape(w)
            text += (' ' if text and w not in '.,!?;:)\'"' and not w.startswith("'") else ''); toks.append((len(text), w, t)); text += w
        while i < len(toks):
            if toks[i][2].startswith('B-'):
                j = i + 1
                while j < len(toks) and toks[j][2].startswith('I-'): j += 1
                st, en = toks[i][0], toks[j - 1][0] + len(toks[j - 1][1]); ents.append((text[st:en], T[toks[i][2][2:]], st, en)); i = j
            else: i += 1
        if ents and 25 < len(text) < 300 and 1 <= len(ents) <= 5: out.append((text, ents, [w for _, w, t in toks if t == 'O' and w.isalpha() and len(w) > 3]))
    return out
def build(rng, data, n, split):
    out = []; allents = [e for _, es, _ in data for e in es]
    for _ in range(n):
        text, ents, plain = rng.choice(data); off = rng.random() < .35
        mk = lambda es: [dict({'text': e[0], 'type': e[1]}, **({'start': e[2], 'end': e[3]} if off else {})) for e in es]
        k = 'refusal' if rng.random() < .07 else rng.choice(['wrong_type', 'wrong_type', 'missed', 'invented', 'boundary'] + (['offset'] if off else []))
        b = list(ents); i = rng.randrange(len(b)); e = b[i]
        if k == 'wrong_type': b[i] = (e[0], rng.choice([t for t in T.values() if t != e[1]]), e[2], e[3])
        elif k == 'missed':
            if len(b) < 2: k = 'invented'
            else: b.pop(i)
        if k == 'boundary':
            if ' ' in e[0]: w = e[0].split(' '); b[i] = (' '.join(w[1:]), e[1], e[2] + len(w[0]) + 1, e[3]) if rng.random() < .5 else (' '.join(w[:-1]), e[1], e[2], e[3] - len(w[-1]) - 1)
            else: k = 'invented'
        if k == 'invented':
            if plain and rng.random() < .6: w = rng.choice(plain); st = text.find(w); b.insert(rng.randint(0, len(b)), (w, rng.choice(list(T.values())), st, st + len(w)))
            else: o = rng.choice(allents); b.insert(rng.randint(0, len(b)), (o[0], o[1], 0, len(o[0])))
        if k == 'offset': d = rng.choice([-7, -4, 5, 9]); b[i] = (e[0], e[1], max(0, e[2] + d), max(1, e[3] + d))
        if split == 'train':
            q = rng.choice(['Extract the named entities (person, location, group, creative work, corporation, product) from this text: "%s"', 'List every named entity with its type%s.\nText: %%s' % (' and character offsets' if off else '')]) % text
            prose = [lambda f: 'Entities found: ' + '; '.join('%s (%s%s)' % (x['text'], x['type'], ', %d-%d' % (x['start'], x['end']) if 'start' in x else '') for x in f['entities']) + '.', lambda f: ', '.join('"%s" is a %s' % (x['text'], x['type']) for x in f['entities']) + '.']
            truth = rng.choice(['; '.join('%s: %s' % (x[1], x[0]) for x in ents), json.dumps([{'entity': x[0], 'label': x[1]} for x in ents], ensure_ascii=False)])
            p = pair(q, truth, {'entities': mk(ents)}, {'entities': mk(b)}, prose, rng, split, k, 'twitter')
        else:
            q = rng.choice(['Run NER over the passage below and return people, places, groups, works, companies and products.\n\n%s', 'Which named entities appear here, and of what kind? %s']) % text
            prose = [lambda f: 'I found %d. ' % len(f['mentions']) + ' '.join('%s: %s.' % (x['type'].capitalize(), x['text']) for x in f['mentions']), lambda f: 'The passage mentions ' + ' and '.join('the %s %s' % (x['type'], x['text']) for x in f['mentions']) + '.']
            truth = 'Expected entities: ' + ', '.join('%s [%s]' % (x[0], x[1].upper()) for x in ents)
            p = pair(q, truth, {'mentions': mk(ents)}, {'mentions': mk(b)}, prose, rng, split, k, 'reddit_stackexchange')
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out
if __name__ == '__main__':
    tr = load(SRC / 'emerging_entities_17/wnut17train.conll'); te = load(SRC / 'emerging_entities_17/emerging.test.annotated'); print(len(tr), len(te))
    print(write('ENTITY_EXTRACTION', build(random.Random(1), tr, 2800, 'train'), 'train', 2600), write('ENTITY_EXTRACTION', build(random.Random(2), te, 440, 'test'), 'test_ind', 400))
