"""TEXT_SUMMARIZATION rows with references: a good summary against the same summary with one fact changed, or against
another document's summary. Sources are the summaries of the earlier run's own training and held-out rows; news items,
science passages and vague requests are invented here.
    python ts2.py <data/TEXT_SUMMARIZATION> <out dir>    writes ts_train.jsonl (7000) and ts_test.jsonl (400, held-out documents)"""
import json, random, re, sys

PLACES = ['California', 'Texas', 'Ohio', 'Oregon', 'Georgia', 'Nevada', 'Alabama', 'Arizona', 'Virginia', 'Colorado', 'Mississippi', 'Montana', 'Hawaii', 'Maine']
SWAPS = [('requires', 'prohibits'), ('authorizes', 'bars'), ('allows', 'forbids'), ('increases', 'decreases'), ('increase', 'reduction'), ('expands', 'restricts'),
         ('establishes', 'abolishes'), ('extends', 'ends'), ('excludes', 'includes'), ('eliminates', 'creates'), ('including', 'excluding'), ('before', 'after'),
         ('more than', 'less than'), ('at least', 'at most'), ('donation', 'condemnation'), ('oxygen', 'nitrogen'), ('carbon dioxide', 'oxygen'), ('rose', 'fell'),
         ('approved', 'rejected'), ('launch', 'recovery'), ('higher', 'lower'), ('annual', 'quarterly'), ('Senate', 'House'), ('domestic', 'foreign')]
MONTHS = 'January February March April May June July August September October November December'.split()
COMPANIES = ['Vantor Dynamics', 'Bluefin Orbital', 'Keelson Labs', 'Harrow Aerospace', 'Quillon Systems', 'Starling Works', 'Marrow Photonics', 'Tessel Robotics']
CITIES = [('Houston', 'Texas'), ('Livermore', 'California'), ('Tucson', 'Arizona'), ('Dayton', 'Ohio'), ('Bend', 'Oregon'), ('Boulder', 'Colorado'), ('Hampton', 'Virginia'), ('Huntsville', 'Alabama')]
WORK = ['capability studies on lunar relay communications', 'design work on a cargo lander', 'tests of optical navigation hardware', 'a study of in-orbit refuelling',
        'development of dust-tolerant solar arrays', 'flight trials of a new heat shield']
SCIENCE = [('Photosynthesis', 'Plants take in carbon dioxide and water, use the energy of sunlight caught by chlorophyll, and make sugar while releasing oxygen.'),
           ('The water cycle', 'The sun warms water so that it evaporates, the vapour cools and condenses into clouds, and it falls back as rain or snow.'),
           ('Digestion', 'The stomach breaks food down with acid, and the small intestine absorbs most of the nutrients into the blood.'),
           ('Breathing', 'The lungs take in oxygen from the air and pass it to the blood, and they release carbon dioxide when we breathe out.'),
           ('Tides', 'The pull of the Moon, and to a smaller degree the Sun, raises and lowers the level of the sea about twice a day.'),
           ('A vaccine', 'A vaccine shows the immune system a harmless part of a germ so that the body can make antibodies before a real infection.'),
           ('A volcano', 'Melted rock rises from deep underground, gas pressure builds, and the volcano erupts lava and ash at the surface.')]
FLIP = [('carbon dioxide', 'oxygen'), ('oxygen', 'nitrogen'), ('evaporates', 'freezes'), ('condenses', 'burns'), ('small intestine', 'large intestine'), ('Moon', 'Mars'),
        ('antibodies', 'insulin'), ('harmless', 'live and active'), ('twice', 'six times'), ('underground', 'in the clouds'), ('acid', 'oil'), ('sunlight', 'moonlight')]
