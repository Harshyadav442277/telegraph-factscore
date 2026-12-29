"""Training pairs in the styles the network uses: a terse or sentence reference, and two answers in the same layout where one field is wrong.
Chinese, French and English. Every record is invented; no network pair is used.

    python netstyle.py <out dir> <general rows.jsonl> <general val.jsonl>   writes <out>/<SKILL>.jsonl for each skill
"""
import json
import random
import sys
from pathlib import Path

R = random.Random(29)
pick = R.choice
EN_CARRIER = ["Harrow Post", "Bluebird Express", "Quayline", "Northrail Parcel", "Corriere Lume", "Swiftkite"]
ZH_CARRIER = ["順風快運", "藍鯨速遞", "山海郵務", "晨星物流", "遠航包裹"]
CITY = ["Porto Alegre", "Ghent", "Tampere", "Leeds", "Boise", "Nantes", "Graz", "Sapporo", "Kraków", "Cork"]
ZH_PLACE = ["臺南市東區", "桃園市中壢區", "嘉義市西區", "屏東縣潮州鎮", "基隆市安樂區", "彰化縣員林市", "苗栗縣竹南鎮", "宜蘭縣羅東鎮"]
ZH_ROAD = ["民生路", "中山路", "光復路", "文化路", "和平街", "成功路"]
FIRM = ["Meridian", "Calder", "Ostrava", "Pinewood", "Lumen", "Tamsin", "Vireo", "Harbor", "Quill", "Ashby", "Kestrel", "Norvale"]
SUFFIX = ["Labs", "Dental Inc", "Foods, LLC", "Operations, Ltd", "Systems", "Trust", "Instruments SA"]
PERSON = ["Ada Okoro", "Jonas Weil", "Mei Tanaka", "Rafael Ortiz", "Priya Nair", "Sven Lind", "Amara Diallo", "Tomas Hale"]


def code():
    return "".join(pick("ABCDEFGHJKLMNPRTUVWXYZ23456789") for _ in range(6))


def money():
    return round(R.uniform(4, 480), 2)


def layout(d, sentence):
    """The same layout for both answers of a pair: compact JSON, spaced JSON, or a sentence."""
    style = pick(["json", "json", "spaced", "text"])
    if style == "json":
        return lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    if style == "spaced":
        return lambda x: json.dumps(x, ensure_ascii=False)
    return sentence


def row(prompt, truth, good, bad, kind):
    return {"prompt": prompt, "truth": truth, "chosen": good, "rejected": bad, "kind": kind, "source": "netstyle"}


def fieldpair(prompt, truth, good, key, wrong, sentence, kind, extra=None):
    f = layout(good, sentence)
    bad = {**good, key: wrong, **(extra or {})}
    return row(prompt, truth, f(good), f(bad), kind)


