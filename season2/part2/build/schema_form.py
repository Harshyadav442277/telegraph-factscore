"""Pairs in the form the live response schema scores: one looked-up value for one named subject.

The live intents carry two definitions. Their description routes case questions (rank these findings, can this be
returned), which build/ops.py, triage.py and weather.py cover. Their on-chain schema scores a single value (a CVSS base
score, a return window in days). This file builds that second form.

    python schema_form.py --cves <nvd candidates.jsonl> --split test --n 150 --out <dir>

Train and test share no subject, question wording, reference wording or answer layout. Layout, length and decoration are
drawn independently of which answer is right. Every value except the CVSS scores (NVD) is invented.
"""
import argparse
import json
import random
from pathlib import Path

A, B = "train", "test"
# intent: (subject maker, value maker, unit, sibling value a careless answer reports instead, label of value, of sibling)
CITIES = {A: ["Leeds", "Porto", "Osaka", "Denver", "Lagos", "Turin", "Quito", "Perth", "Izmir", "Bergen"],
          B: ["Ghent", "Austin", "Nagoya", "Accra", "Malmo", "Cusco", "Tampa", "Split", "Hobart", "Galway"]}
SHOPS = {A: ["Northline Outfitters", "Baxter Home", "Kiteworks", "Oakfield Audio", "Lumen Shoes", "Paddock Sports"],
         B: ["Verdant Garden Co", "Halcyon Books", "Trellis Kitchen", "Mosaic Optics", "Juniper Toys", "Ridgeway Tools"]}
SERVICES = {A: ["Atlas API", "Northwind Mail", "Quill Storage", "Beacon Search", "Harbor Payments"],
            B: ["Cobalt CDN", "Marlin Database", "Sparrow Auth", "Tundra Queue", "Vesper Maps"]}
METRICS = {A: [("temperature", "C", 2, 40), ("pressure", "kPa", 90, 400), ("soil moisture", "%", 8, 60)],
           B: [("humidity", "%", 20, 95), ("flow rate", "L/min", 3, 80), ("battery voltage", "V", 3, 14)]}


def day(r):
    return f"2026-{r.randint(3, 11):02d}-{r.randint(1, 28):02d}"


def case(intent, split, r, cves):
    if intent == "VULNERABILITY_TRIAGE":
        c = r.choice(cves)
        return dict(s=c["id"], v=c["score"], alt=round(r.uniform(0.01, 0.97), 2), unit="", d=1, lo=0.5, hi=10,
                    name="cvss_base_score", what="CVSS v3.1 base score", alt_name="epss", key="cve_id")
    if intent == "SENSOR_TELEMETRY_VERIFY":
        m, u, lo, hi = r.choice(METRICS[split])
        s = f"{r.choice(['node', 'probe', 'unit'] if split == A else ['device', 'station', 'gauge'])}-{r.randint(100, 999)}"
        return dict(s=s, v=round(r.uniform(lo, hi), 1), alt=float(hi), unit=u, d=1, lo=lo, hi=hi, name="value",
                    what=m, alt_name="upper limit", key="sensor")
    if intent == "RETURN_POLICY_VERIFY":
        v = r.choice([7, 10, 14, 15, 20, 21, 28, 30, 45, 60, 90, 100])
        return dict(s=r.choice(SHOPS[split]), v=v, alt=r.choice([3, 5, 12, 25, 35]), unit="days", d=0, lo=5, hi=120,
                    name="return_window_days", what="return window", alt_name="refund processing time", key="retailer")
    if intent == "SLA_COMPLIANCE":
        v = round(100 - r.choice([r.uniform(0.001, 0.09), r.uniform(0.1, 2.5)]), 3)
        return dict(s=r.choice(SERVICES[split]), v=v, alt=r.choice([99.0, 99.5, 99.9, 99.95]), unit="%", d=3, lo=95, hi=100,
                    name="uptime_pct", what="measured uptime for the last 30 days", alt_name="SLA target", key="service")
    if intent == "WEATHER_FORECAST_VERIFY":
        v = round(r.uniform(-4, 38), 1)
        return dict(s=f"{r.choice(CITIES[split])} on {day(r)}", v=v, alt=round(v - r.uniform(5, 12), 1), unit="C", d=1,
                    lo=-10, hi=42, name="temp_max_c", what="recorded high temperature", alt_name="recorded low", key="location")
    a, b = r.sample(CITIES[split], 2)
    v = round(r.uniform(6, 140), 2)
    return dict(s=f"{a} to {b}, {r.randint(1, 25)} kg", v=v, alt=float(r.randint(2, 9)), unit="USD", d=2, lo=4, hi=160,
                name="rate", what="shipping rate", alt_name="transit days", key="lane")


INTENTS = ["VULNERABILITY_TRIAGE", "SENSOR_TELEMETRY_VERIFY", "RETURN_POLICY_VERIFY", "SLA_COMPLIANCE",
           "WEATHER_FORECAST_VERIFY", "SHIP_RATE_ETA"]


def num(v, d):
    return str(int(v)) if d == 0 else f"{v:.{d}f}"


def shown(c, v):
    t = num(v, c["d"])
    return f"{t}{c['unit']}" if c["unit"] == "%" else f"{t} {c['unit']}".strip()


def question(c, split, r):
    forms = {A: ["What is the {w} for {s}?", "Give me the {w} of {s}.", "{s}: {w}?"],
             B: ["I need the {w} for {s}, please.", "Look up {s} and report its {w}.", "Can you confirm the {w} of {s}?"]}
    return r.choice(forms[split]).format(w=c["what"], s=c["s"])


