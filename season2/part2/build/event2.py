"""EVENT_OUTCOME_RESOLUTION. Train: international football results (martj42, CC0). Test: Formula 1 (f1db, CC BY 4.0)
and US county presidential results (tonmcg, MIT). A resolver must read who won from the evidence and settle the question."""
import csv, glob
from common import *

def dstr(d, rng):
    y, m, dd = d.split('-'); return rng.choice([d, '%d %s %s' % (int(dd), MONTHS[int(m) - 1], y)])

def football(rng, n, margins=False):
    rows = [r for r in csv.DictReader(open(SRC / 'international_results/results.csv', encoding='utf-8')) if r['home_score'].isdigit() and r['date'] > '1960']
    prose = [lambda f: '%s. The match finished %s, so the winner was %s.' % ('Yes' if f['outcome'] == 'YES' else 'No', f['final_score'], f['winner']),
             lambda f: 'Resolves %s: final score %s (winner: %s, %s).' % (f['outcome'], f['final_score'], f['winner'], f['date']),
             lambda f: 'The final score on %s was %s. Winner: %s. The question therefore settles %s.' % (f['date'], f['final_score'], f['winner'], f['outcome'])]
    out = []
    for r in rng.sample(rows, n):
        h, a, hs, as_ = r['home_team'], r['away_team'], int(r['home_score']), int(r['away_score'])
        win = h if hs > as_ else a if as_ > hs else 'draw'; d = dstr(r['date'], rng); t = r['tournament']
        q = rng.choice(['beat', 'beat', 'draw', 'over', 'fail', 'margin', 'margin', 'margin'] if margins else ['beat', 'beat', 'draw', 'over', 'fail'])
        side, other = rng.choice([(h, a), (a, h)])
        if q == 'beat': text = rng.choice(['Did %s beat %s in the %s match on %s?', 'Resolve this market: %s defeats %s (%s, %s).']) % (side, other, t, d); yes = win == side
        elif q == 'draw': text = 'Did the %s match between %s and %s on %s end in a draw?' % (t, h, a, d); yes = win == 'draw'
        elif q == 'over':
            line = rng.choice([1.5, 2.5, 3.5]); text = 'Were there more than %s total goals in %s vs %s (%s, %s)?' % (line, h, a, t, d); yes = hs + as_ > line
        elif q == 'margin':
            g_ = rng.choice([1, 1, 2, 3]); text = rng.choice(['Was the winning margin in %s vs %s (%s, %s) larger than %d goal%s?', 'Did %s vs %s (%s, %s) finish with the sides more than %d goal%s apart?']) % (h, a, t, d, g_, 's' if g_ > 1 else ''); yes = abs(hs - as_) > g_
        else: text = 'Did %s avoid defeat against %s in the %s on %s?' % (side, other, t, d); yes = win in (side, 'draw')
        score = '%s %d-%d %s' % (h, hs, as_, a)
        good = {'outcome': 'YES' if yes else 'NO', 'final_score': score, 'winner': win, 'date': r['date']}
        roll = rng.random()
        ev = '%s, %s, played in %s, %s.' % (score, t, r['city'], r['country'])
        truth = ev if roll < .4 else '%s Resolves %s.' % (ev, good['outcome']) if roll < .8 else '%s. %s' % ('Yes' if yes else 'No', 'Winner: %s.' % win)
        k = 'refusal' if rng.random() < .07 else rng.choice(['verdict_flip'] * 3 + ['score_swap', 'wrong_score', 'wrong_match'])
        bad = dict(good)
        if k == 'verdict_flip': bad['outcome'] = 'NO' if yes else 'YES'
        elif k == 'score_swap':
            if hs == as_: k = 'wrong_score'
            else: bad['final_score'] = '%s %d-%d %s' % (h, as_, hs, a); bad['winner'] = a if win == h else h; bad['outcome'] = 'NO' if yes else 'YES'
        if k == 'wrong_score':
            nh = hs + rng.choice([1, 2]); bad['final_score'] = '%s %d-%d %s' % (h, nh, as_, a); bad['winner'] = h if nh > as_ else a if as_ > nh else 'draw'
        if k == 'wrong_match':
            o = rng.choice(rows); bad = {'outcome': rng.choice(['YES', 'NO']), 'final_score': '%s %s-%s %s' % (o['home_team'], o['home_score'], o['away_score'], o['away_team']), 'winner': o['home_team'], 'date': o['date']}
        p = pair(text, truth, good, bad, prose, rng, 'train', k, 'football')
        if k == 'refusal': p['rejected'] = refusal(rng, 'train', p['prompt'])
        out.append(p)
    return out