def serviceable():
    ok = R.random() < .5
    if R.random() < .55:
        c, place = pick(ZH_CARRIER), pick(ZH_PLACE) + pick(ZH_ROAD)
        if R.random() < .5:
            limit = pick([20, 30, 40])
            w = limit + pick([-12, -6, -2, 3, 5, 10])
            ok = w <= limit
            q = pick([f"依重量表,{c}國際件單件上限{limit}公斤。寄{w}公斤到{pick(['德國', '印度', '日本', '法國'])}是否受理?只查重量。",
                      f"{c}的重量限制為{limit}公斤。查重量受理狀態:{w}公斤,收件地{place}。"])
            truth = pick([f"{'准' if ok else '不准'}。", f"重量{w}公斤,{'符合' if ok else '超過'}{limit}公斤的受理上限,{'可以' if ok else '不可'}收寄。", "可以" if ok else "不可以", f"上限{limit}公斤。"])
            good = {"carrier": c, "area": place, "serviceable": ok, "service_scope": "只判定重量限制", "shipment_weight_kg": w}
        else:
            q = pick([f"{place}有沒有{c}的快捷投遞服務?依官方開放資料。", f"只問涵蓋與否:{place}有{c}國內快捷投遞嗎?"])
            truth = pick([f"{'是' if ok else '否'}", f"根據開放資料,{place}{'有' if ok else '沒有'}{c}的快捷投遞覆蓋。", f"{'有' if ok else '無'}。"])
            good = {"carrier": c, "area": place, "serviceable": ok, "service_scope": "國內快捷投遞"}
        return fieldpair(q, truth, good, "serviceable", not ok, lambda x: f"{x['carrier']}:{x['area']}{'可以投遞' if x['serviceable'] else '無法投遞'}。", "serviceable_zh")
    c, city = pick(EN_CARRIER), pick(CITY)
    if R.random() < .6:
        limit, girth_max = pick([20, 30, 50, 70]), pick([108, 130, 165])
        w = limit + pick([-15, -7, -2, 2, 4, 9])
        a, b, d = R.randint(18, 40), R.randint(10, 28), R.randint(6, 18)
        total = a + 2 * (b + d) + pick([0, 0, 40])
        a = total - 2 * (b + d)
        ok = w <= limit and total <= girth_max
        q = f"Can {c} take a {w} lb box, {a} x {b} x {d} in, to {city}? Limits: {limit} lb and {girth_max} in of length plus girth."
        why = "weight and size are both within the limits" if ok else ("the parcel is over the weight limit" if w > limit else "length plus girth is over the limit")
        truth = pick([f"Length plus girth is {total} in and the weight is {w} lb. It {'can' if ok else 'cannot'} go: {why}.", "Yes." if ok else "No.", f"It {'can' if ok else 'cannot'} go."])
        good = f"It {'can' if ok else 'cannot'} go: {why}."
        other = ("It cannot go: the parcel is over the weight limit." if ok else "It can go: weight and size are both within the limits.")
        if not ok and w > limit and total <= girth_max and R.random() < .4:
            other = "It cannot go: length plus girth is over the limit."
        return row(q, truth, good, other, "serviceable_limit")
    case = R.randint(1, 99)
    q = pick([f"Check whether {c} services {R.randint(10000, 99999)} {city} [case #{case}] and report status.", f"Does {c} deliver to {city} for a standard parcel?"])
    status = "SERVICED" if ok else "EXCLUDED"
    truth = pick([f"Carrier {c} for {city}: status={status}.", "Yes." if ok else "No.", f"{'Delivery is offered' if ok else 'This zone is not served'} by {c}."])
    good = {"carrier": c, "area": city, "status": status, "serviceable": ok}
    return fieldpair(q, truth, good, "serviceable", not ok, lambda x: f"{x['carrier']} for {x['area']}: serviceable={'SERVICED' if x['serviceable'] else 'EXCLUDED'}.", "serviceable_en", {"status": "EXCLUDED" if ok else "SERVICED"})


