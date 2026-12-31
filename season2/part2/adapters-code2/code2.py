"""CODE_GENERATION rows at scale: documented functions from the Python standard library and installed packages, each against
one single-edit mutant of itself. Labels come from the edit, not from running the code, so a few mutants may be equivalent.
    python code2.py <site-packages> <out dir>     writes mut_train.jsonl (14000) and mut_test.jsonl (400, packages not used in training)"""
import ast, copy, json, random, sys, sysconfig, warnings
from pathlib import Path

warnings.filterwarnings('ignore')
HELD = {'transformers', 'huggingface_hub', 'rich'}
CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mod, ast.Mod: ast.FloorDiv, ast.Div: ast.Mult, ast.BitAnd: ast.BitOr, ast.BitOr: ast.BitAnd}
CALLS = {'min': 'max', 'max': 'min', 'any': 'all', 'all': 'any', 'sum': 'len', 'len': 'sum', 'sorted': 'list', 'reversed': 'sorted', 'int': 'round', 'round': 'int', 'abs': 'int'}
ATTRS = {'append': 'extend', 'startswith': 'endswith', 'endswith': 'startswith', 'lower': 'upper', 'upper': 'lower', 'keys': 'values', 'values': 'keys',
         'lstrip': 'rstrip', 'rstrip': 'lstrip', 'split': 'rsplit', 'find': 'rfind', 'add': 'discard', 'popleft': 'pop', 'floor': 'ceil', 'ceil': 'floor'}


def sites(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare) and type(n.ops[0]) in CMP: out.append(('cmp', n))
        elif isinstance(n, (ast.BinOp, ast.AugAssign)) and type(n.op) in BIN and not (isinstance(n, ast.BinOp) and isinstance(n.left, ast.Constant) and isinstance(n.left.value, str)): out.append(('bin', n))
        elif isinstance(n, ast.Constant) and type(n.value) is int and abs(n.value) < 1000: out.append(('const', n))
        elif isinstance(n, ast.Constant) and type(n.value) is bool: out.append(('flag', n))
        elif isinstance(n, ast.BoolOp): out.append(('bool', n))
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not): out.append(('unnot', n))
        elif isinstance(n, ast.If): out.append(('neg', n))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CALLS: out.append(('call', n))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ATTRS: out.append(('attr', n))
        if isinstance(n, ast.Call) and len(n.args) >= 2 and not any(isinstance(a, ast.Starred) for a in n.args) and ast.dump(n.args[0]) != ast.dump(n.args[1]): out.append(('args', n))
        for field in ('body', 'orelse'):
            body = getattr(n, field, None)
            if isinstance(body, list) and len(body) > 1:
                for i, s in enumerate(body):
                    if isinstance(s, (ast.Assign, ast.AugAssign, ast.Expr, ast.If, ast.Continue, ast.Break)): out.append(('drop', (body, i)))
    return out


def mutate(fn, rng):
    """One edit on a copy of the function; returns (code, kind) or None."""
    tree = copy.deepcopy(fn); s = sites(tree)
    if not s: return None
    kinds = sorted({k for k, _ in s}); kind = rng.choice(kinds); n = rng.choice([x for k, x in s if k == kind])
    if kind == 'cmp': n.ops[0] = CMP[type(n.ops[0])]()
    elif kind == 'bin': n.op = BIN[type(n.op)]()
    elif kind == 'const': n.value = n.value + 1 if n.value <= 0 or rng.random() < 0.6 else n.value - 1
    elif kind == 'flag': n.value = not n.value
    elif kind == 'bool': n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
    elif kind == 'unnot': n.op = ast.UAdd(); n.operand = ast.Call(ast.Name('bool'), [n.operand], [])
    elif kind == 'neg': n.test = ast.UnaryOp(ast.Not(), n.test)
    elif kind == 'call': n.func.id = CALLS[n.func.id]
    elif kind == 'attr': n.func.attr = ATTRS[n.func.attr]
    elif kind == 'args': n.args[0], n.args[1] = n.args[1], n.args[0]
    else: del n[0][n[1]]
    if kind == 'unnot':
        code = ast.unparse(ast.fix_missing_locations(tree)).replace('+bool(', 'bool(')
    else:
        code = ast.unparse(ast.fix_missing_locations(tree))
    return code, kind


