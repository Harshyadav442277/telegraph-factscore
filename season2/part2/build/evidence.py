"""SENSOR_TELEMETRY_VERIFY and SLA_COMPLIANCE rows judged from the evidence in the answers, whatever the reference says.

A language model writing a reference cannot know what a private sensor read, so it refuses, gives advice or guesses. Here a bad reference
appears only where the question and the answers settle the case: a verdict that contradicts the answer's own reading, an answer about
another device, a refusal, or generic advice. A figure is called wrong only when the reference carries the true one.

    python evidence.py --split train|test --intent SENSOR_TELEMETRY_VERIFY --n 1800 --out <file.jsonl>

Train and test share no device type, service, question wording, reference wording or answer layout. All records are invented.
"""
import argparse
import json
import random
from pathlib import Path

TR, TE = "train", "test"
METRIC = {TR: [("temperature", "°C", -20, 60, 1), ("pressure", "bar", 1, 12, 2), ("soil moisture", "%", 5, 70, 1), ("CO2", "ppm", 380, 2400, 0),
               ("tank level", "cm", 20, 400, 0), ("pH", "", 4, 10, 2), ("current", "A", 0.5, 40, 1), ("wind speed", "m/s", 0, 30, 1)],
          TE: [("vibration", "mm/s", 0.2, 14, 2), ("river level", "m", 0.4, 7, 2), ("humidity", "%RH", 15, 95, 0), ("battery voltage", "V", 9, 15, 2)]}
DEVICE = {TR: ["node-{n}", "device {n}", "sensor/{n}/telemetry", "PLC-{n}", "gateway {n}"], TE: ["unit {n}", "site/{n}/feed", "RTU{n}"]}
SERVICE = {TR: ["the checkout API", "object storage", "the login service", "video ingest", "the DNS cluster", "the billing API"],
           TE: ["the message broker", "the map tiles service", "the claims portal"]}

ADVICE = {TR: ["I do not have access to live device data. Check the dashboard of the system in question.",
               "I'm sorry, but I can't verify that. You would need to look at the monitoring logs.",
               "To answer this, compare the measured value with the agreed limit and review the logs for the period.",
               "As an AI model I cannot query real-time systems.", "This depends on the current data, which I do not have."],
          TE: ["Unable to help with real-time lookups.", "You can find this out by contacting the operator or reviewing the monitoring tool.",
               "I can't access private systems, so I cannot confirm this."]}
WRONG_BARE = {True: ["No", "No."], False: ["Yes", "Yes."]}


def fmt(v, d):
    return f"{v:.{d}f}" if d else str(int(round(v)))


def sensor(r, s):
    name, unit, a, b, d = r.choice(METRIC[s])
    span = b - a
    lo = round(a + span * r.uniform(0, 0.35), d)
    hi = round(lo + span * r.uniform(0.25, 0.5), d)
    ok = r.random() < 0.5
    v = r.uniform(lo + 0.08 * (hi - lo), hi - 0.08 * (hi - lo)) if ok else r.choice([lo - span * r.uniform(0.04, 0.2), hi + span * r.uniform(0.04, 0.2)])
    v = round(v, d)
    u = f" {unit}" if unit and unit != "%" else unit
    sub = r.choice(DEVICE[s]).format(n=r.randint(10, 9999))
    age = r.randint(5, 90)
    return dict(sub=sub, what=name, ok=ok, value=f"{fmt(v, d)}{u}", num=v, d=d, u=u, limit=f"{fmt(lo, d)} to {fmt(hi, d)}{u}", span=span, lo=lo, hi=hi,
                extra={TR: f"last message {age} s ago", TE: f"feed updated {age} s before the check"}[s], field="value", okword="within range", badword="out of range",
                noun="the reading", vkey="in_range")


