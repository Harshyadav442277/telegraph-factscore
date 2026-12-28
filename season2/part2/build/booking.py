"""Rule-computed pairs for HOTEL_AVAILABILITY and TRAVEL_TRANSIT_LOCK. Train and test differ in record type, wording and answer layout.

    TG_WORK=<dir> python booking.py     writes data to <dir>/lab/data/<INTENT>/{train,test}.jsonl
"""
from common import *

USELESS = ["Please check with the provider for current information.", "This cannot be confirmed without live access to the booking system.",
           "It depends on availability at the time of the request."]


def emit(out, rng, split, q, truth, g, b, prose, k):
    if b == g:
        return
    if split == "test" and rng.random() < .2:
        truth = rng.choice(USELESS)
    p = pair(q, truth, g, b or g, prose, rng, split, k, "rules_" + split)
    if k == "refusal":
        p["rejected"] = refusal(rng, split, q)
    out.append(p)


def pick(rng, *a):
    return "refusal" if rng.random() < .07 else rng.choice(a)


def day(d, split):
    return "%d %s" % (d, MONTHS[2]) if split == "train" else "2027-04-%02d" % d


def hotel(rng, n, split):
    out, bal = [], Balance()
    tr = split == "train"
    names = ["Harbor Point Hotel", "The Larkin Suites", "Cedar Grand Inn", "Juniper Plaza", "Marlowe House Hotel"] if tr else \
            ["Pension Vogel", "Quayside Hostel", "Casa Brisa Guesthouse", "Alte Muehle Lodge"]
    cities = ["Austin", "Denver", "Boston", "Seattle", "Chicago"] if tr else ["Porto", "Ghent", "Graz", "Split"]
    rooms = ["king", "queen", "twin", "studio suite"] if tr else ["double", "single", "family room", "dorm bed"]
    cur = "$" if tr else "EUR "
    money = lambda x: "%s%d" % (cur, x)
    while len(out) < n:
        h, c, room = rng.choice(names), rng.choice(cities), rng.choice(rooms)
        a = rng.randint(2, 22)
        nights = rng.randint(1, 5)
        left = rng.choice([0, 0, 1, 2, 3, 6])
        rate = rng.randrange(79, 420) if tr else rng.randrange(28, 260)
        free = rng.random() < .5
        before = rng.choice([1, 2, 3, 7])
        if bal.full((left > 0, free)):
            continue
        av = left > 0
        cancel = "free until %d days before arrival" % before if free else "non-refundable"
        if tr:
            q = rng.choice(["What %s rooms are open at the %s in %s from %s to %s, at what nightly rate, and are they refundable?",
                            "Availability check: %s room, %s, %s, check-in %s, check-out %s. Rate and cancellation terms?"]) % (room, h, c, day(a, split), day(a + nights, split))
            truth = "Rate feed for %s (%s), %s to %s: %s rooms left: %d. Nightly rate %s. %s." % (h, c, day(a, split), day(a + nights, split), room, left, money(rate), "Cancellation " + cancel)
            if rng.random() < .5:
                truth += " Stay total %s." % money(rate * nights)
            g = {"property": h, "room": room, "available": av, "nightly_rate": money(rate), "stay_total": money(rate * nights), "cancellation": cancel}
            prose = [lambda f: "%s: %s %s room, %s per night, %s in total; %s." % (f["property"], "there is a" if f["available"] else "there is no", f["room"], f["nightly_rate"], f["stay_total"], f["cancellation"]),
                     lambda f: "%s at %s for the %s room. Rate %s a night (%s for the stay), %s." % ("Available" if f["available"] else "Sold out", f["property"], f["room"], f["nightly_rate"], f["stay_total"], f["cancellation"])]
        else:
            q = rng.choice(["Can we get a %s at %s, %s, arriving %s for %d nights? Price and can we cancel?",
                            "Need a %s in %s: %s, from %s, %d nights. Is one free and what does it cost?"])
            q = q % ((room, h, c, day(a, split), nights) if q.startswith("Can") else (room, c, h, day(a, split), nights))
            truth = "Front desk ledger, %s: %s, arrival %s, %d nights. Unsold units %d. Price per night %s. Terms: %s." % (h, room, day(a, split), nights, left, money(rate), cancel)
            g = {"venue": h, "unit": room, "bookable": av, "per_night": money(rate), "whole_stay": money(rate * nights), "cancel_terms": cancel}
            prose = [lambda f: "%s %s at %s. It costs %s a night, %s altogether, and is %s." % ("Yes, you can book the" if f["bookable"] else "No, there is no free", f["unit"], f["venue"], f["per_night"], f["whole_stay"], f["cancel_terms"])]
        k = pick(rng, "availability", "availability", "rate", "cancellation", "total")
        b = dict(g)
        keys = list(g)
        _, _, avk, rk, tk, ck = keys
        other = max(25, rate + rng.choice([-60, -35, -20, -10, 10, 20, 35, 60]))
        if k == "availability":
            b[avk] = not av
        elif k == "rate":
            if other == rate:
                continue
            b[rk], b[tk] = money(other), money(other * nights)
        elif k == "total":
            b[tk] = money(rate * nights + rng.choice([-1, 1]) * rng.choice([rate, 15, 30]))
        elif k == "cancellation":
            b[ck] = "non-refundable" if free else "free until %d days before arrival" % before
        emit(out, rng, split, q, truth, g, b, prose, k)
    return out