def functions(path):
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    except Exception:
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or node.name.startswith('__') or 'test' in node.name: continue
        doc = ast.get_docstring(node)
        if not doc or len(doc) < 20 or not doc.isascii(): continue
        fn = copy.deepcopy(node); fn.body = fn.body[1:]; fn.decorator_list = []
        if not fn.body or not any(isinstance(x, (ast.Return, ast.Yield, ast.Assign, ast.If, ast.For, ast.While)) for x in ast.walk(fn)): continue
        code = ast.unparse(fn)
        if 3 <= code.count('\n') + 1 <= 26 and len(code) < 1100: yield fn, doc, code


def sources(site):
    std = Path(sysconfig.get_paths()['stdlib'])
    train = [p for p in std.rglob('*.py') if 'site-packages' not in p.parts and 'test' not in p.parts and 'idlelib' not in p.parts]
    held = []
    for p in Path(site).rglob('*.py'):
        top = p.relative_to(site).parts[0]
        if 'tests' in p.parts or 'test' in p.parts: continue
        (held if top in HELD else train).append(p)
    return train, held


def row(fn, doc, code, rng, pool):
    para = ' '.join(doc.split('\n\n')[0].split()); first = para.split('. ')[0].rstrip('.')
    sig = f'def {fn.name}({ast.unparse(fn.args)}):'
    task = rng.choice([f'Implement this Python 3.11 utility with the specified interface: {sig} {" ".join(doc.split())[:300]}',
                       f'Write a Python function {fn.name}({ast.unparse(fn.args)}). {para[:300]}',
                       f'Python: {first}. Name it {fn.name}.',
                       f'I need {sig} - {para[:250]}'])
    how = rng.choices(['code', 'desc', 'short', 'none'], [30, 30, 25, 15])[0]
    truth = {'code': f'A correct solution: {code}', 'desc': f'{para[:450]}', 'short': f'{first[:120]}.', 'none': ''}[how]
    if rng.random() < 0.08:
        bad, kind = rng.choice(pool), 'other_function'
    else:
        m = mutate(fn, rng)
        if not m: return None
        bad, kind = m
    if bad == code: return None
    wrap = rng.choice([lambda c: c, lambda c: c, lambda c: f'```python\n{c}\n```', lambda c: f'```python\n{c}\n``` (comments and docstring removed)', lambda c: f'Here is the function:\n{c}'])
    return {'prompt': task, 'truth': truth, 'chosen': wrap(code), 'rejected': wrap(bad), 'kind': f'{how}_{kind}'}


def build(files, n, rng, per):
    rng.shuffle(files); found, seen = [], set()
    for p in files:
        for fn, doc, code in functions(p):
            if code not in seen:
                seen.add(code); found.append((fn, doc, code))
        if len(found) >= n * 1.5: break
    pool = [c for _, _, c in found]; rows = []
    for _ in range(per):
        for fn, doc, code in found:
            if len(rows) >= n: return rows, len(found)
            x = row(fn, doc, code, rng, pool)
            if x: rows.append(x)
    return rows, len(found)


if __name__ == '__main__':
    site, out = sys.argv[1], sys.argv[2]
    train, held = sources(site)
    for name, files, n, seed, per in (('mut_train', train, 14000, 61, 3), ('mut_test', held, 400, 83, 1)):
        rows, k = build(files, n, random.Random(seed), per)
        with open(f'{out}/{name}.jsonl', 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows))
        print(name, len(rows), 'from', k, 'functions')
