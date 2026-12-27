"""Shared parts of the second batch of evaluators (CREDIT_SCORE_VERIFY, TELEGRAPH_KNOWLEDGE, PORT_SCAN_AUDIT).

Contributors describe their pool rows in public: a passage or a record from a public source as the better answer, and the same text with
one fact changed as the worse one. `edits` makes such changes, `answer` draws one of many layouts, `reference` draws a reference as
loose as those seen on the network, and `general` supplies unrelated rows so that judging in general is not unlearned.
"""
import argparse
import html
import json
import random
import re
from pathlib import Path

A, B = "train", "test"
GENERIC = ["Check the official source for the current figures before relying on this.", "It depends on the details of the situation.",
           "I am sorry, but I cannot verify this without access to live data.", "This would need to be confirmed by a qualified professional.",
           "There are several factors to consider, and requirements can vary.", "I do not have enough information to answer this question."]

# ---------------------------------------------------------------- single-fact changes
FLIP = [("must not", "must"), ("may not", "may"), ("shall not", "shall"), ("does not", "does"), ("do not", "do"), ("is not", "is"),
        ("are not", "are"), ("cannot", "can"), ("not required", "required"), ("no fee", "a fee"), ("at least", "at most"),
        ("no more than", "no less than"), ("more than", "less than"), ("greater than", "less than"), ("higher", "lower"),
        ("highest", "lowest"), ("minimum", "maximum"), ("before", "after"), ("prior to", "after"), ("earlier", "later"),
        ("increase", "decrease"), ("includes", "excludes"), ("including", "excluding"), ("include", "exclude"), ("above", "below"),
        ("exceeds", "falls below"), ("with", "without"), ("always", "never"), ("every", "no"), ("all", "none of the"), ("only", "not only"),
        ("first", "last"), ("oldest", "newest"), ("public", "private"), ("off-chain", "on-chain"), ("approved", "denied"),
        ("accepted", "rejected"), ("open", "closed"), ("encrypted", "unencrypted"), ("adverse", "favorable"), ("written", "oral"),
        ("monthly", "annual"), ("days", "months"), ("hours", "days"), ("once", "twice"), ("optional", "required"), ("same", "different")]
ONEWAY = [("must", "must not"), ("may", "may not"), ("shall", "shall not"), ("is", "is not"), ("are", "are not"), ("can", "cannot")]
NUM = re.compile(r"(?<![\w§.\-/(#])\$?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?(?![\w)\-/]|[.,]\d)")
WORDNUM = "two three four five six seven eight nine ten twelve fifteen thirty sixty ninety".split()


def fmt_like(tok, v):
    s = f"{v:,.2f}" if "." in tok and len(tok.rstrip("%").split(".")[1]) == 2 else (f"{v:.1f}" if "." in tok else (f"{int(v):,}" if "," in tok else str(int(v))))
    return ("$" if tok.startswith("$") else "") + s + ("%" if tok.endswith("%") else "")


def other_number(tok, r):
    v = float(tok.strip("$%").replace(",", ""))
    if 1900 < v < 2100 and "," not in tok and tok.isdigit():
        return str(int(v) + r.choice([-3, -2, -1, 1, 2]))
    if tok.endswith("%") and v <= 100:
        c = [x for x in (v + r.choice([-12, -7, -5, -3, 3, 5, 7, 12]), v / 2, 100 - v) if 0 <= x <= 100 and x != v]
        v2 = r.choice(c) if c else v + 1
    elif v < 13 and "." not in tok:
        v2 = r.choice([x for x in range(1, 13) if x != v and abs(x - v) <= 5])
    else:
        v2 = v * r.choice([0.5, 0.6, 0.75, 0.8, 0.9, 1.1, 1.2, 1.25, 1.5, 2, 3])
        if v2 > 40 and "." not in tok and v % 5 == 0:
            v2 = round(v2 / 5) * 5
    out = fmt_like(tok, v2)
    return out if out != tok else fmt_like(tok, v * 2)


