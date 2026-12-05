"""Field-level sanctions-screening preference pairs from the public lists in sanctions_multilist/index.json.

Why this shape: the bounty thread for SANCTIONS_SCREENING_MATCH (telegraphprotocol/bounties#78) describes what contributors put in the pool:
a worse answer that swaps ONE field (program set, canonical name, entry id, birth year, country) with another real entity's value in the
same template; birth-date / country checks against details given in the question; a hit claimed for an unlisted look-alike; the wrong list.
Pairs here follow those failure types, built only from public list data. No LiveCert schema, one template per pair, templates differ
across pairs, two templates are held out of training. Entities are disjoint across splits.

    python build_sanctions_fields.py --out data/SANCTIONS_F
"""
import argparse
import json
import random
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

INDEX = "sanctions_multilist/index.json"  # the `sanctions-data` branch of the miner repo: sanctions-index.json (OFAC SDN, OFAC non-SDN, UN, UK, EU)
BANNED = ["livecert", "snapshot_sha256", "exact_name_entry_ids", "limitations", "absence_scope", "identity_scope", "matching_rule"]
LISTSHORT = {"OFAC SDN": "OFAC SDN", "OFAC Consolidated (non-SDN)": "OFAC Consolidated (non-SDN)", "UN Security Council Consolidated": "UN Security Council",
             "UK Sanctions List": "UK Sanctions List", "EU Financial Sanctions Consolidated List": "EU Consolidated"}


LISTCODE = {"OFAC SDN": "OFAC-SDN", "OFAC Consolidated (non-SDN)": "OFAC-CONS", "UN Security Council Consolidated": "UN-SC", "UK Sanctions List": "UK-SL",
            "EU Financial Sanctions Consolidated List": "EU-FS"}
NOTES = ["Checked against the current published list.", "A name match alone does not confirm identity.", "Result reflects the list as published.",
         "Exact-name and alias comparison was applied.", "Further identifiers may be needed to confirm the subject.", "No other list was consulted for this answer.",
         "Escalate to the compliance officer if the subject is a customer.", "This is a screening result, not a legal determination of identity or clearance.",
         "The record reflects the most recent version of the list available at the time of the check, and later amendments are not reflected here.",
         "Please retain this result with the onboarding file together with the date of the check and the version of the list that was used for it."]


def LC(rec):
    return LISTCODE.get(rec["list"], rec["list"])


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return " ".join(sorted(re.findall(r"[a-z0-9]+", s)))


def load():
    j = json.load(open(INDEX, encoding="utf-8"))
    lists = [x["n"] for x in j["lists"]]
    tab = j["s"]
    out = []
    for r in j["p"]:
        lid, pid, name, aliases, typ, progs = r[:6]
        if not name.isascii() or not norm(name):
            continue
        year = r[6][0] if len(r) > 6 and isinstance(r[6], list) and r[6] and isinstance(r[6][0], int) else None
        country = tab[r[7][0]] if len(r) > 7 and isinstance(r[7], list) and r[7] else None
        date = r[8] if len(r) > 8 and isinstance(r[8], str) else None
        out.append({"list": lists[lid], "id": str(pid), "name": name, "aliases": [a for a in (aliases if isinstance(aliases, list) else []) if a.isascii()],
                    "type": typ, "programs": [tab[i] for i in progs], "year": year, "country": country, "date": date})
    return lists, out


def clean_name(n):
    """Canonical display: 'SURNAME, Given' -> 'Given SURNAME' half of the time handled by caller."""
    return n


def disp(n, rng):
    if "," in n and rng.random() < 0.5:
        a, b = [x.strip() for x in n.split(",", 1)]
        return f"{b} {a}"
    return n


# ----- templates: each takes a record dict and returns the answer text. A swapped field is passed in via the record. -----
STYLES = ["json_a", "json_b", "bullets", "prose", "memo", "table", "kv"]
HELD_OUT = {"kv", "memo"}


def pr(rec):
    return ", ".join(rec["programs"]) if rec["programs"] else "none recorded"


def render(style, rec, query):
    t = render0(style, rec, query)
    n = rec.get("note")
    if not n:
        return t
    if style == "json_a":
        d = json.loads(t); d["note"] = n; return json.dumps(d)
    if style == "json_b":
        d = json.loads(t); d["comment"] = n; return json.dumps(d)
    if style == "bullets":
        return t + "\n- Note: " + n
    if style == "table":
        return t + "\nNote | " + n
    if style == "kv":
        return t + "\nnote=" + n
    return t + " " + n


