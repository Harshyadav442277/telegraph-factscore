"""SLA_COMPLIANCE rows of the status-page kind: uptime or resolution time worked out from listed incidents. Own names, wording and numbers.
    python sla2.py <out dir>        writes status_train.jsonl (4000) and status_test.jsonl (400, other wordings and names)"""
import calendar, json, random, sys
from datetime import datetime, timedelta

MONTHS = 'January February March April May June July August September October November December'.split()
NAMES = {'train': 'Harbor Queue,Lumen Mail,Cobalt CI,Juniper DB,Saffron CDN,Tidewater Auth,Orchid Search,Basalt Object Store,Kestrel DNS,Marigold Payments,Quartz Logs,Fennel Chat,Alder Build,Nimbus Cache,Pewter API'.split(','),
         'test': 'Sorrel Sync,Vireo Media,Graphite Edge,Laurel Forms,Osprey Metrics,Tamarind Mail Relay,Cinder Jobs,Willow Sign-in'.split(',')}
INCIDENT = ['Elevated error rates', 'API requests timing out', 'Delayed job processing', 'Login failures for some users', 'Degraded performance in one region',
            'Webhook delivery delays', 'Dashboard unavailable', 'Increased latency', 'Failed uploads', 'Scheduled database upgrade']
OTHER = ['Marketing site', 'Help centre', 'Beta console', 'Billing portal', 'Docs search']


def stamp(t):
    return t.strftime('%Y-%m-%dT%H:%M:%SZ')


def trunc(x, n=3):
    return int(x * 10 ** n + 1e-7) / 10 ** n


def pct(x):
    return f'{trunc(x):.3f}'.rstrip('0').rstrip('.')


def make_incidents(r, year, month, days):
    out, used = [], set()
    for _ in range(r.choice([1, 2, 2, 3, 3, 4])):
        d = r.choice([x for x in range(1, days + 1) if x not in used]); used.add(d)
        dur = r.choice([r.randint(3, 40), r.randint(20, 180), r.randint(60, 700)])
        impact = r.choice(['major', 'critical', 'major', 'minor', 'maintenance'])
        covered = r.random() > 0.2
        out.append({'name': r.choice(INCIDENT), 'start': datetime(year, month, d, r.randint(0, 11), r.randint(0, 59), r.randint(0, 59)),
                    'min': dur + r.randint(0, 59) / 60, 'impact': impact, 'covered': covered, 'part': None if covered else r.choice(OTHER)})
    return out


def counted(i):
    return i['covered'] and i['impact'] in ('major', 'critical')


def verdict_words(ok, style):
    return (['met', 'kept', 'compliant'] if ok else ['missed', 'not met', 'breached'])[style]


