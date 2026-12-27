"""Rule-computed scenarios: COMMERCE_PURCHASE_VERIFY, TRAVEL_DISRUPTION, SLA_COMPLIANCE, SENSOR_TELEMETRY_VERIFY,
INVOICE_LEDGER_RECONCILE. Labels are computed from the record in the reference; about 45% of references give the
record without the conclusion. Train and test differ in record type, wording and answer schema."""
from common import *
usd = lambda x: '$%s' % format(x, ',.2f')
eur = lambda x: 'EUR %s' % format(x, ',.2f')
def kind(rng, *a): return 'refusal' if rng.random() < .07 else rng.choice(a)
def emit(out, q, truth, g, b, prose, rng, split, k):
    if k != 'refusal' and (b is None or b == g): return
    p = pair(q, truth, g, b or g, prose, rng, split, k, 'rules_' + split)
    if k == 'refusal': p['rejected'] = refusal(rng, split, q)
    out.append(p)

def purchase(rng, n, split):
    out = []; bal = Balance(); A = ['USB hub', 'desk mat', 'HDMI cable', 'webcam', 'laptop stand', 'mouse', 'ring light', 'power bank']; B = ['olive oil', 'coffee beans', 'oat milk', 'rye bread', 'goat cheese', 'dark chocolate', 'green tea']
    while len(out) < n:
        oid = '%d-%d-%d' % (rng.randint(100, 999), rng.randint(1000, 9999), rng.randint(1000, 9999)) if split == 'train' else 'R%d' % rng.randint(100000, 999999)
        it = rng.sample(A if split == 'train' else B, rng.choice([1, 2, 3])); pr = [round(rng.uniform(4, 90), 2) for _ in it]; tot = round(sum(pr), 2); m = usd if split == 'train' else eur
        issue = rng.choice([None, None, None, 'total', 'payment', 'item']); ct, ci = tot, list(it); pay = 'authorized'
        if issue == 'total': ct = round(tot * rng.choice([.8, .9, 1.1, 1.25]), 2)
        if issue == 'item': ci[rng.randrange(len(ci))] = rng.choice([x for x in (A if split == 'train' else B) if x not in it])
        if issue == 'payment': pay = rng.choice(['declined', 'refunded', 'voided'])
        ok = issue is None
        if bal.full(ok): continue
        rec = 'Order %s: %s; total %s; payment %s.' % (oid, ', '.join('%s %s' % (a, m(p)) for a, p in zip(it, pr)), m(tot), pay)
        why = {None: 'all details match', 'total': 'the total differs', 'payment': 'payment was ' + pay, 'item': 'an item is not on the order'}; res = why[issue]
        if split == 'train':
            q = rng.choice(['Verify order %s: does the merchant show %s, a %s total and an authorized payment?', 'Check receipt %s. Claimed: %s, total %s, payment authorized. Is it genuine?']) % (oid, ', '.join(ci), m(ct)); g = {'order_id': oid, 'verified': ok, 'finding': res, 'recorded_total': m(tot), 'payment': pay}; vk, fk, tk = 'verified', 'finding', 'recorded_total'
            prose = [lambda f: 'Order %s is %s: %s. Recorded total %s, payment %s.' % (f['order_id'], 'verified' if f['verified'] else 'not verified', f['finding'], f['recorded_total'], f['payment']), lambda f: '%s for %s, because %s (total on file %s, payment %s).' % ('Match confirmed' if f['verified'] else 'Mismatch found', f['order_id'], f['finding'], f['recorded_total'], f['payment'])]
            truth = rec + (' Result: %s, %s.' % ('verified' if ok else 'not verified', res) if rng.random() < .55 else '')
        else:
            q = rng.choice(['A customer shows till slip %s listing %s for %s and says it was paid. Do our books agree?', 'Is slip %s real? It says %s, sum %s, paid.']) % (oid, ' and '.join(ci), m(ct)); g = {'slip': oid, 'books_agree': ok, 'reason': res, 'sum_on_file': m(tot)}; vk, fk, tk = 'books_agree', 'reason', 'sum_on_file'
            prose = [lambda f: '%s Slip %s has %s on file, and %s.' % ('The books agree.' if f['books_agree'] else 'The books do not agree.', f['slip'], f['sum_on_file'], f['reason'])]
            truth = 'Ledger entry. ' + rec + (' The slip %s.' % ('matches' if ok else 'does not match: ' + res) if rng.random() < .5 else '')
        k = kind(rng, 'verdict_flip', 'verdict_flip', 'verdict_flip', 'wrong_reason', 'wrong_total'); b = dict(g)
        if k == 'verdict_flip': b[vk] = not ok; b[fk] = why[rng.choice(['total', 'item'])] if ok else why[None]
        elif k == 'wrong_reason':
            if ok: continue
            b[fk] = why[rng.choice([x for x in ('total', 'item') if x != issue])]
        elif k == 'wrong_total': b[tk] = m(round(tot * rng.choice([.7, .85, 1.15, 1.3]), 2))
        emit(out, q, truth, g, b, prose, rng, split, k)
    return out