TOPICS = {
    'climate report': ('urges fast cuts to carbon emissions and describes the damage that rising temperatures do to ecosystems and health', 'Warming is rapid and widespread and human activity is its main cause.'),
    'health study': ('finds that regular sleep and exercise lower the risk of several long-term illnesses', 'Sleep and activity were linked to lower rates of chronic disease.'),
    'budget proposal': ('raises spending on roads and schools and pays for it with new fees', 'The plan increases infrastructure and education spending, funded by fees.'),
    'security briefing': ('warns of more phishing attacks and asks staff to use two-step sign-in', 'Phishing is rising and two-factor authentication is advised.'),
    'energy conference': ('centred on expanding solar and wind power and on better storage', 'Delegates discussed renewables growth and storage.'),
    'novel': ('follows a young woman who returns home and repairs her family ties', 'It is a story about home, family and forgiveness.'),
    'quarterly meeting': ('reviewed sales results and agreed to delay the product launch', 'Sales were reviewed and the launch was moved back.'),
    'museum exhibition': ('traces how printing changed the way people learned and argued', 'The show is about printing and the spread of ideas.'),
}


def corrupt(text, r):
    """One changed fact, or None."""
    options = []
    for a, b in SWAPS:
        for x, y in ((a, b), (b, a)):
            if re.search(rf'\b{x}\b', text): options.append(('word', x, y))
    options += [('place', p, r.choice([q for q in PLACES if q != p])) for p in PLACES if re.search(rf'\b{p}\b', text)] * 3
    options += [('month', m, r.choice([q for q in MONTHS if q != m])) for m in MONTHS if re.search(rf'\b{m}\b', text)]
    nums = re.findall(r'(?<![\w.])\$?\d[\d,]*(?:\.\d+)?', text)
    options += [('number', n, None) for n in nums] * 2
    if not options: return None
    kind, x, y = r.choice(options)
    if kind == 'number':
        d = x.lstrip('$').replace(',', '')
        v = float(d)
        if 1900 <= v <= 2100 and '.' not in d and len(d) == 4: new = str(int(v) + r.choice([-3, -2, -1, 1, 2, 4]))
        else:
            w = v * r.choice([0.5, 0.6, 1.5, 2, 3, 10]) if v > 3 else v + r.randint(1, 4)
            new = f'{int(round(w)):,}' if ',' in x or w >= 10000 else (str(int(round(w))) if '.' not in d else f'{w:.1f}')
        y = ('$' if x.startswith('$') else '') + new
        if y == x: return None
        return re.sub(rf'(?<![\w.]){re.escape(x)}(?![\d])', y, text, count=1), 'number'
    return re.sub(rf'\b{x}\b', y, text, count=1), kind


def act_name(prompt):
    m = re.search(r'may be cited as the (.{4,90}?(?:Act|Resolution)(?: of \d{4})?)', prompt)
    return m.group(1).strip('“”"\' ') if m else None


def reference(prompt, good, r):
    """A second wording of the good summary."""
    name = act_name(prompt)
    m = re.match(r'This (bill|concurrent resolution|joint resolution|resolution) (.*)', good, re.S)
    if m:
        head = f'The {name}' if name else f'The {m.group(1)}'
        return f'{head} (H.R. {r.randint(10, 9800)}) {m.group(2)}'
    parts = [p.strip('- ').strip() for p in re.split(r'(?<=[.!?])\s+|\n', good) if len(p.strip('- ').strip()) > 12 and not p.endswith(':')]
    if not parts: return good
    if len(parts) > 2: parts = parts[:1] + r.sample(parts[1:], len(parts) - 1)
    return r.choice(['', 'Key points: ', 'In short: ']) + ' '.join(parts)


def doc_row(row, pool, r):
    good, prompt = row['chosen'], row['prompt']
    if r.random() < 0.25:
        bad, kind = r.choice(pool), 'other_document'
    else:
        c = corrupt(good, r)
        if not c: return None
        bad, kind = c
    has = r.random() < 0.72
    return {'prompt': prompt, 'truth': reference(prompt, good, r) if has else '', 'chosen': good, 'rejected': bad, 'kind': f'doc_{"ref" if has else "none"}_{kind}'}