def uptime_row(r, split):
    test = split == 'test'
    name = r.choice(NAMES[split]); year, month = r.choice([2023, 2024, 2025, 2026]), r.randint(1, 12)
    days = calendar.monthrange(year, month)[1]; total = days * 1440
    target = r.choice([99.0, 99.5, 99.9, 99.9, 99.95, 99.99])
    when = f'{MONTHS[month - 1]} {year}'
    while True:
        inc = make_incidents(r, year, month, days)
        if r.random() < 0.3:
            for i in inc:
                if counted(i): i['impact'] = 'minor'
        good = [i for i in inc if counted(i)]; skip = [i for i in inc if not counted(i)]
        minutes = int(sum(i['min'] for i in good) + 0.5); up = 100 * (1 - minutes / total)
        ok = trunc(up) >= target
        kinds = ['flip', 'digits']
        if skip: kinds += ['extra', 'extra', 'extra']
        if good: kinds += ['drop', 'short']
        if minutes: kinds += ['month']
        kind = r.choice(kinds)
        w_min, w_total, w_list = minutes, total, good
        if kind == 'extra':
            add = r.sample(skip, r.randint(1, len(skip))); w_list = good + add; w_min = int(sum(i['min'] for i in w_list) + 0.5)
        elif kind == 'drop':
            w_list = good[:-1]; w_min = int(sum(i['min'] for i in w_list) + 0.5)
        elif kind == 'short':
            w_min = max(0, minutes - r.randint(5, max(6, minutes // 2 + 6)))
        elif kind == 'month':
            w_total = r.choice([x for x in (40320, 41760, 43200, 44640) if x != total])
        elif kind == 'digits':
            w_min = minutes + r.choice([-1, 1]) * r.randint(8, 90); w_min = abs(w_min)
        w_up = 100 * (1 - w_min / w_total); w_ok = trunc(w_up) >= target
        if kind == 'flip': w_ok = not ok
        if pct(w_up) != pct(up) or w_ok != ok: break

    def listing(items):
        if test: return ' '.join(f"{i['name']} began {i['start']:%d %b %H:%M}, lasted {i['min']:.0f} min, severity {i['impact']}{', component ' + i['part'] if i['part'] else ''}." for i in items)
        return '; '.join(f"\"{i['name']}{' (' + i['part'] + ')' if i['part'] else ''}\" ({i['start']:%Y-%m-%d}, {i['min']:.0f} min open, {i['impact']})" for i in items)

    shuffled = r.sample(inc, len(inc))
    if test:
        task = r.choice([
            f"Vendor check: {name} promises {target}% availability each calendar month. Only major and critical incidents on the service itself count. Status history for {when}: {listing(shuffled)} Did it deliver, and at what figure?",
            f"I need the {when} SLA result for {name} (target {target}%). Count major and critical outages of the service; ignore minor ones, maintenance and other components. History: {listing(shuffled)}",
        ])
    else:
        task = r.choice([
            f"Was the {target}% uptime commitment for {name} kept in {when}? The status page lists these incidents in the period: {listing(shuffled)}. State the measured uptime and whether it was met.",
            f"Our contract with {name} sets {target}% monthly uptime. Does {when} pass? The agreement counts critical and major incidents only and excludes minor, maintenance and other components. Status page entries: {listing(shuffled)}",
            f"Did {name} meet its {target}% monthly uptime SLA for {when}? Give uptime_pct, sla_target_pct, compliant and the period measured. Incidents listed: {listing(shuffled)}",
            f"For the reliability report: {name}, {when}, target {target}%. Critical and major incidents on the covered service count. Incidents: {listing(shuffled)}",
        ])
    period = f'{year}-{month:02d}'

    def as_json(u, c, m, items, long):
        body = {'service': name, 'uptime_pct': round(u, 4) if m else 100, 'sla_target_pct': target, 'compliant': c, 'period': f'{period} ({year}-{month:02d}-01 to {year}-{month:02d}-{days} UTC)' if long else period, 'outage_minutes': m}
        if long:
            body['incidents_counted'] = [f"{i['name']} ({i['start']:%Y-%m-%d}): {i['min']:.0f} min, {i['impact']}" for i in items]
            body['incidents_excluded'] = [f"{i['name']} ({i['start']:%Y-%m-%d}): {'not the covered service' if i['part'] else i['impact']}" for i in inc if i not in items]
        return json.dumps(body, separators=(',', ':'))

    def prose(u, c, m, tot, items, form):
        head = verdict_words(c, r.randrange(3))
        if form == 0: return f"{name} recorded {pct(u)}% uptime in {when}. That {'met' if c else 'missed'} the {target}% SLA. The count is {m:,} minutes of downtime across {tot:,} minutes in the month."
        if form == 1: return f"{'Yes' if c else 'No'}, it was {'met' if c else 'missed'}: {pct(u)}% against {target}%. Downtime {m} min, allowed {tot * (100 - target) / 100:.1f} min."
        if form == 2: return f"SLA {head} for {when}: uptime {pct(u)}% versus a {target}% commitment, with {m} counted minutes" + (f" from {len(items)} incident(s)." if items else " and no qualifying incident.")
        return f"{when}: {pct(u)}% measured, {target}% promised, so the commitment was {'met' if c else 'not met'}."

    long = r.random() < 0.5; form = r.randrange(4)
    if r.random() < 0.45:
        chosen, rejected = as_json(up, ok, minutes, good, long), as_json(w_up, w_ok, w_min, w_list, long)
    elif r.random() < 0.8:
        chosen, rejected = prose(up, ok, minutes, total, good, form), prose(w_up, w_ok, w_min, w_total, w_list, form)
    else:
        chosen, rejected = prose(up, ok, minutes, total, good, form), as_json(w_up, w_ok, w_min, w_list, long)
        if r.random() < 0.5: chosen, rejected = as_json(up, ok, minutes, good, long), prose(w_up, w_ok, w_min, w_total, w_list, form)
    how = r.choices(['prose', 'json', 'short', 'none', 'howto'], [38, 20, 16, 18, 8])[0]
    names = lambda items: '; '.join(f"{i['name']} [{i['impact']}] {stamp(i['start'])} ({i['min']:.1f} min)" for i in items) or 'none'
    if how == 'prose':
        truth = (f"{'Met' if ok else 'Missed'} the {target}% SLA. {name} in {when}: {minutes} minutes of downtime over {total:,} minutes in the month, {pct(up)}% uptime. "
                 f"Counted (critical and major): {names(good)}. Excluded: {names(skip)}.") if not test else (
                 f"Result {'pass' if ok else 'fail'}. Qualifying downtime {minutes} min of {total} gives {pct(up)}% against {target}%. Counted: {names(good)}. Left out: {names(skip)}.")
    elif how == 'json':
        truth = '```json\n' + json.dumps({'uptime_pct': round(up, 3) if minutes else 100, 'sla_target_pct': target, 'compliant': ok, 'period_measured': when}, indent=1) + '\n```'
    elif how == 'short':
        truth = f"{'Met' if ok else 'Missed'}: {pct(up)}% against the agreed {target}%." if not test else f"{pct(up)}% uptime, {'within' if ok else 'below'} the {target}% target."
    elif how == 'none':
        truth = ''
    else:
        truth = f"To determine whether {name} delivered on its {target}% commitment for {when}, compare the actual uptime in that month with the guaranteed figure. Check the provider's status page and add up the outage time."
        rejected = r.choice([f"{name} is a reliable provider and had only minor issues in {when}, so it almost certainly met its SLA.",
                             f"Most likely yes. Providers like {name} rarely fall below {target}%, though you should confirm with them.",
                             f"It is not possible to say for certain; {name} generally performs well and {when} was probably fine."])
        chosen = prose(up, ok, minutes, total, good, r.randrange(4))
    return {'prompt': task, 'truth': truth, 'chosen': chosen, 'rejected': rejected, 'kind': f'status_{how}_{kind}'}


def resolve_row(r, split):
    test = split == 'test'
    name = r.choice(NAMES[split]); year = r.choice([2024, 2025, 2026])
    crit, major = r.choice([(1, 4), (2, 4), (2, 8), (4, 8), (4, 24)])
    impact = r.choice(['critical', 'major']); limit = (crit if impact == 'critical' else major) * 60
    start = datetime(year, r.randint(1, 12), r.randint(1, 28), r.randint(0, 23), r.randint(0, 59), r.randint(0, 59))
    took = r.choice([r.randint(15, limit), r.randint(limit + 1, limit * 3)]) + r.randint(0, 59) / 60
    mon = max(5.0, took - r.randint(8, int(max(9, took * 0.7))))
    end, seen = start + timedelta(minutes=took), start + timedelta(minutes=mon)
    mins, ok = int(took + 0.5), int(took + 0.5) <= limit
    kind = r.choice(['monitor', 'monitor', 'digits', 'flip', 'limit'])
    w_min, w_limit = mins, limit
    if kind == 'monitor': w_min = int(mon + 0.5)
    elif kind == 'digits': w_min = max(1, mins + r.choice([-1, 1]) * r.randint(12, 120))
    elif kind == 'limit': w_limit = (major if impact == 'critical' else crit) * 60
    w_ok = w_min <= w_limit
    if kind == 'flip' or (w_min == mins and w_ok == ok): w_ok = not ok
    data = json.dumps({'incident': r.choice(INCIDENT), 'impact': impact, 'started_at': f'{start:%Y-%m-%d %H:%M:%S} UTC', 'monitoring_at': f'{seen:%Y-%m-%d %H:%M:%S} UTC', 'resolved_at': f'{end:%Y-%m-%d %H:%M:%S} UTC'})
    if test:
        task = f"Did {name} close this {impact} incident in time? Targets: {crit} h for critical, {major} h for major. Status feed record: {data}"
    else:
        task = r.choice([f"SLA audit: {impact} incident on {name}, {(crit if impact == 'critical' else major)}-hour resolution target. Pass or fail? Our SLA resolves critical incidents in {crit} hours and major incidents in {major} hours. Snapshot from the status page: {data}",
                         f"Our SLA resolves critical incidents within {crit} hours and major ones within {major}. Check this {name} record and say whether the target was met: {data}"])

    def say(m, lim, c, last):
        h = lim // 60
        return r_form.format(v='Met' if c else 'Missed', h=h, n=name, m=m, a=stamp(start), b=stamp(last), i=impact, lim=lim, w='within' if c else 'outside')

    r_form = r.choice(['{v} the {h}-hour resolution SLA. The {n} incident took {m} minutes to resolve, from {a} to {b}. The {i} tier allows {h} hours ({lim} minutes).',
                       '{v}. It was resolved after {m} minutes, {w} the {lim}-minute limit for {i} incidents.',
                       '{{"service":"' + name + '","impact":"{i}","resolution_minutes":{m},"limit_minutes":{lim},"result":"{v}"}}'])
    chosen = say(mins, limit, ok, end)
    rejected = say(w_min, w_limit, w_ok, seen if kind == 'monitor' else start + timedelta(minutes=w_min))
    how = r.choices(['prose', 'short', 'none'], [55, 25, 20])[0]
    if how == 'prose':
        truth = f"{'Met' if ok else 'Missed'} the {limit // 60}-hour resolution SLA. The {name} incident ({impact}) took {mins} minutes to resolve, from {stamp(start)} to {stamp(end)}. The {impact} tier allows {limit // 60} hours ({limit} minutes); elapsed time rounds half up to whole minutes."
    else:
        truth = f"{'Met' if ok else 'Missed'}: {mins} minutes against {limit}." if how == 'short' else ''
    return {'prompt': task, 'truth': truth, 'chosen': chosen, 'rejected': rejected, 'kind': f'resolve_{how}_{kind}'}


def period_row(r, split):
    """The contract measures over a longer window than the answer that looks only at the worst month."""
    name = r.choice(NAMES[split]); q = r.randint(1, 4); year = r.choice([2025, 2026])
    ms = [3 * q - 2, 3 * q - 1, 3 * q]; days = [calendar.monthrange(year, m)[1] for m in ms]; total = sum(days) * 1440
    target = r.choice([99.5, 99.9, 99.95]); allow = total * (100 - target) / 100
    bad = r.randrange(3); month_allow = days[bad] * 1440 * (100 - target) / 100
    spike = int(month_allow * r.uniform(1.15, 2.2)) + 1
    ok = r.random() < 0.6
    if ok and spike > allow - 2: spike = int((month_allow + allow) / 2)
    rest = max(2, int((allow - spike) * r.uniform(0.2, 0.9))) if ok else int(max(0, allow - spike) + r.randint(5, 80))
    a = rest // 2; vals = [a, rest - a]; vals.insert(bad, spike)
    down = sum(vals); ok = down <= allow
    month = MONTHS[ms[bad] - 1]
    listed = ', '.join(f'{v} minutes in {MONTHS[m - 1]}' for v, m in zip(vals, ms))
    if split == 'test':
        task = f"{name} is judged per quarter at {target}%. In Q{q} {year} the outages were {listed}. Was the quarterly level reached?"
    else:
        task = f"Availability is measured over each calendar quarter, target {target}%. Q{q} {year} has {sum(days)} days ({total:,} minutes). Outages of {name} were {listed}. Was the target met for Q{q}?"
    good = (f"The target was {'met' if ok else 'missed'}. Measured over the quarter, downtime was {vals[0]} + {vals[1]} + {vals[2]} = {down} minutes against an allowance of {allow:.2f} minutes. The contract sets no monthly test.")
    wrong = (f"The target was missed. {month} alone had {spike} minutes of downtime, far above the {month_allow:.1f} minutes that {target}% allows in one month, so the availability target was breached." if ok
             else f"The target was met. Only {month} was bad, and the other two months had just {rest} minutes between them, so the quarter as a whole is acceptable.")
    truth = r.choice([f"{'Met' if ok else 'Missed'}. Q{q} downtime was {down} minutes and {100 - target:.2f}% of {total:,} minutes allows {allow:.2f}. A single month is not tested on its own.",
                      f"{'Met' if ok else 'Missed'}: {down} minutes against {allow:.1f} for the quarter.", ''])
    return {'prompt': task, 'truth': truth, 'chosen': good, 'rejected': wrong, 'kind': 'period'}


def build(seed, split, n):
    r = random.Random(seed); rows, seen = [], set()
    while len(rows) < n:
        row = r.choices([uptime_row, resolve_row, period_row], [70, 22, 8])[0](r, split)
        key = (row['prompt'], row['chosen'])
        if key in seen or row['chosen'] == row['rejected']: continue
        seen.add(key); rows.append(row)
    return rows


if __name__ == '__main__':
    out = sys.argv[1]
    for name, seed, split, n in (('status_train', 41, 'train', 4000), ('status_test', 97, 'test', 400)):
        with open(f'{out}/{name}.jsonl', 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in build(seed, split, n)))
        print(name, n)