def travel(rng, n, split):
    out = []; bal = Balance(); AP = ['ATL', 'ORD', 'DFW', 'JFK', 'SFO', 'SEA', 'BOS', 'DEN', 'MIA', 'PHX'] if split == 'train' else ['LHR', 'CDG', 'FRA', 'AMS', 'MAD', 'ZRH', 'VIE', 'CPH']; hm = lambda t: '%02d:%02d' % (t // 60 % 24, t % 60)
    while len(out) < n:
        a, z = rng.sample(AP, 2); st = rng.choice(['on time', 'delayed', 'delayed', 'cancelled'])
        if bal.full(st): continue
        sch = rng.randint(6 * 12, 21 * 12) * 5; d = rng.choice([20, 35, 45, 60, 75, 90, 110, 150]) if st == 'delayed' else 0; gs = rng.random() < .3; g1, g2 = rng.sample(['A4', 'A17', 'B8', 'B22', 'C3', 'C31', 'D12', 'E6'], 2)
        if split == 'train':
            fl = rng.choice(['DL', 'UA', 'AA', 'B6', 'WN']) + str(rng.randint(100, 2999)); cause = rng.choice(['weather', 'crew availability', 'late inbound aircraft', 'air traffic control'])
            q = rng.choice(['Is %s from %s to %s delayed today, and is there a ground stop at %s?', 'Status of %s (%s-%s) right now? Any ground stop at %s?']) % (fl, a, z, z)
            new = hm(sch + d) if st != 'cancelled' else 'none'; g = {'flight': fl, 'status': st, 'delay_minutes': d, 'new_departure': new, 'ground_stop': gs}
            prose = [lambda f: '%s is %s%s. Ground stop: %s.' % (f['flight'], f['status'], ' by %d minutes, now leaving %s' % (f['delay_minutes'], f['new_departure']) if f['status'] == 'delayed' else '', 'yes' if f['ground_stop'] else 'no'), lambda f: 'Status for %s: %s, delay %d min, departure %s; %s ground stop in effect.' % (f['flight'], f['status'], f['delay_minutes'], f['new_departure'], 'a' if f['ground_stop'] else 'no')]
            truth = '%s %s-%s scheduled %s, %s. FAA: %s.' % (fl, a, z, hm(sch), 'cancelled (%s)' % cause if st == 'cancelled' else 'operating on time' if not d else 'estimated %s (%s)' % (hm(sch + d), cause) if rng.random() < .5 else 'delayed %d min to %s (%s)' % (d, hm(sch + d), cause), ('ground stop active at ' if gs else 'no ground stop at ') + z)
            sk, dk, nk, bk = 'status', 'delay_minutes', 'new_departure', 'ground_stop'
        else:
            fl = rng.choice(['BA', 'AF', 'LH', 'KL', 'IB']) + str(rng.randint(200, 1999)); moved = rng.random() < .5
            q = rng.choice(['My flight %s %s to %s was due out at %s. What is happening with it and which gate?', 'Traveller at %.0s%s needs the latest for %s (%s): is it running, and where do we board?']) % ((fl, a, z, hm(sch)) if True else ())
            g = {'service': fl, 'state': st, 'late_by': '%d min' % d, 'gate': g2 if moved else g1}; prose = [lambda f: '%s: %s%s. Boarding gate %s.' % (f['service'], f['state'], ', running %s late' % f['late_by'] if f['state'] == 'delayed' else '', f['gate'])]
            truth = 'Airport feed: %s STD %s, %s. Gate %s%s.' % (fl, hm(sch), 'CANCELLED' if st == 'cancelled' else 'ETD %s' % hm(sch + d) if d else 'on schedule', g1, ', changed to %s' % g2 if moved else ''); sk, dk, nk, bk = 'state', 'late_by', None, 'gate'
        k = kind(rng, 'wrong_status', 'wrong_status', 'wrong_delay', 'wrong_secondary'); b = dict(g)
        if k == 'wrong_status':
            s2 = rng.choice([x for x in ('on time', 'delayed', 'cancelled') if x != st]); d2 = rng.choice([20, 35, 45, 60, 90]) if s2 == 'delayed' else 0; b[sk] = s2; b[dk] = d2 if split == 'train' else '%d min' % d2
            if nk: b[nk] = 'none' if s2 == 'cancelled' else hm(sch + d2)
        elif k == 'wrong_delay':
            if st != 'delayed': continue
            d2 = rng.choice([x for x in (20, 35, 45, 60, 75, 90, 110, 150) if x != d]); b[dk] = d2 if split == 'train' else '%d min' % d2
            if nk: b[nk] = hm(sch + d2)
        elif k == 'wrong_secondary': b[bk] = (not gs) if split == 'train' else rng.choice([x for x in ('A4', 'B8', 'C3', g1, g2) if x != g['gate']])
        emit(out, q, truth, g, b, prose, rng, split, k)
    return out

def sla_share(rng):
    """Training only: the share of backups, deliveries or jobs that succeeded, against a contract minimum."""
    thing = rng.choice(['nightly backups', 'webhook deliveries', 'batch jobs', 'courier pickups', 'invoice runs']); need = rng.choice([85, 90, 92, 95, 97, 99]); tot = rng.choice([50, 60, 100, 150, 300, 400]); bad_ = max(0, round(tot * (1 - need / 100) * rng.choice([.2, .5, .8, 1.3, 1.8, 2.6]))); got = round(100 * (tot - bad_) / tot, 1); return thing, need, tot, bad_, got, got >= need
def sla(rng, n, split, share=False):
    out = []; bal = Balance()
    while len(out) < n:
        if share and split == 'train' and rng.random() < .6:
            th, need, tot, bad_, got, ok = sla_share(rng)
            if abs(got - need) < .2 or bal.full(ok): continue
            ref_ = 'C-%d' % rng.randint(1000, 99999); q = 'Contract %s. ' % ref_ + rng.choice(['%d of %d %s failed this month. The agreement requires %d%% to succeed. Is that compliant?', 'Check compliance: %d failures in %d %s, minimum success rate %d%%.']) % (bad_, tot, th, need)
            g = {'contract': ref_, 'compliant': ok, 'success_rate': '%.1f%%' % got}; b = dict(g); k = kind(rng, 'verdict_flip', 'verdict_flip', 'verdict_flip', 'wrong_metric')
            prose = [lambda f: 'Contract %s is %s: %s succeeded.' % (f['contract'], 'met' if f['compliant'] else 'breached', f['success_rate']), lambda f: '%s for contract %s, with a success rate of %s.' % ('Compliant' if f['compliant'] else 'Not compliant', f['contract'], f['success_rate'])]
            truth = 'Agreement: at least %d%% of %s must succeed. Record: %d of %d succeeded.' % (need, th, tot - bad_, tot) + (' That is %.1f%%, %s.' % (got, 'compliant' if ok else 'a breach') if rng.random() < .5 else '')
            if k == 'verdict_flip': b['compliant'] = not ok
            elif k == 'wrong_metric': b['success_rate'] = '%.1f%%' % max(0, min(100, got + rng.choice([-8, -5, -3.5, 2, 3])))
            emit(out, q, truth, g, b, prose, rng, split, k); continue
        svc = rng.choice(['payments API', 'login service', 'object storage', 'search API', 'message queue', 'CDN edge'] if split == 'train' else ['freight tracking portal', 'grid telemetry feed', 'help desk line', 'data export job'])
        if split == 'train':
            t = rng.choice([99.0, 99.5, 99.9, 99.95]); allow = 43200 * (1 - t / 100); down = max(1, int(allow * rng.choice([.3, .6, .8, 1.25, 1.6, 2.5]))); up = round(100 * (1 - down / 43200), 3); ok = down <= allow; cr = rng.choice([10, 15, 25]); credit = 0 if ok else cr
            if bal.full(ok): continue
            q = rng.choice(['The %s had %d minutes of downtime in a 30-day month. Did it meet its %s%% uptime SLA, and is a credit due?', 'SLA check: %s, %d minutes down over 30 days, target %s%%. Compliant?']) % (svc, down, t); g = {'service': svc, 'compliant': ok, 'uptime_percent': up, 'service_credit': '%d%%' % credit}; vk, mk, ck = 'compliant', 'uptime_percent', 'service_credit'
            prose = [lambda f: 'The %s was %s: uptime %.3f%%, service credit %s.' % (f['service'], 'within its SLA' if f['compliant'] else 'in breach of its SLA', f['uptime_percent'], f['service_credit']), lambda f: '%s for %s. Measured uptime %.3f%%; credit owed %s.' % ('SLA met' if f['compliant'] else 'SLA missed', f['service'], f['uptime_percent'], f['service_credit'])]
            truth = 'Contract: %s%% monthly uptime, i.e. at most %.1f minutes down in 30 days; a breach earns a %d%% credit.' % (t, allow, cr) + (' Measured %.3f%%: %s.' % (up, 'met' if ok else 'breached') if rng.random() < .55 else '')
        else:
            lim = rng.choice([15, 30, 60, 240]); share = rng.choice([90, 95, 98]); tot = rng.choice([40, 80, 120, 200, 250]); miss = max(0, int(tot * (1 - share / 100) * rng.choice([.3, .7, 1.5, 2.2, 3])) + rng.choice([0, 1])); got = round(100 * (tot - miss) / tot, 1); ok = got >= share
            if bal.full(ok) or abs(got - share) < .3: continue
            q = rng.choice(['%s: %d of %d tickets missed the %d-minute response target. Contract asks for %d%% on time. Are we in breach?', 'Quarterly review, %s. %d late out of %d (limit %d min). Threshold %d%%. Pass?']) % (svc.capitalize(), miss, tot, lim, share); g = {'contract_item': svc, 'passed': ok, 'on_time_share': '%.1f%%' % got}; vk, mk, ck = 'passed', 'on_time_share', None
            prose = [lambda f: '%s: %s on time, which %s the contract.' % (f['contract_item'].capitalize(), f['on_time_share'], 'satisfies' if f['passed'] else 'breaches')]
            truth = 'Clause: at least %d%% of tickets answered within %d minutes. Log: %d of %d answered in time.' % (share, lim, tot - miss, tot) + (' That is %.1f%%, a %s.' % (got, 'pass' if ok else 'breach') if rng.random() < .5 else '')
        ref_ = 'C-%d' % rng.randint(1000, 99999); g = {'contract': ref_, **g}; q = 'Contract %s. ' % ref_ + q; prose = [(lambda f, h=h: 'Contract %s: ' % f['contract'] + h(f)) for h in prose]
        k = kind(rng, 'verdict_flip', 'verdict_flip', 'verdict_flip', 'wrong_metric'); b = dict(g)
        if k == 'verdict_flip':
            b[vk] = not ok
            if ck and rng.random() < .5: b[ck] = '%d%%' % (cr if ok else 0)
        elif split == 'train': x = max(1, int(allow * (rng.choice([1.4, 2, 3]) if ok else rng.choice([.2, .5, .8])))); b.update({mk: round(100 * (1 - x / 43200), 3), vk: x <= allow, ck: '%d%%' % (0 if x <= allow else cr)})
        else: b[mk] = '%.1f%%' % max(0, min(100, got + rng.choice([-9, -6, -4, 2, 3]))); b[mk] = b[mk]
        emit(out, q, truth, g, b, prose, rng, split, k)
    return out

def sensor(rng, n, split, more=False):
    out = []; bal = Balance(); S = ([('fridge temperature', '°C', 0, 12, 1), ('motor current', 'A', 2, 40, 1), ('water pH', 'pH', 4, 10, 1), ('room noise', 'dB', 25, 95, 0), ('fuel level', 'L', 20, 900, 0), ('wind speed', 'km/h', 0, 120, 0)] if more else []) + [('soil moisture', '%', 10, 60, 1), ('cold-room temperature', '°C', -25, 8, 1), ('tank pressure', 'bar', 1, 16, 1), ('silo CO2', 'ppm', 400, 5000, 0)] if split == 'train' else [('bearing vibration', 'mm/s', .5, 12, 1), ('river level', 'm', .3, 7, 2), ('greenhouse humidity', '%RH', 30, 95, 0)]
    while len(out) < n:
        nm, u, lo, hi, dp = rng.choice(S); sp = hi - lo; a = round(lo + sp * rng.uniform(.2, .4), dp); c = round(lo + sp * rng.uniform(.6, .8), dp); st = rng.choice(['in range', 'above range', 'below range'])
        if bal.full('in' if st == 'in range' else 'out'): continue
        x = {'in range': rng.uniform(a + sp * .04, c - sp * .04), 'above range': rng.uniform(c + sp * .03, hi), 'below range': rng.uniform(lo, a - sp * .03)}[st]; f_ = lambda v: '%.*f %s' % (dp, v, u); sid = '%s-%d' % (rng.choice(['SN', 'TX', 'PLC', 'NODE']), rng.randint(10, 999)); x = round(x, dp)
        if split == 'train':
            q = rng.choice(['Sensor %s (%s) should stay between %s and %s. Is its latest reading compliant?', 'Verify %s: %s, allowed band %s to %s. In or out of range?']) % (sid, nm, f_(a), f_(c)); g = {'sensor': sid, 'reading': f_(x), 'status': st, 'alert': st != 'in range'}; sk, rk, ak = 'status', 'reading', 'alert'
            prose = [lambda f: 'Sensor %s reads %s, which is %s. %s' % (f['sensor'], f['reading'], f['status'], 'An alert is warranted.' if f['alert'] else 'No alert needed.'), lambda f: '%s: %s at %s (alert: %s).' % (f['sensor'], f['status'], f['reading'], val(f['alert']))]
            truth = 'Latest record for %s: %s %s.' % (sid, nm, f_(x)) + (' That is %s.' % st if rng.random() < .5 else '')
        else:
            q = rng.choice(['Operations asks whether %s is healthy. It measures %s; limits are %s (low) and %s (high).', 'Do we send a crew for %s? %s, normal window %s-%s.']) % (sid, nm, f_(a), f_(c)); g = {'device': sid, 'measured': f_(x), 'assessment': {'in range': 'normal', 'above range': 'too high', 'below range': 'too low'}[st], 'crew_needed': st != 'in range'}; sk, rk, ak = 'assessment', 'measured', 'crew_needed'
            prose = [lambda f: '%s measured %s: %s. %s' % (f['device'], f['measured'], f['assessment'], 'Send a crew.' if f['crew_needed'] else 'No crew required.')]
            truth = 'Telemetry log, %s, newest value: %s.' % (sid, f_(x)) + (' Assessment: %s.' % g['assessment'] if rng.random() < .5 else '')
        names = ['in range', 'above range', 'below range'] if split == 'train' else ['normal', 'too high', 'too low']; k = kind(rng, 'verdict_flip', 'verdict_flip', 'verdict_flip', 'wrong_reading'); b = dict(g)
        if k == 'verdict_flip': b[sk] = rng.choice([y for y in names if y != g[sk]]); b[ak] = b[sk] != names[0]
        else:
            y = round(rng.uniform(lo, hi), dp)
            if abs(y - x) < sp * .1: continue
            b[rk] = f_(y); b[sk] = names[1] if y > c else names[2] if y < a else names[0]; b[ak] = b[sk] != names[0]
        emit(out, q, truth, g, b, prose, rng, split, k)
    return out

def invoice(rng, n, split):
    out = []; bal = Balance(); V = ['Acme Paper', 'Borealis Steel', 'Cobalt Freight', 'Delta Tools', 'Evergreen Foods'] if split == 'train' else ['Lindqvist AB', 'Moreau et Fils', 'Okafor Supplies', 'Pinto Lda']
    while len(out) < n:
        inv = ('INV-%d' if split == 'train' else 'F/%d') % rng.randint(1000, 99999); v = rng.choice(V); amt = round(rng.uniform(80, 9800), 2); t = rng.choice(['match', 'match', 'short', 'over', 'duplicate', 'missing']); d = round(rng.uniform(5, 400), 2)
        if bal.full('ok' if t == 'match' else 'bad'): continue
        led = {'match': amt, 'short': round(amt - d, 2), 'over': round(amt + d, 2), 'duplicate': round(2 * amt, 2), 'missing': 0.0}[t]; dif = round(led - amt, 2); m = usd if split == 'train' else eur; dm = ('-' if dif < 0 else '') + m(abs(dif))
        names = {'match': 'reconciled', 'short': 'underposted', 'over': 'overposted', 'duplicate': 'posted twice', 'missing': 'not posted'}
        if split == 'train':
            q = rng.choice(['Invoice %s from %s is for %s. Does the ledger agree, and what is the variance?', 'Reconcile %s (%s, %s) against the general ledger.']) % (inv, v, m(amt)); g = {'invoice': inv, 'reconciled': t == 'match', 'finding': names[t], 'ledger_amount': m(led), 'variance': dm}; vk, fk, lk, dk = 'reconciled', 'finding', 'ledger_amount', 'variance'
            prose = [lambda f: '%s is %s: the ledger shows %s, a variance of %s.' % (f['invoice'], f['finding'], f['ledger_amount'], f['variance']), lambda f: '%s for %s. Ledger %s, variance %s (%s).' % ('Reconciled' if f['reconciled'] else 'Exception', f['invoice'], f['ledger_amount'], f['variance'], f['finding'])]
            truth = {'match': 'Ledger: one posting of %s for %s.' % (m(led), inv), 'short': 'Ledger: one posting of %s for %s.' % (m(led), inv), 'over': 'Ledger: one posting of %s for %s.' % (m(led), inv), 'duplicate': 'Ledger: two postings of %s for %s.' % (m(amt), inv), 'missing': 'Ledger: no posting found for %s.' % inv}[t] + (' Finding: %s, variance %s.' % (names[t], dm) if rng.random() < .55 else '')
        else:
            q = rng.choice(['Supplier %s billed us %s on %s. Is the payables book right?', '%s, %s, reference %s: check it against payables.']) % (v, m(amt), inv); g = {'reference': inv, 'books_ok': t == 'match', 'issue': 'none' if t == 'match' else names[t], 'difference': dm}; vk, fk, lk, dk = 'books_ok', 'issue', None, 'difference'
            prose = [lambda f: '%s: %s Issue: %s. Difference: %s.' % (f['reference'], 'the books are right.' if f['books_ok'] else 'the books need correcting.', f['issue'], f['difference'])]
            truth = 'Payables extract. ' + {'match': '%s booked at %s.', 'short': '%s booked at %s.', 'over': '%s booked at %s.', 'duplicate': '%s booked twice, each %s.', 'missing': '%s absent; expected %s.'}[t] % (inv, m(amt) if t in ('duplicate', 'missing') else m(led)) + (' Outcome: %s, difference %s.' % (g['issue'], dm) if rng.random() < .5 else '')
        k = kind(rng, *(['verdict_flip'] * 5 + ['wrong_variance'] * 4 if t == 'match' else ['verdict_flip'] * 11 + ['wrong_finding'] * 3 + ['wrong_variance'] * 6)); b = dict(g); lab = lambda x: 'none' if x == 'match' and split != 'train' else names[x]
        if k == 'verdict_flip':
            b[vk] = t != 'match'; b[fk] = lab(rng.choice(['short', 'over', 'duplicate', 'missing'])) if t == 'match' else lab('match')
            b[dk] = m(0) if t != 'match' else rng.choice(['-', '']) + m(round(rng.uniform(5, 400), 2))
        elif k == 'wrong_finding':
            if t == 'match': continue
            b[fk] = lab(rng.choice([x for x in ('short', 'over', 'duplicate', 'missing') if x != t]))
        else:
            w = 0 if t != 'match' and rng.random() < .7 else round(rng.uniform(5, 400), 2); b[dk] = ('' if not w else '-' if dif < 0 or (not dif and rng.random() < .5) else '') + m(w)
        emit(out, q, truth, g, b, prose, rng, split, k)
    return out
if __name__ == '__main__':
    for i, f in dict(COMMERCE_PURCHASE_VERIFY=purchase, TRAVEL_DISRUPTION=travel, SLA_COMPLIANCE=sla, SENSOR_TELEMETRY_VERIFY=sensor, INVOICE_LEDGER_RECONCILE=invoice).items():
        print(i, write(i, f(random.Random(1), 2700, 'train'), 'train', 2600), write(i, f(random.Random(2), 440, 'test'), 'test_ind', 400))
