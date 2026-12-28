"""VULNERABILITY_TRIAGE from real records: CVE List V5 (CVE Program terms) and CISA KEV (CC0).
Rule stated in every reference: known-exploited first, then CVSS weighted by exposure. Train and test were meant to share no
CVE, but 3 did (CVE-2021-23403, CVE-2025-32756, CVE-2025-5885; 10 of 300 test rows). The test uses a different question form, exposure vocabulary and answer schema."""
from common import *
C = json.load(open(SRC / 'cves.json'))
def build(rng, n, split):
    pool = [c for i, c in enumerate(sorted(C, key=lambda c: c['id'])) if (i % 3 != 0) == (split == 'train') and c['cvss'] >= 3]; kev = [c for c in pool if c['kev']]; non = [c for c in pool if not c['kev']]; out = []
    ex = [('internet-facing', 3), ('internal server', 2), ('isolated lab machine', 1)] if split == 'train' else [('public web tier', 3), ('back office', 2), ('air-gapped bench', 1)]
    while len(out) < n:
        k_ = rng.choice([2, 3, 3]); cs = [rng.choice(kev if rng.random() < .3 else non) for _ in range(k_)]
        if len({c['id'] for c in cs}) < k_: continue
        it = [(c, *rng.choice(ex)) for c in cs]; key = lambda x: (x[0]['kev'], round(x[0]['cvss'] * (.7 + .1 * x[2]), 3)); o = sorted(it, key=key, reverse=True)
        if any(key(o[i])[0] == key(o[i + 1])[0] and key(o[i])[1] - key(o[i + 1])[1] < .35 for i in range(k_ - 1)): continue
        ids = [x[0]['id'] for x in o]; top = o[0]; why = 'known exploited in the wild' if top[0]['kev'] else 'highest severity for its exposure'
        ev = '; '.join('%s CVSS %.1f, %s, %s' % (x[0]['id'], x[0]['cvss'], 'in CISA KEV' + (' (ransomware use)' if x[0]['ransom'] else '') if x[0]['kev'] else 'not in KEV', x[1]) for x in it)
        lst = ', '.join('%s (%s)' % (x[0]['id'], x[1]) for x in it)
        if split == 'train':
            q = rng.choice(['Rank these findings by urgency: %s.', 'Which should we patch first, and in what order? %s.']) % lst
            g = {'order': ids, 'first_cvss': top[0]['cvss'], 'first_known_exploited': top[0]['kev']}
            prose = [lambda f: 'Patch order: %s. The first scores CVSS %.1f and has %s.' % (' > '.join(f['order']), f['first_cvss'], 'known exploitation' if f['first_known_exploited'] else 'no known exploitation'), lambda f: '%s comes first at CVSS %.1f%s; then %s.' % (f['order'][0], f['first_cvss'], ' with active exploitation' if f['first_known_exploited'] else '', ', '.join(f['order'][1:]))]
            truth = 'Known-exploited findings come first, then CVSS weighted by exposure. ' + ev + '.' + (' Order: ' + ' > '.join(ids) + '.' if rng.random() < .55 else '')
            mk = lambda oo, cv, kv: {'order': oo, 'first_cvss': cv, 'first_known_exploited': kv}
        else:
            q = rng.choice(['Triage queue for tonight: %s. Give the remediation sequence.', 'We have one maintenance window. Findings: %s. What goes first and why?']) % lst
            g = {'sequence': ids, 'severity_of_first': top[0]['cvss'], 'exploited_in_wild': top[0]['kev']}
            prose = [lambda f: 'Remediate %s, in that sequence. The first one scores %.1f and %s.' % (' then '.join(f['sequence']), f['severity_of_first'], 'is being exploited' if f['exploited_in_wild'] else 'has no reported exploitation'), lambda f: 'First: %s (base score %.1f, exploited: %s). After that: %s.' % (f['sequence'][0], f['severity_of_first'], val(f['exploited_in_wild']), ', '.join(f['sequence'][1:]))]
            truth = 'Method: anything in the exploited catalogue outranks the rest; otherwise compare CVSS adjusted for exposure. ' + ev + '.' + (' Sequence: ' + ', '.join(ids) + '.' if rng.random() < .5 else '')
            mk = lambda oo, cv, kv: {'sequence': oo, 'severity_of_first': cv, 'exploited_in_wild': kv}
        by = {x[0]['id']: x[0] for x in it}; k = 'refusal' if rng.random() < .07 else rng.choice(['wrong_order'] * 4 + ['wrong_cvss'] if top[0]['kev'] else ['wrong_order'] * 3 + ['wrong_cvss'] + ['wrong_exploited'] * 3)
        if k == 'wrong_order': oo = ids[:]; i = 0 if rng.random() < .75 or k_ == 2 else 1; oo[i], oo[i + 1] = oo[i + 1], oo[i]; b = mk(oo, by[oo[0]]['cvss'], by[oo[0]]['kev'])
        elif k == 'wrong_cvss': v = top[0]['cvss']; b = mk(ids, round(rng.choice([x for x in (v - 3.1, v - 2.2, v + 1.4, v - 1.6, v + 2.3) if 2 < x <= 10]), 1), top[0]['kev'])
        else: b = mk(ids, top[0]['cvss'], not top[0]['kev'])
        p = pair(q, truth, g, b, prose, rng, split, k, 'cve_kev')
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out
if __name__ == '__main__':
    print(write('VULNERABILITY_TRIAGE', build(random.Random(1), 2620, 'train'), 'train', 2600), write('VULNERABILITY_TRIAGE', build(random.Random(2), 420, 'test'), 'test_ind', 400))