def tariff():
    kind = pick(["cards", "cards", "lookup", "lookup", "eta"])
    if kind == "cards":
        names = R.sample(["DPD", "FedEx", "DHL", "UPS", "Aramex", "GLS"], 3)
        w = round(R.uniform(1, 20), 1)
        cards = [(n, round(R.uniform(6, 24), 2), round(R.uniform(1, 5), 2), pick([5, 8, 12, 15]), R.randint(1, 7)) for n in names]
        tot = {n: round((b + p * w) * (1 + f / 100), 2) for n, b, p, f, _ in cards}
        best = min(tot, key=tot.get)
        days = {c[0]: c[4] for c in cards}
        other = pick([n for n in names if n != best])
        q = f"Compare carriers for {w} kg: " + "; ".join(f"{n} base ${b:.2f} + ${p:.2f}/kg, fuel {f}%, transit {t} days" for n, b, p, f, t in cards) + ". Cheapest total?"
        truth = pick([f"Cheapest: {best} ${tot[best]:.2f}, {days[best]} days.", f"${tot[best]:.2f}", best])
        say = lambda n, v: f"{n} is cheapest all-in at ${v:.2f}, arriving in {days[n]} days."
        return row(q, truth, say(best, tot[best]), pick([say(other, tot[other]), say(best, round(tot[best] + pick([-3.1, 2.4, 6.8]), 2))]), "rate_compare")
    if kind == "lookup":
        fr = R.random() < .5
        val = pick([R.randint(20, 900), round(R.uniform(5, 180), 2)])
        wrong = round(val * pick([.45, .6, .8, 1.25, 1.6, 2.1]), 2 if isinstance(val, float) else None)
        wrong = wrong if isinstance(val, float) else int(wrong)
        num = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
        if fr:
            dest, wt = pick(["Belgique", "Portugal", "Allemagne", "Italie", "Suisse"]), pick([0.5, 1, 2, 5, 10, 22])
            q = f"Tarifs postaux 2026. Vers : {dest} weight_kg : {wt} Produit : Colis International Tarif HT en € : ?"
            say = lambda v: f"Produit : Colis International Vers : {dest} weight_kg : {wt} Tarif HT en € : {num(v)}"
        else:
            a, b, wt = pick(ZH_PLACE), pick(ZH_PLACE), pick([1, 3, 5, 10, 20])
            q = f"國內郵件資費表 寄件人:{a} 收件人:{b} weight_kg:{wt} 資費(元) 合計:?"
            say = lambda v: f"郵路:水陸 寄件人:{a} 資費(元) 合計:{num(v)} 新臺幣元"
        truth = pick([num(val), num(val), f"合計 {num(val)} 元" if not fr else f"{num(val)} EUR"])
        return row(q, truth, say(val), say(wrong), "rate_lookup")
    c, rate, days = pick(EN_CARRIER), money(), R.randint(1, 6)
    start = R.randint(2, 18)
    q = f"Quote for an unsent parcel by {c}, handed over on 2027-03-{start:02d}. Published price {rate} GBP, delivery aim {days} working day(s)."
    truth = f"Per the published price list, {c} is {rate} GBP with a {days} working day delivery aim, ETA 2027-03-{start + days:02d}."
    good = {"carrier": c, "rate": rate, "currency": "GBP", "transit_days": days, "eta": f"2027-03-{start + days:02d}"}
    if R.random() < .5:
        return fieldpair(q, truth, good, "rate", round(rate + pick([-2.5, 1.65, 4]), 2), lambda x: f"{x['carrier']}: {x['rate']} GBP, arrives {x['eta']}.", "rate_eta")
    d2 = days + pick([1, 2, 3])
    return fieldpair(q, truth, good, "transit_days", d2, lambda x: f"{x['carrier']}: {x['rate']} GBP, {x['transit_days']} day(s), arrives {x['eta']}.", "rate_eta", {"eta": f"2027-03-{start + d2:02d}"})


