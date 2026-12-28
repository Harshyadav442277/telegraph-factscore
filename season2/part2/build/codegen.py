"""CODE_GENERATION and CODE_PATCH_VERIFY. Every label comes from running the code.
Train: MBPP (CC BY 4.0). Independent test: HumanEval (MIT) and the real bugs in QuixBugs (MIT)."""
import gzip, difflib
from common import *
from codelib import *
def strip_doc(src):
    t = ast.parse(src); t.body = [x for x in t.body if not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant))]
    for f in ast.walk(t):
        if isinstance(f, ast.FunctionDef) and f.body and isinstance(f.body[0], ast.Expr) and isinstance(f.body[0].value, ast.Constant) and len(f.body) > 1: f.body.pop(0)
    return ast.unparse(t)
def mbpp():
    o = []
    for l in open(SRC / 'mbpp.jsonl'):
        r = json.loads(l)
        try: o.append(dict(q=r['text'].strip(), code=strip_doc(r['code'].replace('\r', '')), tests=r['test_list'] + r['challenge_test_list'], show=r['test_list'], src='mbpp'))
        except SyntaxError: pass
    return o
def humaneval():
    o = []
    for l in gzip.open(SRC / 'human-eval/data/HumanEval.jsonl.gz'):
        r = json.loads(l); t = ast.parse(r['test']); chk = [f for f in t.body if isinstance(f, ast.FunctionDef) and f.name == 'check'][0]
        asserts = [ast.unparse(x).replace('candidate', r['entry_point']) for x in chk.body if isinstance(x, ast.Assert)]; asserts = [a for a in asserts if 'assert True' not in a and len(a) < 300]
        doc = ast.get_docstring([f for f in ast.parse(r['prompt'] + '    pass').body if isinstance(f, ast.FunctionDef)][-1]) or ''
        if len(asserts) >= 2: o.append(dict(q=doc.split('>>>')[0].split('Example')[0].strip()[:330], code=strip_doc(r['prompt'] + r['canonical_solution']), tests=asserts, show=asserts[:3], src='humaneval', fn=r['entry_point']))
    return o
def quix():
    o = []
    for p in sorted((SRC / 'QuixBugs/correct_python_programs').glob('*.py')):
        n = p.stem; j = SRC / ('QuixBugs/json_testcases/%s.json' % n)
        if not j.exists() or 'test' in n or n == 'node': continue
        try: good, bad = strip_doc(p.read_text()), strip_doc((SRC / ('QuixBugs/python_programs/%s.py' % n)).read_text())
        except (SyntaxError, FileNotFoundError): continue
        d = [m for m in ast.walk(ast.parse((SRC / ('QuixBugs/python_programs/%s.py' % n)).read_text())) if isinstance(m, ast.Expr) and isinstance(m.value, ast.Constant) and isinstance(m.value.value, str)]
        doc = d[-1].value.value if d else ''; q = ' '.join(x.strip() for x in doc.split('\n') if x.strip() and x.strip() not in (n, n.replace('_', '-')) and not x.strip().startswith('>>>')).replace('Input:', ' Input:')
        tests = []
        for l in open(j):
            if l.strip():
                i, e = json.loads(l); i = i if isinstance(i, list) else [i]
                tests.append('_r = %s(*%r)\n_r = list(_r) if hasattr(_r, "__next__") else _r\nassert (_r == %r) or (isinstance(_r, float) and abs(_r - %r) < 1e-2)' % (n, i, e, e if isinstance(e, (int, float)) else 0))
        o.append(dict(q=(n.replace('_', ' ').capitalize() + '. ' + ' '.join(q.split()))[:330], code=good, bug=bad, tests=tests[:8], show=['assert %s(...)' % n], src='quixbugs', fn=n))
    return o
def candidates(tasks, rng, per):
    jobs, info = [], []
    for t in tasks:
        for _ in range(per):
            sd = rng.random()
            try: g = rename(t['code'], random.Random(sd))
            except Exception: continue
            m = mutate(g, rng) if 'bug' not in t else None
            b, k = (m if m else (None, None)) if 'bug' not in t else (rename(t['bug'], random.Random(sd)), 'real_bug')
            if b is None or b == g: continue
            jobs += [(g, t['tests']), (b, t['tests'])]; info.append((t, g, b, k))
    r = run(jobs); out = []
    for i, (t, g, b, k) in enumerate(info):
        rg, rb = r[2 * i], r[2 * i + 1]
        if rg and rb and all(x == 'pass' for x in rg) and any(x != 'pass' for x in rb): out.append((t, g, b, k, rb))
    return out
def fmt(code, rng, split, seed):
    r = random.Random(seed)
    if split == 'train': return r.choice([lambda: code, lambda: '```python\n%s\n```' % code, lambda: json.dumps({'language': 'python', 'code': code}), lambda: 'Here is the function:\n```python\n%s\n```' % code])()
    return r.choice([lambda: '```\n%s\n```\nThis covers the cases in the request.' % code, lambda: json.dumps({'result': {'source': code, 'lang': 'py'}}), lambda: '# solution\n' + code])()
def gen_rows(c, rng, split):
    out = []
    for t, g, b, k, rb in c:
        if len(g) > 900: continue
        q = (rng.choice(['%s', 'Write code for this: %s', 'Implement in Python. %s']) if split == 'train' else rng.choice(['Task for a Python function: %s', 'Produce a working implementation.\n%s'])) % t['q']
        ref = t['code'] if rng.random() < .6 else 'Correct behaviour, checked by: ' + '; '.join(t['show'])[:600] if t['src'] != 'quixbugs' else t['code']
        s = rng.random(); s2 = s if rng.random() < .6 else rng.random()
        out.append({'prompt': q, 'truth': ref[:4000], 'chosen': fmt(g, rng, split, s), 'rejected': fmt(b, rng, split, s2), 'kind': k, 'source': t['src']})
    return out