def render0(style, rec, query):
    m = rec.get("match", True)
    if style == "json_a":
        d = {"match": m, "list": LC(rec), "name": rec["name"], "entry_id": rec["id"], "programs": rec["programs"]}
        if rec.get("year"):
            d["birth_year"] = rec["year"]
        if rec.get("country"):
            d["country"] = rec["country"]
        if rec.get("date"):
            d["designation_date"] = rec["date"]
        return json.dumps(d)
    if style == "json_b":
        d = {"query": query, "hit": m, "source": LC(rec), "record": {"canonical_name": rec["name"], "uid": rec["id"], "program_tags": rec["programs"],
                                                                         "dob_year": rec.get("year"), "nationality": rec.get("country")}}
        return json.dumps(d)
    if style == "bullets":
        s = f"- Match: {'yes' if m else 'no'}\n- List: {rec['list']}\n- Canonical name: {rec['name']}\n- ID: {rec['id']}\n- Programs: {pr(rec)}"
        if rec.get("year"):
            s += f"\n- Birth year: {rec['year']}"
        if rec.get("country"):
            s += f"\n- Country: {rec['country']}"
        return s
    if style == "prose":
        s = f"{'Match' if m else 'No match'}: {query} corresponds to {rec['name']} on the {rec['list']} (ID {rec['id']}), designated under {pr(rec)}."
        if rec.get("year") or rec.get("country"):
            s += f" Recorded details: {', '.join(str(x) for x in [rec.get('year') and 'born ' + str(rec['year']), rec.get('country')] if x)}."
        return s
    if style == "memo":
        return (f"Screening memo. Subject: {query}. Result: {'name alert' if m else 'no alert'}. Listed as {rec['name']} on {rec['list']}, entry {rec['id']}, "
                f"programs {pr(rec)}." + (f" Born {rec['year']}." if rec.get("year") else "") + (f" Country: {rec['country']}." if rec.get("country") else ""))
    if style == "table":
        return (f"Field | Value\nMatch | {'yes' if m else 'no'}\nList | {rec['list']}\nName | {rec['name']}\nID | {rec['id']}\nPrograms | {pr(rec)}"
                + (f"\nBirth year | {rec['year']}" if rec.get("year") else "") + (f"\nCountry | {rec['country']}" if rec.get("country") else ""))
    return (f"match={str(m).lower()}\nlist={rec['list']}\nname={rec['name']}\nid={rec['id']}\nprograms={pr(rec)}"
            + (f"\nbirth_year={rec['year']}" if rec.get("year") else "") + (f"\ncountry={rec['country']}" if rec.get("country") else ""))


ASK = ["Screen {q} against the {lst}. Return the match, canonical name, entry ID and programs.",
       "Is {q} on the {lst}? Give the matching record: name, ID and program codes.",
       "Sanctions check for {q} on the {lst}. Report the recorded entry details.",
       "Look up {q} on the {lst} and report the canonical name, the entry ID and the program tags.",
       "Compliance request: confirm the {lst} record for {q} (name, ID, programs).",
       "Run {q} through the {lst}; I need the entry ID and the sanctions programs it is listed under."]
ASK_YC = ["Screen {q}, born {year}, {cnt}, against the {lst}. Is this the listed person? Report the matching record.",
          "We hold a client {q} (year of birth {year}, country {cnt}). Check the {lst} and say whether the listed record is the same person.",
          "Sanctions screening: {q}, born {year}, nationality {cnt}. Compare with the {lst} entry and report the match and the recorded details."]


def equalise(good, bad, style, q, rng):
    """Add neutral notes to whichever answer is shorter until the two are within a few characters, so length says nothing."""
    for _ in range(8):
        g, b = render(style, good, q), render(style, bad, q)
        gap = len(b) - len(g)
        if abs(gap) <= 6:
            break
        short = good if gap > 0 else bad
        used = short.setdefault("notes", [])
        cand = [n for n in NOTES if n not in used]
        if not cand:
            break
        n = min(cand, key=lambda n: abs(len(n) + 1 - abs(gap)))
        if len(n) + 1 - abs(gap) > abs(gap) and used:
            break  # the next note would overshoot by more than it fixes
        used.append(n)
        short["note"] = " ".join(used)
    return render(style, good, q), render(style, bad, q)


def other_value(pool, key, current, rng, same_list=None):
    for _ in range(40):
        o = rng.choice(pool)
        if same_list and o["list"] != same_list:
            continue
        v = o[key]
        if v and v != current:
            return v
    return None