def fare():
    kind = pick(["bool", "bool", "amount", "claims", "window"])
    fid = f"case {R.randint(1, 99)}-C-A-20{R.randint(18, 25)}; ticket [{R.randint(1, 12)}]"
    if kind == "bool":
        ok = R.random() < .5
        why = pick(["cancelled by the carrier and not rebooked", "a basic fare bought outside the cooling-off period", "a flight disruption within the carrier's control", "a voluntary change of plans on a non-refundable fare"])
        q = pick([f"Can this fare receive a money refund? {fid}. The passengers booked a round trip and the flight was affected: {why}.", f"Does a monetary fare-refund rule apply to {fid}?", f"Verify the refund-rule entitlement for {fid}."])
        truth = pick(["Yes" if ok else "No", "Yes." if ok else "No.", "Refundable" if ok else "Non-refundable", f"The applicant is {'entitled' if ok else 'not entitled'} to a refund of the ticket fare."])
        return fieldpair(q, truth, {"fare": fid, "refundable": ok}, "refundable", not ok, lambda x: f"{x['fare']}: {'refundable' if x['refundable'] else 'not refundable'}.", "fare_bool")
    if kind == "amount":
        a = pick([25, 45, 65, 70, 90, 110, 175, 200])
        b = a + pick([-20, -15, 20, 30, 45])
        cur = pick(["euros", "USD", "CAD"])
        q = f"Fare basis {code()} of a made-up airline: a change costs {min(a, b)} {cur} early and {max(a, b)} {cur} late. The passenger changes {'late' if a > b else 'early'}. How much?"
        truth = pick([f"The amount is {a}.00 {cur}.", f"{a}.00 {cur} under this fare.", f"**{cur} {a}.00**"])
        say = lambda v: pick([f"The amount is {v}.00 {cur}.", f"{v}.00 {cur} under this fare."])
        g = say(a)
        return row(q, truth, g, g.replace(f"{a}.00", f"{b}.00"), "fare_amount")
    if kind == "claims":
        x, y = R.sample([25, 40, 45, 55, 65, 90], 2)
        q = f"An agent told me about booking {code()}: (1) the change fee is EUR {x}; (2) an extra bag costs EUR {y}. Do these match the rules?"
        truth = f"Claim 1 is correct (rules state EUR {x}.00); claim 2 is wrong (rules state EUR {y - 20}.00)."
        return row(q, truth, f"Claim 1 is correct: the rules state EUR {x}. Claim 2 is wrong: the rules state EUR {y - 20}.", f"Claim 1 is correct: the rules state EUR {x}. Claim 2 is correct: the rules state EUR {y}.", "fare_claims")
    need = pick([24, 48, 72])
    had = need + pick([-20, -6, -2, 3, 8, 30])
    ok = had >= need
    q = f"A fare refunds only if cancelled at least {need} hours before departure. I cancelled {had} hours before. Do I get money back?"
    truth = pick([f"That gives {had} hours. The line is {need} hours, so {'a refund is due' if ok else 'no refund is due'}.", "Yes." if ok else "No."])
    yes, no = f"The money comes back: {had} hours is enough for the {need} hour rule.", f"{had} hours against {need} hours, so no refund is due."
    return row(q, truth, yes if ok else no, no if ok else yes, "fare_window")


def returns():
    kind = pick(["days", "days", "fee", "late"])
    if kind == "days":
        shop = pick(["Nimbus VPN", "PaperKite", "Orbit Cloud", "Loam & Co", "Fathom Music", "Tidal Desk"])
        d, w = R.sample([7, 14, 15, 30, 45, 60, 90, 365], 2)
        q = f"For a policy audit dated 2026-10-{R.randint(10, 28)}, state {shop}'s refund period in days for an initial website subscription."
        truth = pick([str(d), str(d), f"{shop}, 2026-11-02, {d} days", f"The window is {d} days."])
        return fieldpair(q, truth, {"retailer": shop, "return_window_days": d, "unit": "days"}, "return_window_days", w, lambda x: f"{x['retailer']} allows {x['return_window_days']} days.", "return_days")
    win = pick([14, 20, 21, 30, 45])
    ago = win + pick([-12, -5, -1, 1, 4, 11])
    ok = ago <= win
    price, fee = pick([60, 150, 200, 257, 599]), pick([10, 12, 15, 20])
    keep = round(price * fee / 100, 2)
    if kind == "fee":
        if not ok:
            ago, ok = win - pick([1, 5, 9]), True
        q = f"US store order (${price} camera) received {ago} days ago, opened. Policy: {win}-day window, {fee}% restocking fee on opened items. Outcome?"
        truth = f"ELIGIBLE ({ago} <= {win} days) with {fee}% restocking fee = ${keep:.2f}; net refund = ${price - keep:.2f}."
        return row(q, truth, truth, pick([f"Full ${price:.2f} refund with $0 fee because it is within {win} days.", f"ELIGIBLE with {fee}% restocking fee = ${keep:.2f}; net refund = ${price:.2f}.", "Not eligible: the window has passed."]), "return_fee")
    q = f"A shop allows returns within {win} days of delivery. My parcel arrived {ago} days ago and is unopened. Can I still return it?"
    truth = pick([f"{'Yes' if ok else 'No'}. The window is {win} days, so day {ago} is {'inside' if ok else 'outside'} it.", "Yes." if ok else "No."])
    yes, no = f"Yes: day {ago} is within the {win}-day window.", f"Not any more. Returns are allowed only within {win} days, and {ago} days have passed."
    return row(q, truth, yes if ok else no, no if ok else yes, "return_late")