def news_row(r):
    (c1, s1), (c2, s2) = r.sample(CITIES, 2); a, b = r.sample(COMPANIES, 2); work = r.choice(WORK)
    year, month, day = r.choice([2024, 2025, 2026]), r.choice(MONTHS), r.randint(1, 28)
    prompt = (r.choice(['Give a concise two-sentence factual overview of the supplied NASA excerpt for a non-specialist reader.', 'Prepare a two-sentence executive summary of this news excerpt for a science briefing.', 'Summarise this announcement briefly.'])
              + f' NASA source excerpt (published {month} {day}, {year}): NASA has selected {a} of {c1}, {s1}, and {b} of {c2}, {s2}, to perform {work}, with the goal of advancing space exploration.')
    good = f'NASA has selected {a} of {c1}, {s1}, and {b} of {c2}, {s2}, to perform {work}. The aim is to advance space exploration.'
    kind = r.choice(['place', 'place', 'company', 'work', 'verb'])
    if kind == 'place': bad = good.replace(s1 if r.random() < 0.5 else s2, r.choice([p for p in PLACES if p not in (s1, s2)]), 1)
    elif kind == 'company': bad = good.replace(a, r.choice([x for x in COMPANIES if x not in (a, b)]))
    elif kind == 'work': bad = good.replace(work, r.choice([w for w in WORK if w != work]))
    else: bad = good.replace('has selected', 'has dropped')
    ref = r.choice([f'NASA is partnering with {a} and {b} on {work} to advance space exploration.', ''])
    return {'prompt': prompt, 'truth': ref, 'chosen': good, 'rejected': bad, 'kind': f'news_{kind}'}


def science_row(r):
    name, text = r.choice(SCIENCE)
    prompt = r.choice([f'Summarise this for a 12-year-old in three sentences. {name}: {text}', f'Explain this simply and briefly. {name}. {text}', f'Give a short plain-language summary. {text}'])
    good = r.choice([text, f'Here is the simple version. {text}', f'{name} in short: {text[0].lower() + text[1:]}'])
    present = [(a, b) for a, b in FLIP if a in good]
    a, b = r.choice(present) if present else ('the', 'no')
    bad = good.replace(a, b, 1)
    ref = r.choice([f'In simple words: {text}', text, ''])
    return {'prompt': prompt, 'truth': ref, 'chosen': good, 'rejected': bad, 'kind': 'science'}


def vague_row(r):
    topic, other = r.sample(list(TOPICS), 2)
    gist, ref = TOPICS[topic]
    prompt = r.choice([f'Can you summarize the key points from the recent {topic}?', f'What is the gist of the {topic} I was just looking at?', f'Give me the main takeaways of the {topic}.'])
    good = f'The {topic} {gist}.'
    bad = r.choice([f'The {topic} {TOPICS[other][0]}.', f'The {topic} is mostly about leisure activities and travel options, with little discussion of the matter.', f'The {other} {TOPICS[other][0]}.'])
    truth = r.choice([ref, f'I need to know which {topic} you mean. Please share the title or the text and I will summarise it.', ''])
    return {'prompt': prompt, 'truth': truth, 'chosen': good, 'rejected': bad, 'kind': 'vague'}


def build(rows, n, seed, shares):
    r = random.Random(seed); pool = [x['chosen'] for x in rows]; out = []; seen = set()
    while len(out) < n:
        which = r.choices(['doc', 'news', 'science', 'vague'], shares)[0]
        x = doc_row(r.choice(rows), pool, r) if which == 'doc' else {'news': news_row, 'science': science_row, 'vague': vague_row}[which](r)
        if not x or x['chosen'] == x['rejected'] or (x['prompt'], x['rejected']) in seen: continue
        seen.add((x['prompt'], x['rejected'])); out.append(x)
    return out


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    load = lambda p: [json.loads(x) for x in open(p, encoding='utf-8')]
    train = load(f'{src}/train.jsonl'); held = load(f'{src}/heldout_ts_v2_test.jsonl') + load(f'{src}/heldout_ts_v2_bills_test.jsonl')
    for name, rows, n, seed, shares in (('ts_train', train, 7000, 91, [74, 10, 7, 9]), ('ts_test', held, 400, 131, [100, 0, 0, 0])):
        with open(f'{out}/{name}.jsonl', 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in build(rows, n, seed, shares)))
        print(name, n)