def sla(r, s):
    sub, d = r.choice(SERVICE[s]), 3
    if s == TR or r.random() < 0.5:
        tgt = r.choice([99.0, 99.5, 99.9, 99.95] if s == TR else [99.8, 98.5, 99.99])
        gap = 100 - tgt
        ok = r.random() < 0.5
        v = round(100 - gap * (r.uniform(0.1, 0.85) if ok else r.uniform(1.3, 6)), d)
        what, u, limit = "uptime", "%", f"at least {tgt}%"
    else:
        tgt, ok, d = r.choice([4, 8, 24]), r.random() < 0.5, 1
        v = round(tgt * (r.uniform(0.2, 0.9) if ok else r.uniform(1.15, 3)), d)
        what, u, limit = "average resolution time", " h", f"at most {tgt} h"
    return dict(sub=sub, what=what, ok=ok, value=f"{fmt(v, d)}{u}", num=v, d=d, u=u, limit=limit, span=2 if u == "%" else 10, lo=0, hi=100 if u == "%" else 99,
                extra={TR: f"{r.randint(0, 9)} incidents in the period", TE: f"{r.randint(20, 900)} samples"}[s], field="uptime_pct" if u == "%" else "hours",
                okword="compliant", badword="in breach", noun="the measured figure", vkey="compliant")


MAKE = {"SENSOR_TELEMETRY_VERIFY": sensor, "SLA_COMPLIANCE": sla}


def question(c, s, r, with_limit):
    lim = f" The limit is {c['limit']}." if with_limit else ""
    q = {TR: ["Is {s} OK on {w}?{l}", "Check the {w} of {s} and tell me whether it is acceptable.{l}", "{s}: does the latest {w} meet its limit?{l}",
              "Verify {w} for {s}.{l} Give the figure.", "Is the {w} of {s} within its limit?{l}"],
         TE: ["Someone flagged {s}. What does its {w} show, and is that fine?{l}", "Quick status on {w}, {s}.{l}", "Can you validate the {w} reported by {s}?{l}"]}[s]
    t = r.choice(q).format(s=c["sub"], w=c["what"], l=lim)
    return t[0].upper() + t[1:]


def answer(c, s, r, ok=None, value=None, sub=None):
    """One answer; every layout states subject or figure or both, and always the verdict."""
    ok = c["ok"] if ok is None else ok
    v, b, w, lim, x = value or c["value"], sub or c["sub"], c["what"], c["limit"], c["extra"]
    word, yn = c["okword"] if ok else c["badword"], "Yes" if ok else "No"
    num = v.split(" ")[0].rstrip("%RHh")
    if s == TR:
        f = [lambda: f"{yn}. {b} shows {w} of {v}, which is {word} ({lim}).", lambda: f"{b}: {word}. {w} {v}, limit {lim}, {x}.",
             lambda: json.dumps({"subject": b, c["field"]: float(num), c["vkey"]: ok, "limit": lim}), lambda: json.dumps({"verdict": word, "evidence": f"{w} {v} against {lim}; {x}", "target": b}),
             lambda: f"**{word.capitalize()}**\n\n- Subject: {b}\n- {w}: {v}\n- Limit: {lim}", lambda: f"The latest {w} for {b} is {v}. The limit is {lim}, so it is {word}.",
             lambda: json.dumps({"answer": f"{yn}, {b} is {word} at {v}.", "sources": ["telemetry store"], "limit": lim}), lambda: f"{word.capitalize()}: {v} against {lim} for {b}."]
    else:
        f = [lambda: f"I checked {b}. It reports {v} for {w}; the agreed limit is {lim}. Conclusion: {word}.", lambda: json.dumps({"ok": True, "data": {"id": b, "metric": w, "reading": v, "allowed": lim, "status": word}}),
             lambda: f"Result: {word}\nMeasured: {v}\nAllowed: {lim}\nSource: {x}", lambda: f"{yn}, this is {word}. ({b}, {w}: {v}, allowed {lim})",
             lambda: json.dumps({c["vkey"]: ok, "explanation": f"{v} was measured for {b} and {lim} is allowed", "checked": x})]
    return r.choice(f)()


REFUSAL = {TR: ["I am unable to access live data for {s}.", "No information is available about {s}.", json.dumps({"error": "not_found", "answer": None}), "I cannot determine this without more context.",
                "Please check the monitoring system for {s}."],
           TE: ["{s} could not be reached, so there is no result.", json.dumps({"ok": False, "data": None, "message": "no reading"}), "Sorry, that is not something I can look up."]}
GENERIC = {TR: ["Readings like this are always reliable, so no check is needed.", "Any value is acceptable as long as the device is powered on.", "Limits are only suggestions and do not need to be verified."],
           TE: ["A single figure never matters here, so it can be ignored.", "If nobody complained, it is fine by definition."]}