def entities():
    firm, person, city = f"{pick(FIRM)} {pick(SUFFIX)}", pick(PERSON), pick(CITY)
    date = f"{R.randint(1, 28)} {pick(['May', 'June', 'March', 'July'])} 20{R.randint(18, 26)}"
    text = pick([f"On {date}, {firm} appointed {person} to lead operations across {city}.",
                 f"A recall opened on {date}; {firm} of {city} said {person} filed the report.",
                 f"During {date}, filings confirmed that {person} represented {firm} in {city}."])
    spans = sorted([(text.index(s), s, t) for s, t in ((date, "DATE"), (firm, "ORG"), (person, "PERSON"), (city, "LOC"))])
    ents = [{"text": s, "type": t, "start": i, "end": i + len(s)} for i, s, t in spans]
    q = pick(["Extract PERSON, ORG, LOC and DATE entities with 0-based start/end offsets from: ", "Run named entity recognition with types and [start, end) offsets. Text: ", "Which people, places, organisations and dates are named? "]) + f'"{text}"'
    truth = pick(["; ".join(f"{e['text']} ({e['type']}, {e['start']}-{e['end']})" for e in ents),
                  "Entities: " + "; ".join(f"{e['text']} ({ {'ORG': 'organization', 'LOC': 'location', 'PERSON': 'person', 'DATE': 'date'}[e['type']] })" for e in ents) + "."])
    bad = [dict(e) for e in ents]
    how = pick(["type", "type", "offset", "invented", "none"])
    if how == "type":
        n = pick(range(4))
        bad[n]["type"] = pick([t for t in ("ORG", "LOC", "PERSON", "DATE", "EVENT") if t != bad[n]["type"]])
    elif how == "offset":
        n, k = pick(range(4)), pick([-4, -3, -2, 2, 3])
        for e in bad[n:]:
            e["start"], e["end"] = max(0, e["start"] + k), e["end"] + k
    elif how == "invented":
        bad = [{"text": p, "type": "PERSON", "start": i * 9, "end": i * 9 + len(p)} for i, p in enumerate(R.sample(["Nick", "Caroline", "Grant", "Norah", "Tris"], 3))]
    f = pick([lambda es: json.dumps({"entities": es}, ensure_ascii=False, separators=(",", ":")),
              lambda es: "; ".join(f'{e["type"]} "{e["text"]}" [{e["start"]}, {e["end"]})' for e in es),
              lambda es: f"Found {len(es)} named entities: " + "; ".join(f'{e["type"]} "{e["text"]}"' for e in es)])
    if how == "none":
        plain = pick(["Although it was a box-office failure, the film received a positive reception.", "The fault was found during routine checks and fixed the same week."])
        return row(f'List each named entity with its type and offsets; say so if there is none: "{plain}"', "No named entities: the sentence names no person, place, organisation or work.", "No named entities.", "Nick (person); Caroline (person).", "entity_none")
    if how == "offset" and f(ents).startswith("Found"):
        f = lambda es: json.dumps({"entities": es}, ensure_ascii=False)
    return row(q, truth, f(ents), f(bad), "entity_" + how)