def elections(rng, n, year=2020):
    f = [x for x in glob.glob(str(SRC / ('US_County*/%d*County*.csv' % year)))][0]; rows = list(csv.DictReader(open(f, encoding='utf-8')))
    prose = [lambda f: 'It settles %s. %s carried the county with %s of the vote to %s.' % (f['settles'], f['carried_by'], f['winner_share'], f['runner_up_share']),
             lambda f: 'Going by the certified count, %s won here (%s against %s), which makes the answer %s.' % (f['carried_by'], f['winner_share'], f['runner_up_share'], f['settles'].lower())]
    out = []
    for r in rng.sample(rows, n):
        g, d = float(r['per_gop']), float(r['per_dem']); c = r['county_name'] + ', ' + r['state_name']
        T, B = 'Donald Trump', 'Joe Biden' if year == 2020 else 'Kamala Harris'; w, l = (T, B) if g > d else (B, T); ws, ls = max(g, d), min(g, d)
        side = rng.choice([T, B]); q = rng.choice(['carry', 'margin'])
        if q == 'carry': text = rng.choice(['For settlement: did %s win %s in the ' + str(year) + ' US presidential election?', 'Contract: "%s carries %s, Nov ' + str(year) + ' general". What did it settle at?']) % (side, c); yes = side == w
        else:
            m = rng.choice([10, 20, 30]); text = 'Was the %d presidential margin in %s wider than %d points?' % (year, c, m); yes = (ws - ls) * 100 > m
            if abs((ws - ls) * 100 - m) < 1: continue
        pc = lambda x: '%.1f%%' % (x * 100)
        good = {'settles': 'Yes' if yes else 'No', 'carried_by': w, 'winner_share': pc(ws), 'runner_up_share': pc(ls)}
        truth = rng.choice(['%s %s, %s %s in %s.' % (w, pc(ws), l, pc(ls), c), 'Settles %s. Certified result for %s: %s %s, %s %s.' % (good['settles'], c, w, pc(ws), l, pc(ls))])
        k = 'refusal' if rng.random() < .07 else rng.choice(['verdict_flip'] * 3 + ['score_swap', 'wrong_score']); bad = dict(good)
        if k == 'verdict_flip': bad['settles'] = 'No' if yes else 'Yes'
        elif k == 'score_swap': bad['carried_by'] = l; bad['settles'] = ('No' if yes else 'Yes') if q == 'carry' else bad['settles']
        elif k == 'wrong_score':
            e = rng.choice([.07, .11, .15]); bad['winner_share'] = pc(min(.98, ws + e)); bad['runner_up_share'] = pc(max(.01, ls - e))
        p = pair(text, truth, good, bad, prose, rng, 'test', k, 'elections')
        if k == 'refusal': p['rejected'] = refusal(rng, 'test', p['prompt'])
        out.append(p)
    return out

if __name__ == '__main__':
    import json
    from pathlib import Path
    r = football(random.Random(21), 2600, margins=True); print(write('EVENT_OUTCOME_RESOLUTION', r, 'spec2'), write('EVENT_OUTCOME_RESOLUTION', elections(random.Random(22), 440, 2024), 'fresh_ind', 300))
