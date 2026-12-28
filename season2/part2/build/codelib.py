"""Execution-checked code variants: behaviour-preserving rewrites (must pass) and single-site mutants (must fail)."""
import ast, builtins, copy, random, subprocess, sys, tempfile, os, json
class Rename(ast.NodeTransformer):
    def __init__(s, m): s.m = m
    def visit_Name(s, n): n.id = s.m.get(n.id, n.id); return n
    def visit_arg(s, n): n.arg = s.m.get(n.arg, n.arg); return n
POOL = 'items values data result total acc idx pos left right count cur prev nums seq text chars out buf left_i right_i size width key entry limit seen best start stop node val first second'.split()
def rename(src, rng):
    t = ast.parse(src); names = set()
    for f in ast.walk(t):
        if isinstance(f, ast.FunctionDef): names |= {a.arg for a in f.args.args}
        if isinstance(f, ast.Name) and isinstance(f.ctx, ast.Store): names.add(f.id)
    fn = {f.name for f in ast.walk(t) if isinstance(f, (ast.FunctionDef, ast.ClassDef))}; allids = {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
    names = [n for n in names if n not in fn and not hasattr(builtins, n)]
    pool = [p for p in POOL if p not in allids and p not in names]; rng.shuffle(pool)
    m = {n: pool[i] for i, n in enumerate(sorted(names)) if i < len(pool) and rng.random() < .8}
    return ast.unparse(Rename(m).visit(t))
def sites(t):
    out = []
    for n in ast.walk(t):
        if isinstance(n, ast.Compare) and type(n.ops[0]) in SWAP: out.append(('cmp', n))
        elif isinstance(n, ast.BinOp) and type(n.op) in BIN: out.append(('bin', n))
        elif isinstance(n, ast.Constant) and type(n.value) is int and abs(n.value) < 1000: out.append(('const', n))
        elif isinstance(n, ast.BoolOp): out.append(('bool', n))
        elif isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and type(n.value.value) is bool: out.append(('ret', n))
        elif isinstance(n, ast.If) and not n.orelse: out.append(('neg', n))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CALL: out.append(('call', n))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'range': out.append(('range', n))
    return out
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In}
BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mod, ast.Mod: ast.FloorDiv, ast.Div: ast.Mult}
CALL = {'max': 'min', 'min': 'max', 'any': 'all', 'all': 'any', 'sorted': 'list', 'sum': 'max'}
def mutate(src, rng):
    t = ast.parse(src); s = sites(t)
    if not s: return None
    k, n = rng.choice(s)
    if k == 'cmp': n.ops[0] = SWAP[type(n.ops[0])]()
    elif k == 'bin': n.op = BIN[type(n.op)]()
    elif k == 'const': n.value = n.value + rng.choice([-1, 1])
    elif k == 'bool': n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
    elif k == 'ret': n.value.value = not n.value.value
    elif k == 'neg': n.test = ast.UnaryOp(ast.Not(), n.test)
    elif k == 'call': n.func.id = CALL[n.func.id]
    elif k == 'range':
        a = n.args[-1] if len(n.args) < 3 else n.args[1]; new = ast.BinOp(a, rng.choice([ast.Sub(), ast.Add()]), ast.Constant(1)); n.args[1 if len(n.args) == 3 else -1] = new
    return ast.unparse(ast.fix_missing_locations(t)), k
RUN = '''
import sys, json, signal, resource
resource.setrlimit(resource.RLIMIT_AS, (2<<30, 2<<30))
jobs = json.load(open(sys.argv[1])); res = []
def boom(*a): raise TimeoutError()
signal.signal(signal.SIGALRM, boom); import io, contextlib
for code, tests in jobs:
    r = []
    ns = {}
    try:
        signal.setitimer(signal.ITIMER_REAL, 1.0)
        with contextlib.redirect_stdout(io.StringIO()): exec(code, ns)
        signal.setitimer(signal.ITIMER_REAL, 0)
    except BaseException as e: signal.setitimer(signal.ITIMER_REAL, 0); res.append(['build:' + type(e).__name__] * len(tests)); continue
    for t in tests:
        try:
            signal.setitimer(signal.ITIMER_REAL, 1.0)
            with contextlib.redirect_stdout(io.StringIO()): exec(t, ns)
            signal.setitimer(signal.ITIMER_REAL, 0); r.append('pass')
        except AssertionError: signal.setitimer(signal.ITIMER_REAL, 0); r.append('fail')
        except BaseException as e: signal.setitimer(signal.ITIMER_REAL, 0); r.append('error:' + type(e).__name__)
    res.append(r)
json.dump(res, open(sys.argv[2], 'w'))
'''
def run(jobs):
    """Run each (code, [tests]) in one child process with per-test timeouts and a memory cap."""
    out = []
    for i in range(0, len(jobs), 150):
        d = tempfile.mkdtemp(); open(d + '/r.py', 'w').write(RUN); json.dump(jobs[i:i + 150], open(d + '/i.json', 'w'))
        p = subprocess.run([sys.executable, '-I', d + '/r.py', d + '/i.json', d + '/o.json'], cwd=d, capture_output=True, timeout=600)
        out += json.load(open(d + '/o.json')) if os.path.exists(d + '/o.json') else [None] * len(jobs[i:i + 150])
    return out
