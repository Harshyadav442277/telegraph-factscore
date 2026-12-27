"""Rule-computed scenarios: RETURN_POLICY_VERIFY, FARE_RULE_VERIFY, CARRIER_SERVICEABILITY, SHIP_RATE_ETA.
The right answer is computed from the stated policy, limits or rate card. The reference is the policy alone in about 45% of
rows, so the judge must work the case out, and policy plus result in the rest. Train and test use different policies,
goods, wording and answer schemas."""
from common import *
from datetime import date, timedelta
usd = lambda x: '$%.2f' % x
def finish(rows): return rows
def kinds(rng, *a): return 'refusal' if rng.random() < .07 else rng.choice(a)

def returns(rng, n, split):
    out = []
    A = ['wireless headphones', 'a cotton jacket', 'running shoes', 'a blender', 'a desk lamp', 'a phone case', 'a backpack', 'a coffee grinder', 'a yoga mat', 'a mechanical keyboard']
    B = ['a crib mattress', 'a cordless drill', 'a silk scarf', 'a DSLR lens', 'a camping stove', 'a chess set', 'an e-reader', 'a suitcase']
    bal = Balance()
    while len(out) < n:
        price = round(rng.uniform(15, 420), 2); opened = rng.random() < .5; fs = rng.random() < .12
        if split == 'train':
            it = rng.choice(A); w = rng.choice([14, 30, 45, 60]); d = max(1, w + rng.choice([-1, 1]) * rng.randint(1, max(2, w // 2))); fee = rng.choice([0, 10, 15, 20]); ship = rng.choice([0, 5.95, 7.5])
            ok = d <= w and not fs
            if bal.full(ok): continue
            f = round(price * fee / 100, 2) if ok and opened else 0.0; ref = round(price - f - ship, 2) if ok else 0.0
            pol = 'Policy: returns accepted within %d days of delivery. Opened items carry a %d%% restocking fee. Return shipping %s. Final-sale items cannot be returned.' % (w, fee, 'is free' if not ship else 'costs ' + usd(ship))
            q = rng.choice(['I bought %s for %s, delivered %d days ago, %s%s. Can I still return it, and what would I get back?', 'Order check: %s, %s, delivered %d days ago, %s%s. Is it returnable and what refund applies?']) % (it, usd(price), d, 'opened' if opened else 'unopened', ', marked final sale' if fs else '')
            g = {'item': it, 'paid': usd(price), 'returnable': ok, 'restocking_fee': usd(f), 'refund': usd(ref), 'window_days': w}; vk, rk = 'returnable', 'refund'
            prose = [lambda f_: '%s (%s): %s The window is %d days. Restocking fee %s, refund %s.' % (f_['item'], f_['paid'], 'yes, it can still be returned.' if f_['returnable'] else 'no, it can no longer be returned.', f_['window_days'], f_['restocking_fee'], f_['refund']),
                     lambda f_: 'For %s bought at %s: it is %s under the %d-day policy; you would receive %s after a %s restocking fee.' % (f_['item'], f_['paid'], 'returnable' if f_['returnable'] else 'not returnable', f_['window_days'], f_['refund'], f_['restocking_fee'])]
            res = ' Delivered %d days ago: %s. Refund %s.' % (d, 'returnable' if ok else 'not returnable', usd(ref))
        else:
            it = rng.choice(B); full, credit = rng.choice([(14, 45), (21, 60), (30, 90)]); d = rng.randint(1, credit + 25); damaged = rng.random() < .15
            out_ = 'refused' if d > credit or fs else 'cash refund' if d <= full else 'store credit'
            if damaged and not fs and d <= credit: out_ = 'cash refund'
            if bal.full(out_): continue
            ded = 0.0 if damaged or out_ == 'refused' or not opened else round(price * .25, 2); amt = 0.0 if out_ == 'refused' else round(price - ded, 2)
            pol = 'Merchant terms: cash refund up to day %d after purchase, store credit from then until day %d, nothing later. Used goods lose 25%% of the price. Faulty goods get cash at any point up to day %d. Clearance goods are excluded.' % (full, credit, credit)
            q = rng.choice(['Customer purchased %s (%s) %d days back. Condition: %s%s. What does the shop owe them?', 'Return desk: %s at %s, day %d since purchase, %s%s. Outcome?']) % (it, usd(price), d, 'faulty' if damaged else 'used' if opened else 'sealed', ', bought on clearance' if fs else '')
            g = {'goods': it, 'accepted': out_ != 'refused', 'form': out_, 'deduction': usd(ded), 'amount': usd(amt)}; vk, rk = 'accepted', 'amount'
            prose = [lambda f_: 'For %s, the shop should %s. That comes to %s, with %s deducted.' % (f_['goods'], 'take it back as a ' + f_['form'] if f_['accepted'] else 'decline the return', f_['amount'], f_['deduction']), lambda f_: '%s: %s. Amount owed: %s (deduction %s).' % (f_['goods'], 'Return accepted, ' + f_['form'] if f_['accepted'] else 'Return refused', f_['amount'], f_['deduction'])]
            res = ' On day %d the result is: %s, %s.' % (d, out_, usd(amt))
        k = kinds(rng, 'verdict_flip', 'verdict_flip', 'wrong_amount', 'fee_ignored'); b = dict(g); live = g[vk]
        if k == 'verdict_flip':
            if split == 'train': b['returnable'] = not live; b['refund'] = usd(0) if live else usd(price); b['restocking_fee'] = usd(0)
            else:
                alt = rng.choice([x for x in ('refused', 'cash refund', 'store credit') if x != g['form']]); b = {'goods': it, 'accepted': alt != 'refused', 'form': alt, 'deduction': usd(0) if alt == 'refused' else g['deduction'], 'amount': usd(0) if alt == 'refused' else usd(price if not live else amt)}
        elif k in ('wrong_amount', 'fee_ignored'):
            if not live: continue
            b[rk] = usd(price) if k == 'fee_ignored' else usd(round(float(g[rk][1:]) * rng.choice([.5, .7, .85, 1.2]), 2))
        if b == g: continue
        p = pair(q, pol + (res if rng.random() < .55 else ''), g, b, prose, rng, split, k, 'rules_' + split)
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out

def fares(rng, n, split):
    out = []; bal = Balance()
    while len(out) < n:
        pnr = ''.join(rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
        if split == 'train':
            brand = rng.choice(['Basic', 'Standard', 'Flex', 'Light', 'Classic']); bags = rng.choice([0, 1, 1, 2]); kg = rng.choice([20, 23, 32]); ch = rng.choice([0, 50, 75, 100, 150, 200]); rf = rng.random() < .4; cf = rng.choice([0, 60, 90, 120]) if rf else None; diff = rng.choice([0, 35, 60, 85, 120])
            pol = '%s fare: %s, change fee $%d plus any fare difference, %s.' % (brand, '%d checked bag%s up to %d kg' % (bags, 's' if bags > 1 else '', kg) if bags else 'no checked bag', ch, 'refundable less a $%d cancellation fee' % cf if rf else 'non-refundable')
            t = rng.choice(['change', 'bag', 'refund'])
            if t == 'change': q = 'I hold a %s fare and want to move my flight to a date that costs $%d more. What do I pay in total to change?' % (brand, diff); g = {'change_fee': '$%d' % ch, 'fare_difference': '$%d' % diff, 'total_to_pay': '$%d' % (ch + diff)}; prose = [lambda f: 'You pay %s: a %s change fee plus the %s fare difference.' % (f['total_to_pay'], f['change_fee'], f['fare_difference']), lambda f: 'Total to change is %s (fee %s, difference %s).' % (f['total_to_pay'], f['change_fee'], f['fare_difference'])]; res = ' Total for this change: $%d.' % (ch + diff)
            elif t == 'bag': q = rng.choice(['What checked baggage does my %s ticket include?', 'Baggage allowance on a %s fare?']) % brand; g = {'checked_bags': bags, 'max_weight': '%d kg' % (kg if bags else 0)}; prose = [lambda f: 'It includes %s checked bag(s), weight limit %s.' % (f['checked_bags'], f['max_weight']), lambda f: 'Checked bags included: %s (limit %s each).' % (f['checked_bags'], f['max_weight'])]; res = ''
            else: paid = rng.choice([180, 240, 320, 460, 610]); g = {'refundable': rf, 'cancellation_fee': '$%d' % cf if rf else 'n/a', 'refund': '$%d' % (paid - cf if rf else 0)}; q = 'I paid $%d for a %s ticket and need to cancel. Is it refundable and how much comes back?' % (paid, brand); prose = [lambda f: '%s Cancellation fee %s, so %s comes back.' % ('The ticket is refundable.' if f['refundable'] else 'The ticket is non-refundable.', f['cancellation_fee'], f['refund']), lambda f: 'Refund due: %s (refundable: %s, fee %s).' % (f['refund'], val(f['refundable']), f['cancellation_fee'])]; res = ' Refund on $%d: $%d.' % (paid, paid - cf if rf else 0)
        else:
            cab = rng.choice(['Saver', 'Economy Plus', 'Business Lite', 'Family']); early, late = rng.choice([(40, 110), (25, 80), (0, 95), (60, 160)]); cut = rng.choice([7, 14, 21]); days = rng.choice([1, 3, 5, 9, 12, 18, 25, 40]); pax = rng.choice([1, 2, 3, 4]); fee = early if days >= cut else late; hand = rng.choice([7, 8, 10, 12]); w = rng.choice([6, 7.5, 9, 11, 13])
            pol = 'Tariff %s. Date changes: EUR %d per passenger when requested %d or more days before departure, otherwise EUR %d per passenger. Cabin bag limit %d kg.' % (cab, early, cut, late, hand)
            if rng.random() < .65: q = '%d passenger%s on a %s ticket, departing in %d days. What will a date change cost the whole booking?' % (pax, 's' if pax > 1 else '', cab, days); g = {'per_person': 'EUR %d' % fee, 'booking_cost': 'EUR %d' % (fee * pax)}; prose = [lambda f: 'The booking would be charged %s, at %s each.' % (f['booking_cost'], f['per_person']), lambda f: 'At %s a head the change comes to %s.' % (f['per_person'], f['booking_cost'])]; res = ' For this booking: EUR %d.' % (fee * pax)
            else: q = 'My carry-on weighs %s kg. Does the %s tariff let me take it into the cabin?' % (w, cab); g = {'allowed': w <= hand, 'limit': '%d kg' % hand}; prose = [lambda f: '%s, since the cabin limit is %s.' % ('Yes, it can go on board' if f['allowed'] else 'No, it is too heavy', f['limit'])]; res = ' %s kg is %s.' % (w, 'within it' if w <= hand else 'over it')
        g = {'booking' if split == 'train' else 'record': pnr, **g}; q = 'Booking %s. ' % pnr + q; pr0 = prose; prose = [(lambda f, h=h: ('Booking %s: ' % f['booking'] if 'booking' in f else 'On %s: ' % f['record']) + h(f)) for h in pr0]
        vb = [x for x in g if isinstance(g[x], bool)]
        if vb and bal.full(g[vb[0]]): continue
        k = kinds(rng, 'wrong_figure', 'wrong_figure', 'wrong_figure', 'verdict_flip'); b = dict(g); bk = [x for x in g if isinstance(g[x], bool)]
        if k == 'verdict_flip' and not bk: k = 'wrong_figure'
        if k == 'verdict_flip':
            b[bk[0]] = not g[bk[0]]
            if 'refund' in b: b['refund'] = '$%d' % (0 if g['refundable'] else paid); b['cancellation_fee'] = '$0' if not g['refundable'] else 'n/a'
        if k == 'wrong_figure':
            f = [x for x in g if not isinstance(g[x], bool) and x not in ('booking', 'record') and g[x] != 'n/a']; x = rng.choice(f[-2:])
            if isinstance(g[x], int): b[x] = rng.choice([i for i in (0, 1, 1, 2) if i != g[x]]); b['max_weight'] = '0 kg' if not b[x] else rng.choice(['20 kg', '23 kg', '32 kg']) if not g[x] else g['max_weight']
            else:
                m = re.match(r'(\D*)(\d+)(.*)', g[x])
                if not m: continue
                v = int(m[2]); same = {'change_fee': [0, 50, 75, 100, 150, 200], 'fare_difference': [0, 35, 60, 85, 120], 'cancellation_fee': [0, 60, 90, 120], 'max_weight': [20, 23, 32], 'limit': [7, 8, 10, 12], 'per_person': [0, 25, 40, 60, 80, 95, 110, 160]}.get(x)
                if same is None: same = {'total_to_pay': [c_ + d_ for c_ in (0, 50, 75, 100, 150, 200) for d_ in (0, 35, 60, 85, 120)], 'refund': [p_ - c_ for p_ in (180, 240, 320, 460, 610) for c_ in (0, 60, 90, 120)] + [0], 'booking_cost': [c_ * p_ for c_ in (0, 25, 40, 60, 80, 95, 110, 160) for p_ in (1, 2, 3, 4)]}[x]
                near = sorted({y for y in same if y != v}, key=lambda y: abs(y - v))[:6]; b[x] = '%s%d%s' % (m[1], rng.choice(near), m[3])
        if b == g: continue
        p = pair(q, pol + (res if rng.random() < .5 else ''), g, b, prose, rng, split, k, 'rules_' + split)
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out

def carriers(rng, n, split):
    out = []; bal = Balance()
    while len(out) < n:
        if split == 'train':
            c = rng.choice(['UPS Ground', 'FedEx Express', 'DHL Parcel', 'USPS Priority', 'OnTrac', 'Purolator']); mw = rng.choice([30, 31.5, 68, 70]); ml = rng.choice([120, 150, 175, 270]); hz = rng.choice(['no hazardous goods', 'lithium batteries only when installed in equipment', 'hazardous goods with a contract']); cov = rng.sample(['US', 'Canada', 'Mexico', 'Germany', 'France', 'Japan', 'Brazil', 'India'], 4)
            w = round(rng.uniform(mw * .5, mw * 1.5), 1); l = int(rng.uniform(ml * .5, ml * 1.35)); dest = rng.choice(cov if rng.random() < .75 else ['Kenya', 'Norway', 'Peru', 'Vietnam']); batt = rng.random() < .3
            why = 'destination not covered' if dest not in cov else 'over the weight limit' if w > mw else 'over the length limit' if l > ml else 'hazardous goods not accepted' if batt and hz == 'no hazardous goods' else None
            pol = '%s limits: %s kg per parcel, %d cm longest side, %s. Destinations: %s.' % (c, mw, ml, hz, ', '.join(cov)); q = rng.choice(['Will %s take a %s kg parcel, %d cm long%s, to %s?', 'Can I ship with %s: %s kg, %d cm longest side%s, destination %s?']) % (c, w, l, ', containing loose lithium batteries' if batt else '', dest)
            if (batt and hz != 'no hazardous goods') or bal.full(why is None): continue
            true = {x for x, y in [('destination not covered', dest not in cov), ('over the weight limit', w > mw), ('over the length limit', l > ml), ('hazardous goods not accepted', batt and hz == 'no hazardous goods')] if y}
            reasons = ['destination not covered', 'over the weight limit', 'over the length limit', 'hazardous goods not accepted']; g = {'parcel': '%s kg, %d cm, to %s' % (w, l, dest), 'carrier': c, 'accepted': why is None, 'reason': why or 'within all limits', 'max_weight_kg': mw}; vk, wk, gd = 'accepted', 'reason', 'within all limits'
            prose = [lambda f: '%s with %s. %s: %s (weight limit %s kg).' % (f['parcel'], f['carrier'], 'Yes, the carrier accepts it' if f['accepted'] else 'No, the carrier will not take it', f['reason'], f['max_weight_kg']), lambda f: 'The parcel (%s) is %s by %s: %s. Maximum weight is %s kg.' % (f['parcel'], 'accepted' if f['accepted'] else 'refused', f['carrier'], f['reason'], f['max_weight_kg'])]
            res = ' This parcel: %s.' % ('accepted' if why is None else 'refused, ' + why)
        else:
            c = rng.choice(['NordFreight', 'Pacifica Cargo', 'Alpine Post', 'Meridian Lines']); mw = rng.choice([500, 750, 1000]); g_ = rng.choice([300, 360, 419]); zones = rng.sample(['zone A', 'zone B', 'zone C', 'zone D', 'zone E'], 3); L, W, H = rng.randint(60, 160), rng.randint(30, 80), rng.randint(20, 70); girth = L + 2 * (W + H); w = rng.randint(int(mw * .4), int(mw * 1.4)); z = rng.choice(zones if rng.random() < .75 else ['zone F', 'zone G']); cold = rng.random() < .3; cc = rng.random() < .5
            why = 'zone not served' if z not in zones else 'too heavy' if w > mw else 'too large' if girth > g_ else 'no refrigerated service' if cold and not cc else None
            if bal.full(why is None): continue
            pol = '%s serves %s. Pallet weight cap %d kg. Length plus girth cap %d cm. Refrigerated freight: %s.' % (c, ', '.join(zones), mw, g_, 'available' if cc else 'not offered'); q = 'Freight desk: one %s pallet, %d kg, %dx%dx%d cm, going to %s. Does %s run this lane for us?' % ('refrigerated' if cold else 'dry', w, L, W, H, z, c)
            true = {x for x, y in [('zone not served', z not in zones), ('too heavy', w > mw), ('too large', girth > g_), ('no refrigerated service', cold and not cc)] if y}
            reasons = ['zone not served', 'too heavy', 'too large', 'no refrigerated service']; g = {'load': '%d kg to %s' % (w, z), 'can_carry': why is None, 'blocker': why or 'nothing', 'size_measure_cm': girth}; vk, wk, gd = 'can_carry', 'blocker', 'nothing'
            prose = [lambda f: '%s: %s Blocking factor: %s. Length plus girth works out to %d cm.' % (f['load'], 'they can carry it.' if f['can_carry'] else 'they cannot carry it.', f['blocker'], f['size_measure_cm'])]
            res = ' Decision for this pallet: %s.' % ('carry' if why is None else 'decline, ' + why)
        k = kinds(rng, 'verdict_flip', 'verdict_flip', 'verdict_flip', 'wrong_reason'); b = dict(g)
        if k == 'verdict_flip': b[vk] = not g[vk]; b[wk] = rng.choice(reasons) if g[vk] else gd
        if k == 'wrong_reason':
            if g[vk]: continue
            wrong = [x for x in reasons if x not in true]
            if not wrong: continue
            b[wk] = rng.choice(wrong)
        p = pair(q, pol + (res if rng.random() < .55 else ''), g, b, prose, rng, split, k, 'rules_' + split)
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out

def shiprate(rng, n, split):
    out = []
    def bd(d, k):
        while k: d += timedelta(1); k -= d.weekday() < 5
        return d
    while len(out) < n:
        o = date(2026, 1, 1) + timedelta(rng.randint(0, 360))
        if split == 'train':
            cs = rng.sample(['UPS', 'FedEx', 'DHL', 'USPS', 'OnTrac'], rng.choice([2, 3])); w = rng.randint(1, 18); while_ = 0
            if o.weekday() > 4: continue
            card = {c: (rng.randint(6, 16), rng.choice([.8, 1.1, 1.5, 2.0, 2.4]), rng.randint(1, 6)) for c in cs}; quote = {c: (round(b_ + r * w, 2), bd(o, t)) for c, (b_, r, t) in card.items()}
            cheap = min(quote, key=lambda c: quote[c][0]); fast = min(quote, key=lambda c: quote[c][1])
            if len({quote[c][0] for c in cs}) < len(cs) or len({quote[c][1] for c in cs}) < len(cs): continue
            want = rng.choice(['cheapest', 'fastest']); c = cheap if want == 'cheapest' else fast; dd = lambda d: d.strftime('%a %d %b %Y')
            pol = 'Rate card: ' + '; '.join('%s $%d + $%.2f/kg, %d business day%s' % (c_, b_, r, t, 's' if t > 1 else '') for c_, (b_, r, t) in card.items()) + '.'; q = rng.choice(['A %d kg parcel ships on %s. Which carrier is %s, at what price and arriving when?', 'Quote: %d kg, posted %s. Give the %s option with price and delivery date.']) % (w, dd(o), want)
            g = {'shipment': '%d kg on %s' % (w, o), 'carrier': c, 'price': usd(quote[c][0]), 'delivery_date': str(quote[c][1])}; ck, pk, ek = 'carrier', 'price', 'delivery_date'; alt = [x for x in cs if x != c]
            prose = [lambda f: '%s: %s, at %s, arriving %s.' % (f['shipment'], f['carrier'], f['price'], f['delivery_date']), lambda f: 'For %s use %s: %s, delivered by %s.' % (f['shipment'], f['carrier'], f['price'], f['delivery_date'])]; res = ' For this parcel: ' + '; '.join('%s %s, %s' % (c_, usd(p_), d_) for c_, (p_, d_) in quote.items()) + '.'
            other = lambda x: {'shipment': g['shipment'], 'carrier': x, 'price': usd(quote[x][0]), 'delivery_date': str(quote[x][1])}
        else:
            L, W, H = rng.randint(20, 70), rng.randint(15, 50), rng.randint(10, 45); aw = round(rng.uniform(1, 20), 1); dw = round(L * W * H / 5000, 1); bw = max(aw, dw); per = rng.choice([3.2, 4.5, 6.0]); sur = rng.choice([0, 8, 12.5]); cost = round(bw * per + sur, 2); t = rng.randint(2, 9); arr = o + timedelta(t)
            if abs(aw - dw) < .5: continue
            pol = 'Tariff: EUR %.2f per billable kg plus EUR %.2f remote-area charge. Billable weight is the greater of actual weight and L x W x H / 5000. Transit %d calendar days.' % (per, sur, t); q = 'Box of %dx%dx%d cm weighing %.1f kg, collected %s. Cost and arrival, please.' % (L, W, H, aw, o)
            g = {'billable_kg': bw, 'total': 'EUR %.2f' % cost, 'arrives': str(arr)}; prose = [lambda f: 'It will cost %s on %s billable kg and should arrive on %s.' % (f['total'], f['billable_kg'], f['arrives'])]; res = ' Worked result: EUR %.2f, %s.' % (cost, arr); ck, pk, ek = None, 'total', 'arrives'
        k = kinds(rng, 'wrong_price', 'wrong_date', 'wrong_option', 'wrong_option'); b = dict(g)
        if k == 'wrong_option': b = other(rng.choice(alt)) if ck else {'billable_kg': min(aw, dw), 'total': 'EUR %.2f' % round(min(aw, dw) * per + sur, 2), 'arrives': str(arr)}
        elif k == 'wrong_price': v = float(re.sub(r'[^\d.]', '', g[pk])); b[pk] = (usd if ck else lambda x: 'EUR %.2f' % x)(round(v * rng.choice([.6, .75, 1.25, 1.5]), 2))
        elif k == 'wrong_date': b[ek] = str(date.fromisoformat(g[ek]) + timedelta(rng.choice([-3, -2, 2, 3, 7])))
        p = pair(q, pol + (res if rng.random() < .55 else ''), g, b, prose, rng, split, k, 'rules_' + split)
        if k == 'refusal': p['rejected'] = refusal(rng, split, p['prompt'])
        out.append(p)
    return out
if __name__ == '__main__':
    for i, f in dict(RETURN_POLICY_VERIFY=returns, FARE_RULE_VERIFY=fares, CARRIER_SERVICEABILITY=carriers, SHIP_RATE_ETA=shiprate).items():
        print(i, write(i, f(random.Random(1), 2700, 'train'), 'train', 2600), write(i, f(random.Random(2), 440, 'test'), 'test_ind', 400))