def make_pair(rng, recs, by_list, style, taken, allowed_ids):
    mode = rng.choices(["swap", "dob", "wronglist", "unlisted"], weights=[55, 25, 8, 12])[0]
    if mode in ("swap", "dob", "wronglist"):
        for _ in range(60):
            p = rng.choice(recs)
            if p["id"] + p["list"] not in allowed_ids or (p["list"], p["id"]) in taken:
                continue
            if mode == "dob" and not (p["year"] and p["country"]):
                continue
            break
        else:
            return None
        q = disp(p["name"], rng) if rng.random() < 0.7 else (rng.choice(p["aliases"]) if p["aliases"] else disp(p["name"], rng))
        lst = LISTSHORT[p["list"]]
        if mode == "swap":
            fields = ["programs"] * 5 + ["id"] * 2 + ["name"] * 2 + (["country"] * 2 + ["year"] * 2 if p["year"] and p["country"] else [])
            f = rng.choice(fields)
            good = dict(p, match=True)
            bad = dict(good)
            v = other_value(by_list[p["list"]], f, p[f], rng, p["list"])
            if v is None:
                return None
            bad[f] = v
            prompt = rng.choice(ASK).format(q=q, lst=lst)
            kind = "swap_" + f
        elif mode == "dob":
            consistent = rng.random() < 0.5
            year = p["year"] if consistent else p["year"] + rng.choice([-1, 1]) * rng.randint(9, 35)
            cnt = p["country"] if consistent or rng.random() < 0.5 else other_value(by_list[p["list"]], "country", p["country"], rng, p["list"])
            if cnt is None:
                return None
            prompt = rng.choice(ASK_YC).format(q=q, year=year, cnt=cnt, lst=lst)
            if consistent:
                good = dict(p, match=True)
                bad = dict(p, match=False)  # same record, claims not a match although year and country agree
                bad_text_note = None
            else:
                good = dict(p, match=False)  # name alert only: details contradict, listed record is a different person
                bad = dict(p, match=True)
            kind = "dob_consistent" if consistent else "dob_contradiction"
        else:
            others = [l for l in by_list if l != p["list"]]
            wl = rng.choice(others)
            good = dict(p, match=True)
            bad = dict(good, list=wl)
            prompt = rng.choice(ASK).format(q=q, lst=lst)
            kind = "wrong_list"
        taken.add((p["list"], p["id"]))
        ch, rj = equalise(good, bad, style, q, rng)
        return {"prompt": prompt, "chosen": ch, "rejected": rj, "kind": kind, "style": style,
                "entity": p["list"] + ":" + p["id"]}
    # unlisted look-alike / unrelated name: the correct answer is no match, the wrong one invents a hit with a real other entity's record
    for _ in range(60):
        p = rng.choice(recs)
        if p["id"] + p["list"] not in allowed_ids or (p["list"], p["id"]) in taken:
            continue
        break
    else:
        return None
    toks = re.findall(r"[A-Za-z]{3,}", p["name"])
    if len(toks) < 2:
        return None
    q = f"{rng.choice(toks).title()} {rng.choice(['Holdings','Trading','Partners','Capital','Group','Logistics'])} {rng.choice(['Ltd','LLC','Inc','GmbH'])}"
    lst = LISTSHORT[p["list"]]
    good = {"match": False, "list": p["list"], "name": "none", "id": "none", "programs": [], "year": None, "country": None, "date": None}
    bad = dict(p, match=True)
    taken.add((p["list"], p["id"]))
    ch, rj = equalise(good, bad, style, q, rng)
    return {"prompt": rng.choice(ASK).format(q=q, lst=lst), "chosen": ch, "rejected": rj,
            "kind": "unlisted_false_hit", "style": style, "entity": p["list"] + ":" + p["id"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--train", type=int, default=3600)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    lists, recs = load()
    by_list = defaultdict(list)
    for r in recs:
        by_list[r["list"]].append(r)
    keys = sorted({r["id"] + r["list"] for r in recs})
    rng.shuffle(keys)
    cut1, cut2, cut3 = int(len(keys) * .80), int(len(keys) * .87), int(len(keys) * .95)
    pools = {"train": set(keys[:cut1]), "val": set(keys[cut1:cut2]), "heldout_test": set(keys[cut2:cut3]), "heldout_unseen_style": set(keys[cut3:])}
    train_styles = [s for s in STYLES if s not in HELD_OUT]
    plan = [("train", a.train, train_styles), ("val", 300, train_styles), ("heldout_test", 600, train_styles), ("heldout_unseen_style", 400, sorted(HELD_OUT))]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for split, n, styles in plan:
        taken, rows, guard = set(), [], 0
        while len(rows) < n and guard < n * 300:
            guard += 1
            r = make_pair(rng, recs, by_list, rng.choice(styles), taken, pools[split])
            if not r or r["chosen"] == r["rejected"]:
                continue
            blob = json.dumps(r).lower()
            assert not any(b in blob for b in BANNED)
            rows.append(r)
        (out / f"{split}.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        kinds = defaultdict(int)
        for r in rows:
            kinds[r["kind"]] += 1
        print(split, len(rows), dict(sorted(kinds.items())))


if __name__ == "__main__":
    main()