def edits(text, r, entities=(), upto=640):
    """All single-fact changes of `text` that fall inside the part of a reference the judge reads: [(kind, new text)]."""
    out, low = [], text.lower()
    for m in NUM.finditer(text):
        if m.start() < upto and not re.search(r"(§|cfr|u\.s\.c\.|stat\.|public law|section|sections|part|paragraph|title|appendix|chapter)\s*$", low[max(0, m.start() - 14):m.start()]):
            out.append(("number", text[:m.start()] + other_number(m.group(), r) + text[m.end():]))
    for m in re.finditer(r"\b(" + "|".join(WORDNUM) + r")\b", text):
        if m.start() < upto:
            out.append(("number", text[:m.start()] + r.choice([w for w in WORDNUM if w != m.group()]) + text[m.end():]))

    def swap(a, b, kind):
        ms = [m for m in re.finditer(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", text, re.I) if m.start() < upto]
        if ms:
            m = r.choice(ms)
            w = b[0].upper() + b[1:] if m.group()[0].isupper() and not b[0].isupper() else b
            out.append((kind, text[:m.start()] + w + text[m.end():]))
    for a, b in FLIP:
        swap(a, b, "polarity")
        if a not in ("with", "all", "every", "only"):
            if b not in ("do", "is", "are", "can", "may", "shall", "must", "does", "required", "a fee", "after", "no less than"):
                swap(b, a, "polarity")
    if not any(k == "polarity" for k, _ in out):
        for a, b in ONEWAY:
            swap(a, b, "polarity")
    for group in entities:
        for a in group:
            if re.search(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", text, re.I):
                b = r.choice([x for x in group if x != a and x.lower() not in a.lower() and a.lower() not in x.lower()] or [None])
                if b:
                    swap(a, b, "entity")
    return [(k, t) for k, t in out if t != text and " not not " not in t]


def one_edit(text, r, entities=()):
    e = edits(text, r, entities)
    if not e:
        return None
    kinds = sorted({k for k, _ in e})
    k = r.choices(kinds, [4 if x == "number" else 2 if x == "polarity" else 1 for x in kinds])[0]
    return r.choice([x for x in e if x[0] == k])


# ---------------------------------------------------------------- layouts
def answer(text, split, r, meta=None, i=None):
    """One of many layouts around the same content. `meta`: {source, subject}. The caller passes the same i to use one layout twice."""
    m = {"source": "the published text", "subject": "the request", **(meta or {})}
    if split == A:
        forms = [lambda t: t, lambda t: t, lambda t: t, lambda t: json.dumps({"answer": t}, ensure_ascii=False),
                 lambda t: json.dumps({"subject": m["subject"], "answer": t, "source": m["source"]}, ensure_ascii=False),
                 lambda t: f"According to {m['source']}: {t}", lambda t: f"**Answer:** {t}\n\n**Source:** {m['source']}",
                 lambda t: "- " + "\n- ".join(re.split(r"(?<=[.;])\s+(?=[A-Z(])", t)), lambda t: f"{t}\n\nSource: {m['source']}",
                 lambda t: json.dumps({"status": "ok", "result": {"text": t, "citation": m["source"]}}, ensure_ascii=False),
                 lambda t: f"Here is what applies. {t}", lambda t: f'"{t}"']
    else:
        forms = [lambda t: t, lambda t: t, lambda t: f"{m['source']} states: {t}",
                 lambda t: json.dumps({"finding": t, "reference": m["source"], "topic": m["subject"]}, ensure_ascii=False, indent=1),
                 lambda t: f"## Result\n{t}", lambda t: f"Short answer: {t} (see {m['source']})",
                 lambda t: "\n".join(f"{n}. {x}" for n, x in enumerate(re.split(r"(?<=[.;])\s+(?=[A-Z(])", t), 1)),
                 lambda t: json.dumps({"data": [{"field": m["subject"], "value": t}], "error": None}, ensure_ascii=False),
                 lambda t: f"Topic: {m['subject']}\nAnswer: {t}\nChecked against: {m['source']}"]
    k = r.randrange(len(forms)) if i is None else i % len(forms)
    return forms[k](text), k


def pair(prompt, truth, good, bad, split, r, kind, source, meta=None, same=0.8):
    a, i = answer(good, split, r, meta)
    b, _ = answer(bad, split, r, meta, i if r.random() < same else None)
    return {"prompt": prompt.strip(), "truth": truth.strip(), "chosen": a, "rejected": b, "kind": kind, "source": source}


def ok(p):
    """Pool limits: 8 characters a field, 16 a prompt; the reference must differ from the wrong answer."""
    return (p and len(p["prompt"]) >= 16 and all(len(p[k].strip()) >= 8 for k in ("truth", "chosen", "rejected"))
            and p["chosen"].strip() != p["rejected"].strip() and p["truth"].strip() != p["rejected"].strip())


def even(rows, r):
    """Drop pairs at random from the side where the right answer is longer, so length says nothing."""
    up = [p for p in rows if len(p["chosen"]) > len(p["rejected"])]
    down = [p for p in rows if len(p["chosen"]) < len(p["rejected"])]
    flat = [p for p in rows if len(p["chosen"]) == len(p["rejected"])]
    r.shuffle(up)
    r.shuffle(down)
    return up[: int(len(down) * 1.05)] + down[: int(len(up) * 1.05)] + flat


def shortcuts(rows):
    """Share of pairs a content-free rule gets right. Ties count half."""
    w = lambda s: set(re.findall(r"[a-z0-9.$%]+", s.lower()))

    def ov(p, k):
        a, b = w(p["truth"]), w(p[k])
        return len(a & b) / max(1, len(a | b))
    rules = {"longer": lambda p, k: len(p[k]), "json": lambda p, k: p[k].lstrip()[:1] == "{", "nearer reference": ov,
             "starts yes": lambda p, k: p[k].lower().lstrip('"{ *').startswith("yes"), "has not": lambda p, k: " not " in p[k].lower(),
             "more digits": lambda p, k: sum(c.isdigit() for c in p[k])}
    out = {}
    for n, f in rules.items():
        s = [(f(p, "chosen") > f(p, "rejected")) + 0.5 * (f(p, "chosen") == f(p, "rejected")) for p in rows]
        out[n] = round(sum(s) / len(s), 3)
    return out


# ---------------------------------------------------------------- unrelated rows
def general(vitamin, halueval, core, r, n):
    """VitaminC (evidence against two near-identical claims), HaluEval QA (model-written wrong answers), round one's core rows."""
    import pandas as pd
    by = {}
    for line in open(vitamin, encoding="utf-8"):
        x = json.loads(line)
        by.setdefault(x["evidence"], {}).setdefault(x["label"], []).append(x)
    clean = lambda s: re.sub(r"\s+([.,;:!?')%])", r"\1", re.sub(r"\(\s+", "(", s)).replace("`` ", '"').replace(" ''", '"').strip()
    v = []
    ev = sorted(e for e, d in by.items() if "SUPPORTS" in d and "REFUTES" in d and len(e) < 600)
    r.shuffle(ev)
    for e in ev[: n["vitaminc"]]:
        s, f = r.choice(by[e]["SUPPORTS"]), r.choice(by[e]["REFUTES"])
        q = r.choice(["What does the record say about {p}?", "Give one verified fact about {p}.", "Fact on {p}, with evidence?", "Tell me something accurate about {p}."])
        v.append(pair(q.format(p=s["page"]), clean(e), clean(s["claim"]), clean(f["claim"]), A, r, "general_evidence", "vitaminc", {"subject": s["page"], "source": "the encyclopedia entry"}))
    h, d = [], pd.read_parquet(halueval)
    for x in d.sample(frac=1, random_state=r.randrange(9999)).itertuples():
        if len(h) >= n["halueval"]:
            break
        k, a, b = x.knowledge.strip(), x.right_answer.strip(), x.hallucinated_answer.strip()
        sent = [t.strip() for t in re.split(r"(?<=[.])", k) if a.lower() in t.lower() and len(t) < 260]
        if a.lower() in ("yes", "no") or not sent or a.lower() in b.lower() or len(b) < 8:
            continue
        good = r.choice([sent[0], f"{a}. {sent[0]}", f"The answer is {a}.", f"It is {a}, because {sent[0][0].lower()}{sent[0][1:]}"])
        truth = r.choices([a if len(a) >= 8 else f"The answer is {a}.", f"{a} is correct.", k[:600], r.choice(GENERIC)], [4, 3, 3, 1 if len(good) > 60 else 0])[0]
        h.append({"prompt": x.question.strip(), "truth": truth, "chosen": good, "rejected": b, "kind": "general_qa", "source": "halueval"})
    c = [json.loads(x) for x in open(core, encoding="utf-8")]
    r.shuffle(c)
    c = [{**{k: x[k] for k in ("prompt", "truth", "chosen", "rejected")}, "kind": "core_replay", "source": x["source"]} for x in c[: n["core"]]]
    return [x for x in v + h + c if ok(x)]


def save(folder, name, rows):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.jsonl").write_text("".join(json.dumps({**p, "reference": p["truth"]}, ensure_ascii=False) + "\n" for p in rows), encoding="utf-8")


def finish(intent, rows, gen, out, r):
    """Write train and val; val keeps the same share of unrelated rows, so the kept checkpoint is not the most specialised one."""
    seen, keep = set(), []
    for p in rows:
        k = (p["prompt"], p["chosen"][:200], p["rejected"][:200])
        if ok(p) and k not in seen:
            seen.add(k)
            keep.append(p)
    keep, gen = even(keep, r), even(gen, r)
    r.shuffle(keep)
    r.shuffle(gen)
    a, b = len(keep) // 14, len(gen) // 14
    val, train = keep[:a] + gen[:b], keep[a:] + gen[b:]
    r.shuffle(train)
    save(out, "train", train)
    save(out, "val", val)
    n = {}
    for p in keep:
        n[p["kind"]] = n.get(p["kind"], 0) + 1
    print(intent, "own rows", len(keep), "unrelated", len(gen), "train", len(train), "val", len(val), n)
    print("  shortcuts, own rows:", shortcuts(keep))
    print("  shortcuts, unrelated:", shortcuts(gen))


# ---------------------------------------------------------------- eCFR text (public domain)
def ecfr(path):
    """[(citation, heading, topic, paragraph text)] for paragraphs that say something on their own."""
    t, out = open(path, encoding="utf-8").read(), []
    title = re.search(r"title-(\d+)", str(path)).group(1)
    for sec in re.findall(r"<DIV8 .*?</DIV8>", t, re.S):
        h = re.search(r"<HEAD>(.*?)</HEAD>", sec, re.S)
        n = re.search(r'DIV8 N="([\d.]+)"', sec)
        if not h or not n:
            continue
        head = re.sub(r"^§+\s*[\d.\-]+\s*", "", re.sub(r"<[^>]+>", "", html.unescape(h.group(1)))).strip().rstrip(".")
        for p in re.findall(r"<P>(.*?)</P>", sec, re.S):
            it = re.search(r"<I>(.*?)</I>", p, re.S)
            topic = re.sub(r"<[^>]+>", "", html.unescape(it.group(1))).strip().rstrip(".") if it and p.find("<I>") < 25 else ""
            x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(p))).strip()
            x = re.sub(r"^(\([\w]{1,4}\)\s*)+", "", x)
            if topic and x.startswith(topic) and len(x) > len(topic) + 40:
                x = x[len(topic):].lstrip(". ")
            if 70 < len(x) < 1500 and x[-1] in ".;" and x[0].isupper():
                out.append((f"{title} CFR {n.group(1)}", head, topic, x))
    return out


def args(extra=()):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--core", type=Path, required=True)
    ap.add_argument("--train-out", type=Path, required=True)
    ap.add_argument("--test-out", type=Path, required=True)
    for x in extra:
        ap.add_argument(x)
    return ap.parse_args()