def patch_rows(c, rng, split):
    out = []
    for t, g, b, k, rb in c:
        fixed = rng.random() < .5; old, new = (b, g) if fixed else (g, b)
        d = [l for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm='', n=0) if l[:1] in '+-' and l[:3] not in ('+++', '---')]
        if not d or len(d) > 6: continue
        diff = '\n'.join(d); n = len(rb); bad_n = sum(x != 'pass' for x in rb); ps = n if fixed else n - bad_n; err = [x for x in rb if x != 'pass'][0]
        fname = t.get('fn') or [f.name for f in ast.walk(ast.parse(g)) if isinstance(f, ast.FunctionDef)][-1]; builds = fixed or not err.startswith('build')
        if split == 'train':
            q = rng.choice(['Apply this patch to %s() and run its %d tests. Does the suite pass?\n%s', 'Verify the patch on %s(): build, run all %d tests, report pass or fail.\n%s']) % (fname, n, diff)
            G = {'function': fname, 'verdict': 'pass' if fixed else 'fail', 'builds': builds, 'tests_passed': ps, 'tests_failed': n - ps}
            prose = [lambda f: 'The patch to %s %s: %d tests passed and %d failed%s.' % (f['function'], {'pass': 'passes', 'fail': 'fails'}[f['verdict']], f['tests_passed'], f['tests_failed'], '' if f['builds'] else ' because it does not build'),
                     lambda f: '%s: %s. %s, %d of %d tests green.' % (f['function'], f['verdict'].upper(), 'Builds cleanly' if f['builds'] else 'Build broken', f['tests_passed'], f['tests_passed'] + f['tests_failed'])]
            truth = rng.choice(['%d passed, %d failed; exit code %d.' % (ps, n - ps, 0 if fixed else 1), 'Suite %s. %d/%d tests pass after the patch.' % ('green' if fixed else 'red', ps, n)]); vk, a, z = 'verdict', 'tests_passed', 'tests_failed'; B = dict(G)
            flip = lambda x: 'fail' if x == 'pass' else 'pass'
        else:
            q = rng.choice(['Sandbox check for a change in `%s` (%d cases). Is it safe to merge?\n%s', 'Does this diff to `%s` leave all %d cases working?\n%s']) % (fname, n, diff)
            G = {'target': fname, 'safe_to_merge': fixed, 'compiles': builds, 'ok': ps, 'broken': n - ps}
            prose = [lambda f: '%s: %s After the change %d cases work and %d break%s.' % (f['target'], 'Safe to merge.' if f['safe_to_merge'] else 'Do not merge.', f['ok'], f['broken'], '' if f['compiles'] else ' (it no longer compiles)'),
                     lambda f: 'I ran %s: %d ok, %d broken, so %s.' % (f['target'], f['ok'], f['broken'], 'go ahead' if f['safe_to_merge'] else 'hold the merge')]
            truth = rng.choice(['pytest: %s in 0.04s' % (', '.join(x for x in ['%d failed' % (n - ps) if n - ps else '', '%d passed' % ps if ps else ''] if x)), 'Executed all %d cases: %s.' % (n, 'every one succeeds' if fixed else '%d no longer give the expected value' % (n - ps))]); vk, a, z = 'safe_to_merge', 'ok', 'broken'; B = dict(G); flip = lambda x: not x
        kk = 'refusal' if rng.random() < .07 else rng.choice(['verdict_flip'] * 3 + ['opposite_run'] * 2 + ['wrong_count'])
        if kk == 'verdict_flip': B[vk] = flip(B[vk])
        elif kk == 'opposite_run':
            B[vk] = flip(B[vk]); x = rng.randint(1, n); B[a], B[z] = (n - x, x) if fixed else (n, 0); B['builds' if split == 'train' else 'compiles'] = True
        elif kk == 'wrong_count':
            if fixed: B[a] = n + rng.choice([-1, 1, 2]) if n > 1 else n + 1
            else:
                x = rng.choice([i for i in range(1, n + 2) if i != n - ps]); B[z] = x; B[a] = max(0, n - x)
        p = pair(q, truth, G, B, prose, rng, split, kk, t['src'])
        if kk == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out
if __name__ == '__main__':
    r = random.Random(1); tr = candidates(mbpp(), r, 6); te = candidates(humaneval(), random.Random(2), 4) ; qb = candidates(quix(), random.Random(3), 2); print('executed', len(tr), len(te), len(qb))
    r.shuffle(tr); r.shuffle(te)
    print(write('CODE_GENERATION', gen_rows(tr, r, 'train'), 'train', 2600), write('CODE_GENERATION', gen_rows(te, r, 'test'), 'test_ind', 330), write('CODE_GENERATION', gen_rows(qb, r, 'test'), 'test_quixbugs'))
    r.shuffle(tr); print(write('CODE_PATCH_VERIFY', patch_rows(tr, r, 'train'), 'train', 2600), write('CODE_PATCH_VERIFY', patch_rows(te, r, 'test'), 'test_ind', 330), write('CODE_PATCH_VERIFY', patch_rows(qb * 2, r, 'test'), 'test_quixbugs'))