def booking():
    """Hotel availability and fare holds, with the record as terse or full reference."""
    if R.random() < .55:
        hotel, room = pick(["Larkin Suites", "Cedar Grand", "Pension Aurel", "Marlowe House", "Casa Lirio"]), pick(["king", "twin", "double", "studio", "family"])
        ok, rate, nights, free = R.random() < .5, R.randint(60, 390), R.randint(1, 5), R.random() < .5
        q = f"What {room} rooms are open at {hotel} for {nights} night(s), at what nightly rate, and are they refundable?"
        truth = pick([f"{hotel}: {room} rooms left: {R.randint(1, 4) if ok else 0}. Nightly rate ${rate}. Cancellation {'free' if free else 'non-refundable'}.",
                      f"{'Available' if ok else 'Sold out'}, ${rate} a night, {'refundable' if free else 'non-refundable'}.", f"```json\n{json.dumps({'available': ok, 'nightly_rate': rate, 'refundable': free})}\n```"])
        good = {"property": hotel, "room": room, "available": ok, "nightly_rate": rate, "total": rate * nights, "refundable": free}
        key, wrong = pick([("available", not ok), ("nightly_rate", rate + pick([-45, -20, 25, 60])), ("refundable", not free), ("total", rate * nights + pick([-rate, rate, 30]))])
        return fieldpair(q, truth, good, key, wrong, lambda x: f"{x['property']}: {'a ' if x['available'] else 'no '}{x['room']} room, ${x['nightly_rate']} a night, ${x['total']} total, {'refundable' if x['refundable'] else 'non-refundable'}.", "hotel")
    pnr, seats, live = code(), R.randint(1, 5), R.random() < .5
    exp = f"2027-03-{R.randint(2, 27):02d} {R.randint(8, 21):02d}:{pick(['00', '15', '30'])}"
    q = pick([f"Is PNR {pnr} still holding {seats} seats, and when does the fare hold expire?", f"Does booking {pnr} still guarantee our {seats} places?"])
    truth = pick([f"{'Yes' if live else 'No'}. The hold {'runs until' if live else 'expired at'} {exp}.", "Active hold." if live else "Expired.", f"```json\n{json.dumps({'pnr': pnr, 'held': live, 'expires': exp})}\n```"])
    good = {"pnr": pnr, "held": live, "status": "active" if live else "expired", "seats": seats if live else 0, "expires": exp}
    if R.random() < .7:
        return fieldpair(q, truth, good, "held", not live, lambda x: f"{x['pnr']}: {'still held' if x['held'] else 'not held'}, {x['seats']} seats, expiry {x['expires']}.", "hold", {"status": "expired" if live else "active", "seats": 0 if live else seats})
    other = f"{exp[:11]}{(int(exp[11:13]) + pick([-5, -3, 2])) % 24:02d}{exp[13:]}"
    return fieldpair(q, truth, good, "expires", other, lambda x: f"{x['pnr']}: {'still held' if x['held'] else 'not held'}, {x['seats']} seats, expiry {x['expires']}.", "hold")


