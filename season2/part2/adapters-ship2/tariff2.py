"""Parcel tariff pairs from published tables: the right price for a destination and weight against a wrong one.

    python -I tariff2.py <dir with the downloaded files> <out dir>     writes fr_train, fr_test, tw_train and tw_test .jsonl

French rows come from La Poste's business tariffs 2026 (data.laposte.fr, Licence Ouverte 2.0). The record layout copies the public
dataset's field names, as the network's questions do. References are mostly absent or an unrelated number, so the price has to be known.
"""
import csv
import json
import random
import sys
from pathlib import Path

PRICE_COLUMNS = ["Tarif HT en €", "Tarif HT en € avec signature", "Tarif HT en € avec signature / livraison par code sécurisé"]
TITLE = "Tarifs postaux Entreprises et Collectivites 2026"
HREF = "https://data.laposte.fr/data-fair/api/v1/datasets/tarifs-postaux-entreprises-et-collectivites-2026"


def french(src):
    """(destination, low g, high g, price) for the outbound international home-delivery parcel."""
    cells = {}
    with open(Path(src) / "laposte_lines.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            col = "Poids max (en g) avec supplément "
            if r["Produit"] != "Colissimo Domicile International" or r["Au départ de"] != "France Métropolitaine" or not r[col]:
                continue
            price = next((r[c] for c in PRICE_COLUMNS if r.get(c)), None)
            if price:
                key = (r["Vers"].replace("‑", "-"), int(r["Poids min (en g)"] or 0), int(r[col]))
                cells.setdefault(key, float(price))
    return [(*k, v) for k, v in sorted(cells.items())]



# Taiwan Post home delivery, NT$, read 31 December 2026 from post.gov.tw (express: ID=2010103, parcel: ID=2030103).
SAME, OTHER = "同縣市", "不同縣市"
EXPRESS = {SAME: [(.25, 80), (1, 100), (5, 130), (10, 170), (15, 210), (20, 250)], OTHER: [(.25, 120), (1, 150), (5, 190), (10, 250), (15, 320), (20, 400)]}
PARCEL = {SAME: [(5, 70), (10, 90), (15, 110), (20, 135)], OTHER: [(5, 80), (10, 100), (15, 120), (20, 145)]}


def declared(src):
    """(upper amount, fee) bands for declared non-legal-tender items, from the published CSV."""
    with open(Path(src) / "tw_special1.csv", encoding="utf-8-sig", newline="") as f:
        return [(int(r["級距上限"]), int(r["資費（元）"])) for r in csv.DictReader(f) if r["資費種類"] == "非法定紙幣報值"]


def taiwan(R, fees):
    """One question as (field list, right total, wrong total)."""
    region = R.choice([SAME, OTHER])
    express = R.random() < .4
    top, base = R.choice(EXPRESS[region] if express else (PARCEL[region][:1] * 4 + PARCEL[region]))
    w = top if R.random() < .85 or top <= 1 else top - R.choice([.5, 1, 2])
    fields = [("title", "中華郵政國內郵件資費表"), ("區域", region), ("weight_kg", f"{w:g} kg"), ("細分類", "一般快捷" if express else "一般包")]
    amount = 0
    fee = 0
    if not express:
        upper, fee = R.choice(fees)
        amount = upper if R.random() < .8 else upper - R.randint(1, 800)
        fields += [("資費種類", "非法定紙幣報值"), ("非法定紙幣報值 金額(元)", str(amount))]
    good = base + fee
    others = [v for t in (EXPRESS if express else PARCEL).values() for _, v in t if v != base]
    bad = good + R.choice([-1, 1]) * R.choice([2, 4, 4, 8, 10, 20]) if R.random() < .6 else R.choice(others) + fee
    return fields, str(good), str(bad if bad != good and bad > 0 else good + 4)

def taiwan_pair(R, fees):
    """The same question as a full record, answered by echoing the record with the total filled in."""
    fields, good, bad = taiwan(R, fees)
    places = ["臺北市中正區 (100003)", "臺中市中區 (400700)", "臺南市東區 (701001)", "新竹市東區 (300001)", "花蓮縣花蓮市 (970001)", "高雄市苓雅區 (802001)"]
    express = ("細分類", "一般快捷") in fields
    extra = [("交寄處所/寄遞方式", "郵局/按址投遞"), ("郵路", "水陸"), ("寄件人", R.choice(places)), ("收件人", R.choice(places)),
             ("資費種類", "普通資費") if express else ("一般包 生效日期", "2008-09-26"),
             ("一般快捷 生效日期", "2007-02-01") if express else ("資費種類 生效日期", "2004-01-06"), ("fetched_at", "2026-11-11")]
    base = fields + [x for x in extra if R.random() < .75]
    ask = base + [("資費(元) 合計", "?")]
    R.shuffle(ask)
    echo = base[:]
    R.shuffle(echo)
    at = R.randint(0, len(echo))

    def answer(total):
        rows = [f"{k}:{v}" for k, v in echo]
        rows.insert(at, f"資費(元) 合計:{total} 新臺幣元")
        return " ".join(rows)
    u = R.random()
    truth = "" if u < .4 else str(R.choice([R.randint(20, 600), R.randint(2, 40) * 5])) if u < .92 else good
    return {"prompt": " ".join(f"{k}:{v}" for k, v in ask), "truth": truth, "chosen": answer(good), "rejected": answer(bad), "kind": "tariff_tw"}


def kilos(R, low, high):
    g = high if R.random() < .85 else R.randint(low + 1, high)
    return f"{g / 1000:g}"


def money(R, x):
    return f"{x:.2f}" if R.random() < .85 else f"{x:g}"


def wrong_price(R, cell, cells):
    dest, low, high, price = cell
    way = R.choice(["near", "near", "near", "zone", "band", "far"])
    if way == "zone":
        other = [c[3] for c in cells if c[2] == high and abs(c[3] - price) > .005]
        if other:
            return R.choice(other)
    if way == "band":
        other = [c[3] for c in cells if c[0] == dest and 0 < abs(c[2] - high) <= 2000 and abs(c[3] - price) > .005]
        if other:
            return R.choice(other)
    if way == "far":
        return round(price * R.choice([.6, .75, 1.3, 1.7]), 2)
    return round(price + R.choice([-1, 1]) * R.choice([.01, .02, .05, .1, .11, .3, .6, 1.0, 2.4, 5.14]), 2)


def record(R, fields):
    """Shuffled "name : value" fields. Destination and weight stay inside the 400 characters the node keeps of the task."""
    while True:
        R.shuffle(fields)
        text = " ".join(f"{k} : {v}" for k, v in fields)
        if all(0 <= text.find(k) < 340 for k in ("Vers :", "weight_kg :")):
            return text


def pair(R, cell, cells):
    dest, low, high, price = cell
    w = kilos(R, low, high)
    good, bad = money(R, price), money(R, wrong_price(R, cell, cells))
    while float(bad) == float(good):
        bad = money(R, price + .07)
    u = R.random()
    truth = "" if u < .35 else f"{R.choice([R.randint(5, 500), R.randint(10, 100) * 5 + .5]):.2f}" if u < .92 else f"{price:.2f}"
    base = [("title", TITLE), ("name", "La poste"), ("Au départ de", "France Métropolitaine"), ("Vers", dest), ("weight_kg", f"{w} kg"),
            ("Type d'envoi", "Acheminer, Livrer vers l'international"), ("Produit", "Colissimo Domicile International"),
            ("summary", "à compter du 1er janvier 2026"), ("dataUpdatedAt", "2026-06-09"),
            ("Offre", "Expédiez facilement tous vos colis vers le monde entier.")]
    style = R.random()
    if style < .8:
        kept = [f for f in base if f[0] in ("Vers", "weight_kg", "Produit") or R.random() < .8]
        prompt = record(R, kept + [("Tarif HT en € ", "?")])
        extra = [f for f in base if f[0] in ("Vers", "weight_kg") or R.random() < .55]
        R.shuffle(extra)
        at = R.randint(0, len(extra))

        def answer(p):
            rows = [f"{k} : {v}" for k, v in extra]
            rows.insert(at, f"Tarif HT en € : {p}")
            if style < .5:
                rows.insert(0 if at else len(rows), f"href : {HREF}")
            return " ".join(rows)
    else:
        prompt = R.choice([f"Quel est le tarif Colissimo international pour envoyer {w} kg vers : {dest} ?",
                           f"What does La Poste charge (excl. tax) for a {w} kg Colissimo International parcel to {dest}?",
                           f"Price a {w} kg parcel from mainland France to {dest} with Colissimo Domicile International."])
        layout = R.choice(["{p} EUR", "Tarif HT en € : {p}", '{{"destination": "{d}", "price_ht_eur": {p}}}', "The price excluding tax is €{p}."])

        def answer(p):
            return layout.format(p=p, d=dest)
    return {"prompt": prompt, "truth": truth, "chosen": answer(good), "rejected": answer(bad), "kind": "tariff_fr"}


def main(src, out):
    out.mkdir(parents=True, exist_ok=True)
    cells = french(src)
    print("french cells", len(cells), "destinations", len({c[0] for c in cells}))
    R, T = random.Random(1231), random.Random(7788)
    # the network's samples ask round weights in the common destinations, so those cells are repeated more often
    common = {"Allemagne", "Belgique", "Espagne", "Italie", "Portugal", "Pays-Bas", "Suisse", "Royaume-Uni"}
    weighted = [c for c in cells for _ in range(3 if c[0] in common else 1)]
    sets = {"fr_train": [pair(R, R.choice(weighted), cells) for _ in range(9000)],
            "fr_test": [pair(T, T.choice(weighted), cells) for _ in range(600)]}
    fees = declared(src)
    sets["tw_train"] = [taiwan_pair(R, fees) for _ in range(4000)]
    sets["tw_test"] = [taiwan_pair(T, fees) for _ in range(200)]
    for name, rows in sets.items():
        (out / f"{name}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8", newline="\n")
        print(name, len(rows))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