def reference(c, split, r):
    t = shown(c, c["v"])
    forms = {A: ["{t}", "The {w} for {s} is {t}.", "{s}: {w} {t}; {a} {x}."],
             B: ["{n} = {b}", "Record for {s}. {w}: {t}.", "Source entry, {s}: {a} {x}, {w} {t}."]}
    alt = f"{c['alt']:g}"
    return r.choice(forms[split]).format(t=t, b=num(c["v"], c["d"]), w=c["what"], s=c["s"], n=c["name"], a=c["alt_name"], x=alt)


def layout(c, s, v, split, r):
    t, w, n = shown(c, v), c["what"], c["name"]
    if split == A:
        forms = [lambda: f"The {w} for {s} is {t}.", lambda: f"{t}",
                 lambda: json.dumps({c["key"]: s, n: v, "source": r.choice(["registry", "live lookup"])}),
                 lambda: f"**{s}**\n- {w}: {t}",
                 lambda: json.dumps({"answer": f"{s} has a {w} of {t}.", "confidence": round(r.uniform(0.5, 0.99), 2)})]
    else:
        forms = [lambda: f"I found {t} as the {w} of {s}.", lambda: f"{w.capitalize()} = {t}",
                 lambda: json.dumps({"ok": True, "data": {c["key"]: s, n: v}, "ms": r.randint(80, 3000)}),
                 lambda: f"Subject: {s}\nField: {w}\nResult: {t}\nChecked: {day(r)}",
                 lambda: json.dumps({n: v, "note": f"{w} for {s}", "as_of": day(r)}, indent=1)]
    return r.choice(forms)()


REFUSE = {A: ["I could not find this record.", "No data is available for {s}."],
          B: ["{s} is not something I can look up right now.", "Lookup returned nothing usable for the {w}."]}


def pair(intent, split, r, cves):
    c = case(intent, split, r, cves)
    kind = r.choices(["near_value", "far_value", "sibling_field", "other_subject", "refusal"], [4, 2, 2, 2, 1])[0]
    step = 10 ** -c["d"]
    if kind == "near_value":
        bad = c["v"] + r.choice([-1, 1]) * max(step, round(abs(c["v"]) * r.uniform(0.01, 0.08), c["d"]))
    elif kind == "far_value":
        bad = r.uniform(c["lo"], c["hi"])
    else:
        bad = c["alt"] if kind == "sibling_field" else c["v"]
    bad = round(bad, 2 if kind == "sibling_field" and c["alt"] < 1 else c["d"])
    bad = int(bad) if c["d"] == 0 else bad
    if intent == "SLA_COMPLIANCE":
        bad = min(bad, 100.0)
    if intent == "VULNERABILITY_TRIAGE":
        bad = min(bad, 10.0)
    if kind not in ("other_subject", "refusal") and num(bad, c["d"]) == num(c["v"], c["d"]):
        return None
    good = layout(c, c["s"], c["v"], split, r)
    if kind == "other_subject":
        o = case(intent, split, r, cves)
        if o["s"] == c["s"] or o["what"] != c["what"]:
            return None
        wrong = layout(o, o["s"], o["v"], split, r)
        if o["s"] not in wrong and num(o["v"], c["d"]) == num(c["v"], c["d"]):
            return None
        if o["s"] not in wrong:
            kind = "far_value"  # the layout names no subject, so the only error left is the value
    elif kind == "refusal":
        wrong = r.choice(REFUSE[split]).format(s=c["s"], w=c["what"])
    else:
        shown_c = dict(c, d=2) if kind == "sibling_field" and c["alt"] < 1 else c
        wrong = layout(shown_c, c["s"], bad, split, r)
    return {"prompt": question(c, split, r), "truth": reference(c, split, r), "chosen": good, "rejected": wrong,
            "kind": kind, "subject": c["s"], "intent": intent, "source": "schema_form"}


def load_cves(path, split):
    out = {}
    for line in open(path, encoding="utf-8"):
        x = json.loads(line)
        if x.get("id") and x.get("nvd"):  # NVD's own primary v3.1 score
            out[x["id"]] = float(x["nvd"]["score"])
    ids = sorted(out)
    return [{"id": i, "score": out[i]} for k, i in enumerate(ids) if (k % 3 == 0) == (split == B)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cves", required=True)
    ap.add_argument("--split", choices=[A, B], required=True)
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--seed", type=int, default=20261227)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--intents", nargs="*", default=INTENTS)
    a = ap.parse_args()
    cves = load_cves(a.cves, a.split)
    a.out.mkdir(parents=True, exist_ok=True)
    for intent in a.intents:
        r, rows, seen = random.Random(f"{a.seed}:{a.split}:{intent}"), [], set()
        while len(rows) < a.n:
            p = pair(intent, a.split, r, cves)
            if p and p["chosen"] != p["rejected"] and (p["prompt"], p["chosen"]) not in seen:
                seen.add((p["prompt"], p["chosen"]))
                rows.append(p)
        (a.out / f"{intent}.jsonl").write_text("".join(json.dumps(p) + "\n" for p in rows), encoding="utf-8")
        longer = sum(len(p["chosen"]) > len(p["rejected"]) for p in rows)
        print(intent, len(rows), "chosen longer", longer, "cves", len(cves))


if __name__ == "__main__":
    main()