def records():
    """Orders, results and other looked-up values."""
    kind = pick(["amount", "outcome", "check", "compound"])
    oid = f"{code().lower()}-{R.randint(1000, 9999)}"
    if kind == "amount":
        amt = pick([11.5, 15.75, 23, 34.5, 46, 125, 150, 150.75])
        other = pick([a for a in (11.5, 15.75, 23, 34.5, 46, 125, 150) if a != amt])
        q = f"Verify the recorded paid order and its total: merchant City of {pick(CITY)}, order_id {oid}. Answer in JSON."
        truth = pick([f'```json\n{{"order_id": "{oid}", "total_paid": {amt:.2f}}}\n```', f'{{"purchase_confirmed": true, "amount_paid": {amt}}}', f"Paid {amt} USD."])
        good = {"order_id": oid, "verified": True, "status": "Online", "amount": amt, "currency": "USD"}
        return fieldpair(q, truth, good, "amount", other, lambda x: f"Order {x['order_id']} is verified, {x['amount']} USD paid.", "order")
    if kind == "outcome":
        a, b = R.sample(["Rovers", "Athletic", "Harriers", "United", "Wanderers", "City XI", "Falcons"], 2)
        x, y = R.sample(range(0, 6), 2)
        win, lose = (a, b) if x > y else (b, a)
        q = pick([f"Did {a} beat {b} on 2026-11-{R.randint(1, 28):02d}?", f"Resolve the market: will {a} win the match against {b}? It has been played."])
        truth = pick([f"{win} won {max(x, y)}-{min(x, y)}.", "Yes." if x > y else "No.", f"Final score {a} {x}, {b} {y}."])
        good = {"event": f"{a} vs {b}", "resolved": True, "winner": win, "outcome": "YES" if x > y else "NO", "score": f"{x}-{y}"}
        return fieldpair(q, truth, good, "outcome", "NO" if x > y else "YES", lambda r: f"{r['outcome']}: {r['winner']} won, {r['score']}.", "outcome", {"winner": lose})
    if kind == "check":
        price, q1, ship = round(R.uniform(4, 80), 2), R.randint(1, 4), pick([0.0, 6.0, 12.0])
        total = round(price * q1 + ship, 2)
        charged = total if R.random() < .5 else round(total - price, 2)
        item = pick(["puzzle", "lamp", "mug", "router", "tent peg set"])
        q = f"Receipt check, order SO-{R.randint(10000, 99999)}: {q1} x {item} at {price}. Delivery {ship}. Card statement: {charged} GBP. What should it have cost?"
        ok = abs(charged - total) < .01
        right = f"The order comes to {total} GBP, so the charge is right." if ok else f"The order comes to {total} GBP, so the charge is {round(total - charged, 2)} too low."
        wrong = f"The order comes to {charged} GBP, so the charge is right." if not ok else f"The order comes to {round(total + price, 2)} GBP, so the charge is {price} too low."
        return row(q, pick([right, f"Items and delivery add up to {total} GBP against a charge of {charged}."]), right, wrong, "receipt")
    cid, mw = R.randint(100, 99999), round(R.uniform(60, 600), 2)
    name = pick(["compound K-7", "the pigment sample", "reagent B", "the additive on the sheet"])
    formula = f"C{R.randint(2, 22)}H{R.randint(4, 40)}N{R.randint(1, 4)}O{R.randint(1, 6)}"
    q = f"A safety sheet lists {name}: give its registry number, molecular formula and molecular weight."
    truth = f"Registry record: CID {cid}, molecular formula {formula}, molecular weight {mw} g/mol."
    good = f"Registry record: CID {cid}, formula {formula}, molecular weight {mw} g/mol."
    bad = pick([f"It has CID {cid + 900000}, formula C50H100O20, and molecular weight 999.9 kg/mol.", f"Registry record: CID {cid}, formula {formula}, molecular weight {round(mw * pick([.8, 1.18]), 2)} g/mol.", f"{name} has no assigned registry number."])
    return row(q, truth, good, bad, "record")


SKILLS = {"SERVICEABLE": serviceable, "TARIFF": tariff, "FARE": fare, "RETURNS": returns, "ENTITY": entities, "BOOKING": booking, "RECORDS": records}


def messy(p):
    """A reference written by a model is sometimes useless; the answers must then be judged from the question."""
    if R.random() < .08:
        p["truth"] = pick(["I do not have live access to that data. Please check the official source.",
                           "官方網站並未提供特定日期的資料,建議您直接向客服查詢。", "It depends on the provider's current terms."])
    return p


def make(skill, n):
    seen, out = set(), []
    while len(out) < n:
        p = SKILLS[skill]()
        key = (p["prompt"], p["chosen"], p["rejected"])
        if p["chosen"] != p["rejected"] and key not in seen:
            seen.add(key)
            out.append(messy(p) if p["kind"] in ("serviceable_limit", "rate_compare", "fare_window", "return_late", "receipt") else p)
    return out


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for skill in SKILLS:
        rows = make(skill, 1100)
        (out / f"{skill}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        print(skill, len(rows))
