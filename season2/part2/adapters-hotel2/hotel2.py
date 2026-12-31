"""Rows that ask which room types are still free from total, taken and blocked counts, plus quoted-rate lookups. Every record is invented.

    python hotel2.py <out dir>      writes count_train.jsonl, quote_train.jsonl and count_test.jsonl

The test rows use properties and question wordings that the training rows never use.
"""
import json
import random
import sys
from pathlib import Path

TYPES = ["single", "double", "twin", "king", "queen", "suite", "family", "studio"]
CUR = ["EUR", "USD", "GBP", "CHF", "SGD", "INR", "JPY"]
TRAIN_HOTELS = ["Lantern House", "The Alder Inn", "Pousada Marfim", "Juniper Court", "Riverside Arms", "Casa Oleandro", "Nordhavn Stay", "Saffron Gate",
                "The Copper Finch", "Auberge des Tilleuls", "Kestrel Lodge", "Blue Heron Rooms", "Hotel Vantaa Park", "Marigold Residency"]
TEST_HOTELS = ["Granite Bay House", "The Wren Hotel", "Posada del Molino", "Sorrel Gardens", "Ferry Point Inn", "Linden Quarter Suites"]
CITIES = ["Ljubljana", "Valparaíso", "Tartu", "Kochi", "Galway", "Sibiu", "Hobart", "Ghent", "Kanazawa", "Tbilisi", "Arequipa", "Split", "Windhoek", "Da Nang"]
# (question opening, how the counts are introduced)
TRAIN_ASK = [
    ("Which rooms can I still reserve at {h} in {c} from {d} for {n} nights, and on what terms?", "Inventory (units / taken / blocked): "),
    ("{h}, {c}: is anything left for {d}, {n} nights? Give rate and refund rule for each type that has space.", "The feed lists capacity, reserved and closed per type: "),
    ("I need a room at {h} ({c}) arriving {d}, staying {n} nights. What is actually available, and at what price?", "Counts are all rooms, sold rooms, rooms under maintenance: "),
    ("Check vacancy at {h} for a {n}-night stay starting {d}.", "Per type: stock, occupied, offline. "),
    ("For {d} ({n} nights), list the bookable categories at {h}, {c}, with nightly price and cancellation policy.", "Property data as total-occupied-blocked: "),
    ("帮我查一下{c}的{h}，{d}入住{n}晚，哪些房型还有空房？价格和取消规则是什么？", "房间数（总数/已订/停用）："),
    ("Reste-t-il des chambres à {h} ({c}) à partir du {d} pour {n} nuits ? Indiquez le tarif et les conditions.", "Stock (total / réservées / hors service) : "),
]
TEST_ASK = [
    ("Could a traveller still get a room at {h}, {c}, from {d} for {n} nights? State which categories, their rate and refund terms.", "Figures shown as rooms held, rooms let, rooms withdrawn: "),
    ("Availability request: {h} ({c}), check-in {d}, length {n}. What remains open?", "Each category has a room total, a number already sold and a number shut: "),
    ("What is free at {h} on {d} if we stay {n} nights, and what would each night cost?", "Allocation / bookings / out of use by category: "),
]
TERMS = ["free cancellation until {k} days before", "free cancellation until {k} hours before", "non-refundable", "first night charged if cancelled",
         "half the stay charged if cancelled", "pay at the property, cancel any time"]


def record(R, hotels):
    """A property with two to four room types; free = total - taken - blocked. Usually at least one type is full and one is not."""
    types = R.sample(TYPES, R.choice([2, 3, 3, 3, 4]))
    rooms = []
    want_full = R.randrange(len(types)) if R.random() < .85 else None
    want_open = R.choice([i for i in range(len(types)) if i != want_full]) if R.random() < .93 else None
    for i, t in enumerate(types):
        total = R.randint(3, 20)
        free = 0 if i == want_full or want_open is None else R.randint(1, min(6, total)) if i == want_open else R.choice([0, 0, 1, 2, 3])
        free = min(free, total)
        blocked = R.randint(0, min(3, total - free))
        term = R.choice(TERMS).format(k=R.choice([1, 2, 3, 5, 7, 14, 24, 48]))
        rooms.append({"type": t, "total": total, "taken": total - free - blocked, "blocked": blocked, "free": free, "price": R.randint(48, 620), "term": term})
    return R.choice(hotels), R.choice(CITIES), R.choice(CUR), rooms


def answer_style(R, cur):
    """One layout used for both answers of a pair."""
    kind = R.randrange(5)

    def show(items):
        if not items:
            return R_EMPTY[kind]
        if kind == 0:
            return "Still bookable: " + "; ".join(f"{x['type']} ({x['price']} {cur} per night; {x['term']})" for x in items) + "."
        if kind == 1:
            return "\n".join(f"- {x['type']}: {cur} {x['price']}/night, {x['term']}" for x in items)
        if kind == 2:
            return json.dumps({"available": [{"room": x["type"], "nightly": x["price"], "currency": cur, "policy": x["term"]} for x in items]}, ensure_ascii=False)
        if kind == 3:
            return " and ".join(f"the {x['type']} room at {x['price']} {cur} a night ({x['term']})" for x in items).capitalize() + (" is available." if len(items) == 1 else " are available.")
        return "You can book " + ", ".join(f"{x['type']} for {x['price']} {cur}, {x['term']}" for x in items) + "."
    return show


R_EMPTY = ["Still bookable: nothing.", "- no room type has space", '{"available": []}', "No room type is available.", "You can book nothing; every type is full."]


