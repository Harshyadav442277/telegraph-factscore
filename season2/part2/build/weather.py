"""WEATHER_FORECAST_VERIFY. Observations are real (NOAA daily records in vega-datasets, BSD-3): Seattle for training,
New York for the independent test. The forecast is drawn around the observation; the verdict is computed from the stated rule."""
import csv
from common import *
F = [r for r in csv.DictReader(open(SRC / 'vega-datasets/data/weather.csv'))]
def day(d): y, m, dd = d.split('-'); return '%d %s %s' % (int(dd), MONTHS[int(m) - 1], y)
def build(rng, n, split):
    rows = [r for r in F if (r['location'] == 'Seattle') == (split == 'train')]; out = []
    if split == 'train':
        prose = [lambda f: '%s. Observed %s was %s against a forecast of %s, an error of %s.' % ('The forecast verified' if f['verified'] else 'The forecast did not verify', f['variable'], f['observed'], f['forecast'], f['error']),
                 lambda f: 'Stations recorded %s for %s; the forecast said %s. Off by %s, so it %s.' % (f['observed'], f['variable'], f['forecast'], f['error'], 'verified' if f['verified'] else 'missed'),
                 lambda f: '%s: forecast %s, observed %s (%s).' % ('Verified' if f['verified'] else 'Not verified', f['forecast'], f['observed'], f['variable'])]
    else:
        prose = [lambda f: 'The call for %s was %s. What fell in the gauge or showed on the thermometer: %s, versus %s predicted (difference %s).' % (f['variable'], 'a hit' if f['hit'] else 'a bust', f['actual'], f['predicted'], f['miss_by']),
                 lambda f: '%s With %s predicted and %s measured, the gap is %s.' % ('That was a good forecast.' if f['hit'] else 'That forecast was wrong.', f['predicted'], f['actual'], f['miss_by'])]
    while len(out) < n:
        r = rng.choice(rows); var, unit, key, tols = rng.choice([('high temperature', '°C', 'temp_max', [1, 1.5, 2, 3]), ('low temperature', '°C', 'temp_min', [1, 1.5, 2, 3]), ('rainfall', 'mm', 'precipitation', [2, 3, 5]), ('average wind speed', 'm/s', 'wind', [1, 1.5, 2])])
        ob = float(r[key]); tol = rng.choice(tols)
        if var == 'rainfall' and ob == 0 and rng.random() < .7: continue
        want = rng.random() < .5; e = rng.uniform(0, tol * .85) if want else rng.uniform(tol * 1.25, tol * 3.5)
        fc = round(ob + rng.choice([-1, 1]) * e, 1)
        if key in ('precipitation', 'wind') and fc < 0: fc = round(ob + e, 1)
        err = round(abs(fc - ob), 1); ok = err <= tol; u = lambda x: '%.1f %s' % (x, unit)
        if abs(err - tol) < .11: continue
        city = r['location']
        if split == 'train':
            q = rng.choice(["The forecast for %s on %s called for a %s of %s. Did it verify within %s %s of what stations recorded?", "Verify this forecast: %s, %s, %s %s. Count it as verified if the error is at most %s %s."]) % (city, day(r['date']), var, u(fc), tol, unit)
            g = {'verified': ok, 'variable': var, 'observed': u(ob), 'forecast': u(fc), 'error': u(err)}; vk, ok_, fk, ek = 'verified', 'observed', 'forecast', 'error'
            ev = 'Observed %s in %s on %s: %s.' % (var, city, day(r['date']), u(ob)); truth = ev if rng.random() < .45 else ev + ' Forecast %s, error %s, %s the %s %s tolerance: %s.' % (u(fc), u(err), 'within' if ok else 'outside', tol, unit, 'verified' if ok else 'not verified')
        else:
            q = rng.choice(['On %s, %s was told to expect %s of %s. Hit or bust, allowing %s %s either way?', '%s, %s: predicted %s %s. Was that right to within %s %s?']) % (r['date'], city, *((u(fc), var) if True else ()), tol, unit)
            g = {'hit': ok, 'variable': var, 'actual': u(ob), 'predicted': u(fc), 'miss_by': u(err)}; vk, ok_, fk, ek = 'hit', 'actual', 'predicted', 'miss_by'
            ev = 'NOAA daily summary, %s %s: %s %s.' % (city, r['date'], var, u(ob)); truth = ev if rng.random() < .5 else '%s The prediction of %s was %s.' % (ev, u(fc), 'a hit' if ok else 'a bust')
        k = 'refusal' if rng.random() < .07 else rng.choice(['verdict_flip'] * 3 + ['wrong_observation'] * 2 + ['swap']); b = dict(g)
        if k == 'verdict_flip': b[vk] = not ok
        elif k == 'wrong_observation':
            o2 = round(fc + rng.choice([-1, 1]) * (rng.uniform(tol * 1.3, tol * 3) if ok else rng.uniform(0, tol * .7)), 1)
            if key in ('precipitation', 'wind'): o2 = abs(o2)
            b[ok_] = u(o2); b[ek] = u(round(abs(o2 - fc), 1)); b[vk] = round(abs(o2 - fc), 1) <= tol
        elif k == 'swap': b[ok_], b[fk] = g[fk], g[ok_]
        p = pair(q, truth, g, b, prose, rng, split, k, city)
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out
if __name__ == '__main__':
    print(write('WEATHER_FORECAST_VERIFY', build(random.Random(1), 2600, 'train'), 'train'), write('WEATHER_FORECAST_VERIFY', build(random.Random(2), 430, 'test'), 'test_ind', 400))