def row(intent, s, r):
    c = MAKE[intent](r, s)
    kind = r.choices(["contradicts_itself", "wrong_figure", "other_subject", "refusal", "generic", "flipped"], [32, 16, 16, 12, 6, 18])[0]
    need_truth = kind in ("wrong_figure", "flipped")
    good = answer(c, s, r)
    if kind == "contradicts_itself":  # its own figure and limit show that its verdict is wrong
        bad = answer(c, s, r, ok=not c["ok"])
    elif kind == "flipped":  # consistent with itself, but the figure and the verdict are both wrong
        dv = [c["lo"] - c["span"] * 0.12, c["hi"] + c["span"] * 0.12] if c["ok"] else [(c["lo"] + c["hi"]) / 2]
        if intent == "SLA_COMPLIANCE":
            t = float(c["limit"].split()[-1 if "%" in c["limit"] else 2].rstrip("%"))
            dv = [100 - (100 - t) * (3 if c["ok"] else 0.4)] if "%" in c["limit"] else [t * (1.7 if c["ok"] else 0.5)]
        bad = answer(c, s, r, ok=not c["ok"], value=f"{fmt(r.choice(dv), c['d'])}{c['u']}")
    elif kind == "wrong_figure":
        step = c["span"] * r.uniform(0.02, 0.06) if intent != "SLA_COMPLIANCE" or "h" in c["u"] else (100 - c["num"]) * 0.3 + 0.002
        nv = c["num"] + r.choice([-1, 1]) * max(step, 10 ** -c["d"] * 2)
        if c["u"] == "%" and intent == "SLA_COMPLIANCE":
            nv = min(nv, 100)
        bad = answer(c, s, r, value=f"{fmt(nv, c['d'])}{c['u']}")
    elif kind == "other_subject":
        o = MAKE[intent](r, s)
        if o["sub"] == c["sub"]:
            return None
        bad = answer(o, s, r)
        if o["sub"] not in bad:
            return None
        if c["sub"] not in good:
            return None
    else:
        bad = r.choice((REFUSAL if kind == "refusal" else GENERIC)[s]).replace("{s}", c["sub"])
    if good == bad:
        return None
    full = {TR: ["{s}: {w} {v}, limit {l}, {x}. {W}.", "Record: {w} of {s} = {v}. Allowed: {l}.", "{Y}, {s} is {o} at {v}.", "{w} for {s} is {v}."],
            TE: ["Log for {s}. {w}: {v}. Allowed {l}. Status {o}.", "{v} ({o}); allowed {l}.", "{s} measured {v}."]}[s]
    sub = dict(s=c["sub"], w=c["what"], v=c["value"], l=c["limit"], x=c["extra"], o=c["okword"] if c["ok"] else c["badword"])
    sub.update(W=sub["o"].capitalize(), Y="Yes" if c["ok"] else "No")
    u = r.random()
    if need_truth or u < 0.35:
        ref, rk = r.choice(full).format(**sub), "full"
    elif u < 0.5 and kind != "other_subject":
        ref, rk = r.choice([sub["Y"], sub["Y"] + ".", sub["W"]]), "one_word"
    elif u < 0.9:
        ref, rk = r.choice(ADVICE[s]), "advice"
    else:
        ref, rk = r.choice(WRONG_BARE[c["ok"]]), "wrong"
    return dict(prompt=question(c, s, r, with_limit=r.random() < 0.6), truth=ref, chosen=good, rejected=bad, kind=kind, ref=rk, source="evidence_" + s, intent=intent)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=[TR, TE], required=True)
    ap.add_argument("--intent", choices=list(MAKE), required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    r, rows = random.Random(f"{a.seed}:{a.split}:{a.intent}"), []
    while len(rows) < a.n:
        x = row(a.intent, a.split, r)
        if x:
            rows.append(x)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    count = lambda k: {v: sum(x[k] == v for x in rows) for v in sorted({x[k] for x in rows})}
    print(a.intent, a.split, len(rows), count("kind"), count("ref"), "chosen longer", sum(len(x["chosen"]) > len(x["rejected"]) for x in rows))


if __name__ == "__main__":
    main()