def lock(rng, n, split):
    out, bal = [], Balance()
    tr = split == "train"
    hm = lambda m: "%02d:%02d" % divmod(m, 60)
    while len(out) < n:
        code = "".join(rng.choice("ABCDEFGHJKLMNPQRTUVWXYZ23456789") for _ in range(6)) if tr else "%s-%d" % (rng.choice(["RL", "FY", "CO"]), rng.randint(10000, 99999))
        seats = rng.randint(1, 5)
        dep = rng.randrange(300, 1380, 5)
        d = rng.randint(3, 25)
        now = rng.randrange(480, 1200)
        gap = rng.choice([-600, -240, -90, -20, 25, 120, 360])
        exp = max(0, min(1439, now + gap))
        state = rng.choice(["held", "held", "ticketed", "released"])
        live = state == "ticketed" or (state == "held" and exp > now)
        if bal.full(live):
            continue
        until = "no expiry, ticketed" if state == "ticketed" else "%s on %d March" % (hm(exp), d) if tr else "2027-04-%02d %s" % (d, hm(exp))
        status = "ticketed" if state == "ticketed" else "active hold" if live else "expired" if state == "held" else "released"
        if tr:
            q = rng.choice(["Is PNR %s still holding %d seats on the %s departure, and when does the fare hold expire?",
                            "Check record locator %s: do we still have %d seats on the %s flight, and until when?"]) % (code, seats, hm(dep))
            truth = "Reservation system, %s: %d seats, departure %s. Hold type: %s. Hold time limit %s. Time now %s on %d March." % (
                code, seats, hm(dep), {"held": "fare hold", "ticketed": "tickets issued", "released": "cancelled and released"}[state], "%s on %d March" % (hm(exp), d), hm(now), d)
            g = {"pnr": code, "still_held": live, "status": status, "seats": seats if live else 0, "departure": hm(dep), "expires": until}
            prose = [lambda f: "PNR %s: %s, status %s, %d seats on the %s; expiry: %s." % (f["pnr"], "still held" if f["still_held"] else "not held", f["status"], f["seats"], f["departure"], f["expires"])]
        else:
            thing = {"RL": "train", "FY": "ferry", "CO": "coach"}[code[:2]]
            q = rng.choice(["Does booking %s still guarantee our %d places on the %s %s?", "Booking %s, %d places, %s %s: is the guarantee still good and till when?"]) % (code, seats, hm(dep), thing)
            truth = "Booking desk note for %s. Places: %d. Service leaves %s. State: %s. Option runs out 2027-04-%02d %s; checked 2027-04-%02d %s." % (
                code, seats, hm(dep), {"held": "optioned, unpaid", "ticketed": "paid and confirmed", "released": "dropped by the customer"}[state], d, hm(exp), d, hm(now))
            g = {"reference": code, "guaranteed": live, "condition": status, "places": seats if live else 0, "leaves_at": hm(dep), "valid_until": until}
            prose = [lambda f: "%s: %s. It is %s, with %d places on the %s service, valid until %s." % (f["reference"], "Yes, still guaranteed" if f["guaranteed"] else "No, not guaranteed", f["condition"], f["places"], f["leaves_at"], f["valid_until"])]
        k = pick(rng, "verdict", "verdict", "expiry", "seats", "departure")
        b = dict(g)
        _, vk, sk, nk, dk, ek = list(g)
        if k == "verdict":
            b[vk] = not live
            b[sk] = rng.choice(["expired", "released"]) if live else "active hold"
            b[nk] = 0 if live else seats
        elif k == "expiry":
            if state == "ticketed":
                continue
            e2 = (exp + rng.choice([-180, -60, -30, 30, 60, 180])) % 1440
            b[ek] = "%s on %d March" % (hm(e2), d) if tr else "2027-04-%02d %s" % (d, hm(e2))
        elif k == "seats":
            if not live:
                continue
            b[nk] = seats + rng.choice([-1, 1, 2]) or seats + 1
        elif k == "departure":
            b[dk] = hm((dep + rng.choice([-120, -45, 35, 90])) % 1440)
        emit(out, rng, split, q, truth, g, b, prose, k)
    return out


if __name__ == "__main__":
    for intent, f, seed in (("HOTEL_AVAILABILITY", hotel, 11), ("TRAVEL_TRANSIT_LOCK", lock, 23)):
        print(intent, write(intent, f(random.Random(seed), 1700, "train"), "train", 1500), write(intent, f(random.Random(seed + 1), 400, "test"), "test", 300))