def reference(R, rooms, cur):
    open_ = [x for x in rooms if x["free"]]
    counts = ", ".join(f"{x['type']} {x['free']}" for x in rooms)
    offers = "; ".join(f"{x['type']} at {x['price']} {cur}, {x['term']}" for x in open_) or "nothing"
    u = R.random()
    if u < .34:
        return f"Vacancies: {counts}. Bookable: {offers}."
    if u < .54:
        return f"Bookable: {offers}. A type has space only if rooms remain after taking away sold and blocked ones; that leaves {counts}."
    if u < .68:
        return f"Rooms left by type: {counts}."
    if u < .84:
        return f"Only these have space: {', '.join(x['type'] for x in open_)}." if open_ else "Every room type is full."
    if u < .92:
        return "Subtract the sold and the blocked rooms from the total; a type with nothing left cannot be booked."
    return ""


def wrong_list(R, rooms):
    """One way of getting the availability wrong: returns the listed room types of a bad answer."""
    open_ = [x for x in rooms if x["free"]]
    full = [x for x in rooms if not x["free"]]
    ways = []
    if open_ and full:
        ways += ["swap"] * 4 + ["add"] * 3
    if len(open_) > 1:
        ways += ["drop"] * 2
    if open_:
        ways += ["price", "term", "none"]
    if not open_:
        ways = ["add"]
    way = R.choice(ways)
    items = [dict(x) for x in open_]
    if way == "swap":
        items[R.randrange(len(items))] = dict(R.choice(full))
    elif way == "add":
        items.insert(R.randrange(len(items) + 1), dict(R.choice(full)))
    elif way == "drop":
        items.pop(R.randrange(len(items)))
    elif way == "none":
        return []
    elif way == "price":
        i = R.randrange(len(items))
        others = [x["price"] for x in rooms if x["price"] != items[i]["price"]]
        items[i]["price"] = R.choice(others) if others else items[i]["price"] + 17
    else:
        i = R.randrange(len(items))
        items[i]["term"] = R.choice([t.format(k=R.choice([1, 2, 7, 48])) for t in TERMS if not items[i]["term"].startswith(t[:12])])
    return items


def count_row(R, hotels, asks):
    h, c, cur, rooms = record(R, hotels)
    ask, lead = R.choice(asks)
    d, n = f"2027-{R.randint(1, 9):02d}-{R.randint(1, 28):02d}", R.randint(2, 7)
    sep = R.choice(["/", "/", "-"])
    body = "; ".join(f"{x['type']} {x['total']}{sep}{x['taken']}{sep}{x['blocked']}, {x['price']} {cur}, {x['term']}" for x in rooms)
    prompt = f"{ask.format(h=h, c=c, d=d, n=n)} {lead}{body}."
    show = answer_style(R, cur)
    good = show([x for x in rooms if x["free"]])
    while True:
        bad = show(wrong_list(R, rooms))
        if bad != good:
            break
    return {"prompt": prompt, "truth": reference(R, rooms, cur), "chosen": good, "rejected": bad, "kind": "room_count"}


def quote_row(R):
    """A dated rate lookup whose reference states the price; the wrong answer quotes another price."""
    h, c, cur = R.choice(TRAIN_HOTELS), R.choice(CITIES), R.choice(CUR)
    seen, stay = f"2026-{R.randint(8, 12):02d}-{R.randint(1, 28):02d}", f"2027-{R.randint(1, 6):02d}-{R.randint(1, 27):02d}"
    price = R.choice([float(R.randint(55, 760)), round(R.uniform(55, 760), 2)])
    other = float(R.randint(55, 760)) if R.random() < .5 else round(price * R.choice([.72, .9, .97, 1.03, 1.1, 1.35]), 2)
    other = other if abs(other - price) > .5 else price + 23
    prompt = R.choice([f"What nightly rate did the {seen} rate check record for {h}, {c}, for one night from {stay}?",
                       f"Look up the stored quote for {h} ({c}): arrival {stay}, one night, captured {seen}. What was the price per night?",
                       f"From the saved search of {seen}, was {h} in {c} offered for {stay}, and at what cash rate?"])
    truth = R.choice([f"{h}, stay {stay}, seen {seen}: offered at {cur} {price:.2f} per night.", f"Offered. Rate {price:.2f} {cur}.",
                      f"The stored quote is {cur} {price:.2f} a night."])
    layout = R.choice(["{h}: offered on {s} at {cur} {p:.2f} per night (seen {o}).", "Nightly quote {p:.2f} {cur}; available in that search: yes.",
                       '{{"hotel": "{h}", "stay": "{s}", "observed": "{o}", "available": true, "nightly": {p:.2f}, "currency": "{cur}"}}'])
    good, bad = (layout.format(h=h, s=stay, o=seen, cur=cur, p=p) for p in (price, other))
    return {"prompt": prompt, "truth": truth, "chosen": good, "rejected": bad, "kind": "rate_quote"}


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    R, T, Q = random.Random(3011), random.Random(5099), random.Random(77)
    sets = {"count_train": [count_row(R, TRAIN_HOTELS, TRAIN_ASK) for _ in range(1900)],
            "quote_train": [quote_row(Q) for _ in range(300)],
            "count_test": [count_row(T, TEST_HOTELS, TEST_ASK) for _ in range(300)]}
    for name, rows in sets.items():
        (out / f"{name}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8", newline="\n")
        print(name, len(rows))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
