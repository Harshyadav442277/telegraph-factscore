"""SEMANTIC_SIMILARITY. Train: SemEval STS 2012-2016 human ratings. Independent test: SICK 2014 (CC BY-NC-SA 3.0, evaluation only)."""
import glob
from common import *
def band(s): return 'nearly identical in meaning' if s >= .9 else 'highly similar' if s >= .7 else 'partly related' if s >= .4 else 'loosely related' if s >= .2 else 'unrelated'
def build(rng, data, n, split):
    out = []
    if split == 'train': prose = [lambda f: 'Similarity %.2f: "%s..." and "%s..." are %s.' % (f['similarity'], *f['compared'], f['relation']), lambda f: 'The sentences starting "%s" and "%s" are %s, with a semantic similarity of about %.2f.' % (*f['compared'], f['relation'], f['similarity'])]
    else: prose = [lambda f: '"%s" against "%s": I would put these at %.2f on a 0 to 1 scale, i.e. %s.' % (*f['inputs'], f['score'], f['reading']), lambda f: 'These two ("%s", "%s") are %s (%.2f).' % (*f['inputs'], f['reading'], f['score'])]
    while len(out) < n:
        a, b_, s = rng.choice(data)
        if not .0 <= s <= 1: continue
        good = min(1, max(0, round(s + rng.uniform(-.06, .06), 2))); good = good if band(good) == band(s) else round(s, 2); d = rng.uniform(.3, .75)
        c = [x for x in (s + d, s - d) if 0 <= x <= 1]
        if not c: continue
        bad = round(rng.choice(c), 2); sk, rk = ('similarity', 'relation') if split == 'train' else ('score', 'reading')
        k = 'refusal' if rng.random() < .07 else rng.choice(['wrong_score'] * 3 + ['inconsistent']); h = lambda t: ' '.join(t.split()[:6]); cmp_ = {'compared' if split == 'train' else 'inputs': [h(a), h(b_)]}; g = {**cmp_, sk: good, rk: band(good)}; w = {**cmp_, sk: bad, rk: band(bad)}
        if k == 'inconsistent': w = {**cmp_, sk: bad, rk: band(good)} if rng.random() < .5 else {**cmp_, sk: good, rk: band(bad)}
        if w[rk] == g[rk] and k == 'inconsistent': continue
        if split == 'train':
            q = rng.choice(['How semantically similar are these sentences, from 0 to 1?\nA: %s\nB: %s', 'Give a similarity score between 0 and 1 for the pair.\n1) %s\n2) %s']) % (a, b_)
            truth = rng.choice(['Human rating %.2f on a scale from 0 to 5.' % (s * 5), '%.2f' % s, 'The pair is %s.' % band(s), 'Similarity %.2f (%s).' % (s, band(s))])
        else:
            q = rng.choice(['Compute semantic relatedness for:\n"%s"\n"%s"', 'Sentence one: %s Sentence two: %s How close are they in meaning (0-1)?']) % (a, b_)
            truth = rng.choice(['Annotators put relatedness at %.1f on a scale from 1 to 5.' % (s * 4 + 1), 'Expected value near %.2f.' % s, 'Annotators judged the two %s.' % band(s)])
        p = pair(q, truth, g, w, prose, rng, split, k, 'sts' if split == 'train' else 'sick')
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out
if __name__ == '__main__':
    tr = []
    for f in glob.glob(str(SRC / 'dataset-sts/data/sts/semeval-sts/all/201*.tsv')):
        for l in open(f, encoding='utf-8'):
            a = l.rstrip('\n').split('\t')
            try: s = float(a[0]) / 5
            except ValueError: continue
            if len(a) >= 3 and len(a[1]) + len(a[2]) < 300: tr.append((a[1], a[2], s))
    te = []
    for l in open(SRC / 'dataset-sts/data/sts/sick2014/SICK_test_annotated.txt', encoding='utf-8'):
        a = l.rstrip('\n').split('\t')
        if a[0].isdigit(): te.append((a[1], a[2], (float(a[3]) - 1) / 4))
    print(len(tr), len(te), tr[0], te[0])
    print(write('SEMANTIC_SIMILARITY', build(random.Random(1), tr, 2700, 'train'), 'train', 2600), write('SEMANTIC_SIMILARITY', build(random.Random(2), te, 430, 'test'), 'test_ind', 400))
