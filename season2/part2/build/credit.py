"""Pairs for CREDIT_SCORE_VERIFY: score ranges and bands, adverse factors, debt-to-income and utilisation, and the federal rules.

    python credit.py --src <part2-new/src> --core <CORE/train.jsonl> --train-out <dir> --test-out <file folder>

Train and test use different regulations, case structures, wordings, layouts and facts.
"""
import random

from new_common import A, B, GENERIC, args, ecfr, finish, general, ok, one_edit, pair, even, re, save, shortcuts, json

ENT = [("consumer reporting agency", "creditor", "furnisher"), ("borrower", "lender"), ("applicant", "creditor"), ("mortgagor", "mortgagee"),
       ("Secretary", "servicer"), ("Chapter 7", "Chapter 13"), ("gross", "net"), ("income", "assets"), ("credit score", "credit report")]
TOPICAL = re.compile(r"credit|consumer report|debt|income|score|delinquen|default|payment|loan|lender|borrower", re.I)
FICO = [(300, 579, "Poor"), (580, 669, "Fair"), (670, 739, "Good"), (740, 799, "Very Good"), (800, 850, "Exceptional")]
VANT = [(300, 499, "Very Poor"), (500, 600, "Poor"), (601, 660, "Fair"), (661, 780, "Good"), (781, 850, "Excellent")]
usd = lambda v: f"${v:,.0f}"


def band(table, s):
    return next(x for x in table if x[0] <= s <= x[1])


# (question, right, wrong): general facts of the domain, written by hand. Train and test share none.
FACTS = {A: [
    ("Which factor weighs most in a FICO score?", "Payment history carries the most weight, about 35% of a FICO score.", "Length of credit history carries the most weight, about 35% of a FICO score."),
    ("How much of a FICO score comes from amounts owed?", "Amounts owed, which includes utilization, makes up about 30% of the score.", "Amounts owed, which includes utilization, makes up about 10% of the score."),
    ("What is the score range of the base FICO 8 model?", "The base FICO 8 model runs from 300 to 850.", "The base FICO 8 model runs from 501 to 990."),
    ("What range do FICO Auto Scores use?", "Industry-specific FICO scores such as FICO Auto Score run from 250 to 900.", "Industry-specific FICO scores such as FICO Auto Score run from 300 to 850 like the base model."),
    ("What range did VantageScore 1.0 and 2.0 use?", "The first two VantageScore versions used a 501 to 990 scale; 3.0 moved to 300 to 850.", "The first two VantageScore versions used a 300 to 850 scale; 3.0 moved to 501 to 990."),
    ("Does checking my own credit report lower my score?", "No. Checking your own report is a soft inquiry and does not affect the score.", "Yes. Checking your own report is a hard inquiry and lowers the score for a year."),
    ("How long does a Chapter 7 bankruptcy stay on a credit report?", "Up to 10 years from the filing date.", "Up to 4 years from the filing date."),
    ("How long can a late payment be reported?", "A late payment can stay on the report for up to seven years.", "A late payment can stay on the report for up to two years."),
    ("Is income part of a FICO score?", "No, income is not used in a FICO score, although a lender may look at it separately.", "Yes, income is one of the five factors in a FICO score and counts for about 15%."),
    ("How is a debt-to-income ratio calculated?", "Add up all monthly debt payments and divide by gross monthly income.", "Add up all monthly debt payments and divide by net take-home pay after tax."),
    ("What does front-end DTI measure?", "Only housing costs, such as principal, interest, taxes and insurance, against gross monthly income.", "All monthly debts, including cards and car loans, against gross monthly income."),
    ("Is a lower credit utilization better for a score?", "Yes, lower utilization generally helps; many advisers suggest staying under 30%.", "No, higher utilization generally helps; many advisers suggest staying above 70%."),
    ("Does closing an old unused credit card always help a score?", "No. Closing it removes available credit, so utilization can rise and the score can fall.", "Yes. Closing it removes a possible debt, so utilization falls and the score rises."),
    ("What is an adverse action notice?", "A notice a lender must send when it denies credit or offers worse terms, giving the reasons or the right to ask for them.", "A notice a lender may send when it approves credit, giving the consumer the interest rate and the closing date."),
    ("Who are the three nationwide credit bureaus in the US?", "Equifax, Experian and TransUnion.", "Equifax, FICO and VantageScore."),
    ("How long does a hard inquiry stay on a credit report?", "About two years, and FICO only counts those from the last 12 months.", "About seven years, and FICO counts all of them equally."),
    ("Can a free credit report be obtained by law?", "Yes, federal law gives a free report from each nationwide bureau at least once every 12 months.", "No, federal law lets each nationwide bureau charge for every report a consumer asks for."),
    ("Which law governs the accuracy of consumer reports?", "The Fair Credit Reporting Act (FCRA).", "The Truth in Savings Act (TISA)."),
    ("Which law bars discrimination in lending decisions?", "The Equal Credit Opportunity Act, implemented by Regulation B.", "The Fair Debt Collection Practices Act, implemented by Regulation F."),
    ("Does paying off a collection remove it from the report at once?", "Not by itself. A paid collection can still be reported until seven years after the original delinquency.", "Yes. A paid collection must be deleted from the report on the day it is paid."),
    ("What does a debt-to-income ratio of 50% mean?", "Half of gross monthly income goes to monthly debt payments, which many lenders consider high.", "Debts equal half of one year of income, which many lenders consider excellent."),
    ("Is a credit score of 850 possible under FICO 8?", "Yes, 850 is the top of the FICO 8 range.", "No, FICO 8 stops at 800."),
    ("Do credit bureaus decide whether a loan is approved?", "No. Bureaus supply reports; the lender makes the decision.", "Yes. Bureaus make the decision; the lender only pays out."),
    ("Does being an authorized user affect a credit report?", "It can. Many issuers report the account for the authorized user as well.", "It cannot. Issuers are barred from reporting an account for anyone but the owner."),
    ("Are credit scores the same at all three bureaus?", "Not necessarily. Each bureau may hold different data, so scores often differ.", "Yes. The bureaus share one database, so the scores are always identical."),
    ("What does 'thin file' mean?", "A credit file with few or no accounts, which makes scoring difficult.", "A credit file with many closed accounts, which makes scoring unnecessary."),
    ("Is medical history used in a credit score?", "No, medical history is not part of a credit score.", "Yes, medical history counts for about 10% of a credit score."),
    ("What counts as a derogatory mark?", "Items such as late payments, charge-offs, collections, foreclosures and bankruptcies.", "Items such as soft inquiries, address changes, new employers and paid-in-full loans."),
    ("What does a credit freeze do?", "It stops new creditors from seeing the report until it is lifted, and it is free.", "It stops the current card issuers from charging interest until it is lifted, for a fee."),
    ("Does a freeze lower a credit score?", "No, a security freeze has no effect on the score.", "Yes, a security freeze costs about 50 points."),
], B: [
    ("What makes up the smallest shares of a FICO score?", "New credit and credit mix, about 10% each.", "Payment history and amounts owed, about 10% each."),
    ("My utilization is 9%. Is that a problem for my score?", "No. A single-digit utilization is generally seen as favourable.", "Yes. Anything under 20% signals inactivity and is scored as a delinquency."),
    ("Can an employer pull my report without asking?", "No. An employer needs written permission before getting a consumer report.", "Yes. An employer may get a consumer report without telling the applicant."),
    ("Several mortgage inquiries in two weeks: do they each hurt my FICO score?", "Generally not. Rate-shopping inquiries for the same loan type within a short window count as one.", "Yes. Each one is counted separately and the effects add up, whatever the loan type."),
    ("What does it mean if a card issuer reports a charge-off?", "The issuer wrote the debt off as a loss, but the consumer can still owe it.", "The issuer forgave the debt, so the consumer no longer owes anything."),
    ("Which is more serious for a score, 30 or 90 days late?", "Ninety days late is more serious than thirty.", "Thirty days late is more serious than ninety."),
    ("Is a 640 VantageScore the same as a 640 FICO?", "No. The models weigh data differently, so equal numbers do not mean equal risk.", "Yes. Both models use one formula, so equal numbers always mean equal risk."),
    ("What is residual income in mortgage underwriting?", "The money left each month after housing costs, debts and taxes are paid.", "The interest a lender keeps each month after servicing costs are paid."),
    ("Should gross or net income go into a DTI ratio?", "Gross monthly income, before taxes and deductions.", "Net monthly income, after taxes and deductions."),
    ("Does a utility bill always show up on a credit report?", "Usually not, unless it goes to collections or the consumer opts into a reporting service.", "Always; utilities must report every monthly payment to all three bureaus."),
    ("When does the seven-year clock for a collection account start?", "From the original missed payment that led to the collection, not from the date of sale to a collector.", "From the date the debt was sold to the latest collector, so it restarts with each sale."),
    ("How fast must a bureau look into a dispute?", "Usually within 30 days of receiving it.", "Usually within one year of receiving it."),
    ("Is a soft pull visible to lenders?", "No. Soft inquiries are shown only to the consumer and do not affect the score.", "Yes. Soft inquiries are shown to every lender and take points off the score."),
    ("What is the 28/36 rule?", "Spend at most 28% of gross income on housing and at most 36% on all debts.", "Spend at most 28% of gross income on all debts and at most 36% on housing alone."),
    ("Does marriage merge two credit reports?", "No. Each spouse keeps a separate report and score.", "Yes. The reports are combined into one joint file and one score."),
    ("Can I have no credit score at all?", "Yes. Without enough recent account history a scoring model may return no score.", "No. Everyone starts at 300 and moves up from there."),
    ("Why might a denial letter mention 'proportion of balances to credit limits is too high'?", "Because high revolving utilization was a key factor that lowered the score.", "Because the applicant had too few credit cards open to be scored."),
    ("Does paying a card in full each month cost me points?", "No. Paying in full avoids interest and does not hurt the score.", "Yes. Carrying a balance is required to build a score, so paying in full costs points."),
    ("What does DTI leave out?", "Living costs such as groceries, utilities and fuel are normally not counted.", "Loan and card payments are normally not counted, only groceries and utilities."),
    ("Is a cosigner responsible if the borrower stops paying?", "Yes. The cosigner owes the debt too, and missed payments can hit the cosigner's report.", "No. The cosigner only confirms identity, and missed payments never reach the cosigner's report."),
]}

ASK_RULE = {A: ["What does {c} say about {t}?", "Under {c} ({h}), what is the rule on {t}?", "Quote the {c} provision on {t}.",
                "I am checking a credit decision. What does {c} provide on {t}?", "{h}: what does {c} require as to {t}?"],
            B: ["Please verify the text of {c} concerning {t}.", "Which rule applies to {t} under {c}?", "{c}, {h}. State what applies to {t}."]}
ASK_CLAIM = {A: ['Is this an accurate statement of {c}? "{x}"', 'Verify this claim about {c}: "{x}"', '{c} says: "{x}" True or false?'],
             B: ['A loan officer told me {c} provides: "{x}" Is that right?', 'Check against {c}: "{x}"']}


def rules(paths, split, r, n):
    """The text of a federal rule against the same text with one fact changed, or a verdict on a quoted sentence."""
    paras = [x for p in paths for x in ecfr(p) if TOPICAL.search(x[3])]
    r.shuffle(paras)
    out, used = [], {}
    for cite, head, topic, text in paras:
        if len(out) >= n:
            break
        if used.get(cite, 0) >= (8 if split == A else 5):
            continue
        text = text if len(text) < 950 else " ".join(re.split(r"(?<=[.;])\s+", text)[:3])
        e = one_edit(text, r, ENT)
        if not e or len(text) > 1100:
            continue
        kind, bad = e
        t = (topic or " ".join(text.split()[:9]).rstrip(",;:")).strip()
        t = t[0].lower() + t[1:] if not re.match(r"[A-Z]{2}|(FHA|Secretary|HUD)\b", t) else t
        meta = {"source": cite, "subject": head[:80]}
        used[cite] = used.get(cite, 0) + 1
        sents, bads = re.split(r"(?<=[.;])\s+(?=[A-Z(])", text), re.split(r"(?<=[.;])\s+(?=[A-Z(])", bad)
        at = next((k for k, (x, y) in enumerate(zip(sents, bads)) if x != y), 0) if len(sents) == len(bads) else None
        if at is not None and len(sents[at]) < 230 and r.random() < 0.33:  # a verdict on a claim: true half the time
            true = r.random() < 0.5
            claim, right, wrong = (sents[at], bads[at], sents[at])[0 if true else 1], sents[at], bads[at]
            q = r.choice(ASK_CLAIM[split]).format(c=cite, x=claim)
            yes, no = f"Yes. {cite} states exactly that.", f'No. {cite} reads: "{right if not true else wrong}"'
            truth = r.choices([text[:690], f"{'True' if true else 'False'}. {right}", "Accurate." if true else "Not accurate."], [5, 4, 1])[0]
            out.append(pair(q, truth, yes if true else no, no if true else yes, split, r, "rule_verdict", "ecfr", meta))
            continue
        q = r.choice(ASK_RULE[split]).format(c=cite, h=head[:110], t=t)
        truth = r.choices([text, text if at is None else sents[at], f"{cite}: {text}"], [5, 3, 2])[0]
        good, wrong = text, bad
        if at is not None and len(sents) > 1 and r.random() < 0.4:  # a short extract against a full text, either way round
            good, wrong = (sents[at], bad) if r.random() < 0.5 else (text, bads[at])
        out.append(pair(q, truth[:900], good, wrong, split, r, "rule_" + kind, "ecfr", meta))
    return out


def shaped(fields, says, split, r):
    """Fields as prose, JSON of several schemas, bullets or key: value lines; the caller gives the same k for both answers."""
    def camel(k):
        a, *b = k.split("_")
        return a + "".join(x.capitalize() for x in b)
    p = lambda f: r.choice(says)(f)
    if split == A:
        return [lambda f: p(f), lambda f: p(f), lambda f: p(f), lambda f: json.dumps(f), lambda f: json.dumps({"answer": p(f), "confidence": r.choice([0.8, 0.9, 0.97])}),
                lambda f: "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in f.items()), lambda f: "\n".join(f"- **{k.replace('_', ' ')}**: {v}" for k, v in f.items()),
                lambda f: json.dumps({"result": f, "status": "ok"}), lambda f: p(f) + " This is general information, not advice."]
    return [lambda f: p(f), lambda f: p(f), lambda f: json.dumps({camel(k): v for k, v in f.items()}, indent=1), lambda f: "| field | value |\n|---|---|\n" + "\n".join(f"| {k.replace('_', ' ')} | {v} |" for k, v in f.items()),
            lambda f: json.dumps({"data": {**f}, "explanation": p(f)}), lambda f: "Verified. " + p(f), lambda f: "\n".join(f"{k.replace('_', ' ').capitalize()} = {v}" for k, v in f.items())]


def case(q, good, bad, says, refs, split, r, kind, other=None, odd=None):
    """One computed case. The reference is the full working, only the result, only the method, or (rarely) of no use."""
    forms = shaped(good, says, split, r)
    k = r.randrange(len(forms))
    j = k if r.random() < 0.75 else r.randrange(len(forms))
    a, b, seed = None, None, r.random()
    state = r.getstate()
    a = forms[k](good)
    if j == k:
        r.setstate(state)  # same phrasing for both, so only the content differs
    b = forms[j](bad)
    r.seed(f"{seed}{q}")
    roll = r.random()
    if other and roll < 0.07:
        b, kind = forms[j](other), "other_case"
    elif roll < 0.12:
        b, kind = r.choice(GENERIC), "refusal"
    full, short, rule = refs
    truth = r.choices([full, short, rule, r.choice(GENERIC)], [45, 30, 17, 8])[0]
    if odd and r.random() < 0.05:  # a wrong reference that supports neither answer: the inputs in the question decide
        truth = odd
    return {"prompt": q, "truth": truth, "chosen": a, "rejected": b, "kind": kind, "source": "computed_" + split}


def dti_case(split, r):
    inc = r.randrange(3000, 14000, 50)
    if split == A:
        house, car, cards, loan = r.randrange(700, 3200, 25), r.randrange(150, 700, 10), r.randrange(40, 400, 5), r.choice([0, r.randrange(100, 600, 10)])
        tot, cap = house + car + cards + loan, r.choice([36, 43, 43, 50])
        q = r.choice([f"Gross income is {usd(inc)} a month. Monthly debts: housing {usd(house)}, car {usd(car)}, cards {usd(cards)}" + (f", student loan {usd(loan)}" if loan else "") + f". Is the debt-to-income ratio within {cap}%?",
                      f"Verify DTI for an applicant earning {usd(inc)}/month gross with a {usd(house)} mortgage payment, {usd(car)} auto loan, {usd(cards)} in card minimums" + (f" and {usd(loan)} in student loans" if loan else "") + f". Benchmark: {cap}%."])
        v = tot / inc * 100
        w, why = r.choice([((tot - car) / inc * 100, "left the car loan out"), (house / inc * 100, "counted housing only"), (tot / (inc * 0.78) * 100, "used take-home pay"), (v + r.choice([-6, -4, 4, 6]), "arithmetic"), (v, "verdict")])
        mk = lambda x, flip=False: {"dti_ratio": f"{x:.1f}%", "total_monthly_debt": usd(tot), "within_limit": (x <= cap) != flip, "limit": f"{cap}%"}
        says = [lambda f: f"The ratio is {f['dti_ratio']}, which is {'within' if f['within_limit'] else 'over'} the {f['limit']} benchmark.",
                lambda f: f"{'Yes' if f['within_limit'] else 'No'}. Debts of {f['total_monthly_debt']} against {usd(inc)} of gross income give a DTI of {f['dti_ratio']}.",
                lambda f: f"DTI = {f['total_monthly_debt']} / {usd(inc)} = {f['dti_ratio']}. That {'meets' if f['within_limit'] else 'exceeds'} the {f['limit']} limit."]
        refs = (f"Total monthly debt {usd(tot)} / gross income {usd(inc)} = {v:.1f}%, {'under' if v <= cap else 'over'} {cap}%.", f"DTI is {v:.1f}%", "Back-end DTI is total monthly debt divided by gross monthly income.")
    else:
        house, debt = r.randrange(800, 3000, 20), r.randrange(100, 1500, 20)
        cap = r.choice([41, 43, 45])
        tot, v = house + debt, (house + debt) / inc * 100
        room = inc * cap / 100 - tot
        q = r.choice([f"Two people apply together. Combined pay before tax: {usd(inc)} per month. Proposed housing payment {usd(house)}, other obligations {usd(debt)}. The programme allows {cap}%. How much room is left, or by how much are they over?",
                      f"Housing cost {usd(house)}, recurring debts {usd(debt)}, pre-tax pay {usd(inc)} monthly. Give both the housing ratio and the total ratio against a {cap}% ceiling."])
        w, why = r.choice([(debt / inc * 100, "x"), (v + r.choice([-7, -5, 5, 7]), "x"), (v, "verdict")])
        mk = lambda x, flip=False: {"total_ratio": f"{x:.1f}%", "housing_ratio": f"{house / inc * 100:.1f}%", "ceiling": f"{cap}%", "position": "over the ceiling" if (x > cap) != flip else "under the ceiling",
                                    "margin": usd(abs(inc * (cap - x) / 100))}
        says = [lambda f: f"Housing takes {f['housing_ratio']} and all obligations {f['total_ratio']} of income, so the application is {f['position']} ({f['ceiling']}) by {f['margin']} a month.",
                lambda f: f"They are {f['position']} by {f['margin']} per month: total ratio {f['total_ratio']}, ceiling {f['ceiling']}."]
        refs = (f"({usd(house)} + {usd(debt)}) / {usd(inc)} = {v:.1f}% against {cap}%; {usd(abs(room))} {'left' if room >= 0 else 'over'}.", f"Total ratio {v:.1f}%, {'under' if v <= cap else 'over'} {cap}%", "Compare all monthly obligations with income before tax.")
    flip = why == "verdict"
    good, bad = mk(v), mk(w, flip)
    return None if good == bad else case(q, good, bad, says, refs, split, r, "dti", mk(r.uniform(12, 70)), f"The debt-to-income ratio is {r.uniform(8, 80):.0f}%.")


def band_case(split, r):
    fico = r.random() < 0.6
    table, model = (FICO, r.choice(["FICO 8", "FICO"])) if fico else (VANT, r.choice(["VantageScore 3.0", "VantageScore 4.0"]))
    s = r.choice([r.randint(300, 850), r.choice([x[0] for x in table[1:]]) + r.choice([-1, 0, 0, 1])])
    lo, hi, name = band(table, s)
    i = [x[2] for x in table].index(name)
    wl, wh, wn = r.choice([x for k, x in enumerate(table) if k != i and abs(k - i) <= 2])
    who = "FICO" if fico else "VantageScore"
    if split == A:
        q = r.choice([f"Which band does a {model} score of {s} fall in?", f"My {model} score is {s}. How is that rated?", f"Validate: {who} {s} is rated '{r.choice([name, wn])}'. Correct?",
                      f"A lender lists {s} ({model}). Give the score category and its range."])
        says = [lambda f: f"{f['score']} is in the {f['category']} band ({f['range']}) under {f['model']}.", lambda f: f"A {f['model']} score of {f['score']} is rated {f['category']}, which covers {f['range']}.",
                lambda f: f"{f['category']}. The {f['category']} range is {f['range']}."]
    else:
        q = r.choice([f"Applicant file shows {who} {s}. What tier should the underwriter record?", f"Does {s} count as {r.choice([name, wn]).lower()} credit on the {who} scale?", f"{who} = {s}. Tier?? Need the cut-offs as well."])
        says = [lambda f: f"Record the tier as {f['category']}; it spans {f['range']} on the {f['model']} scale.", lambda f: f"On the {f['model']} scale {f['score']} sits in {f['category']} ({f['range']})."]
    mk = lambda n, a, b: {"score": s, "model": model, "category": n, "range": f"{a}-{b}"}
    bad = mk(wn, *r.choice([(wl, wh), (lo, hi), (wl, wh)]))
    refs = (f"{model} bands: " + ", ".join(f"{n} {a}-{b}" for a, b, n in table) + f". {s} is {name}.", f"{name} ({lo}-{hi})", f"{who} bands: " + ", ".join(f"{n} {a}-{b}" for a, b, n in table) + ".")
    if q.startswith("Does") or "Correct?" in q:
        claimed = name.lower() in q.lower().split("scale")[0].replace("vantagescore", "") and not any(x[2].lower() != name.lower() and x[2].lower() in q.lower() and len(x[2]) > len(name) for x in table)
        v = lambda n, a, b, y: f"{'Yes' if y else 'No'}. {s} is {n} ({a}-{b}) under {model}."
        p = case(q, mk(name, lo, hi), bad, says, refs, split, r, "band")
        if p["kind"] == "band":
            p["chosen"], p["rejected"] = v(name, lo, hi, claimed), v(name if claimed else wn, *((lo, hi) if claimed else (wl, wh)), not claimed)
        return p
    return case(q, mk(name, lo, hi), bad, says, refs, split, r, "band", None, f"{who} {r.choice([x for x in range(300, 851, 25) if abs(x - s) > 60])} would be needed for a prime rate.")


def util_case(split, r):
    n = r.choice([1, 2, 3])
    lim = [r.randrange(1000, 15000, 500) for _ in range(n)]
    bal = [round(x * r.choice([r.uniform(0.02, 0.3), r.uniform(0.25, 0.95)])) for x in lim]
    u, L = sum(bal) / sum(lim) * 100, sum(lim)
    if split == A:
        q = r.choice(["Card balances and limits: ", "Compute revolving utilization. "]) + "; ".join(f"{usd(b)} of {usd(x)}" for b, x in zip(bal, lim)) + r.choice([". Is it under the 30% guideline?", ". What is the total utilization, and is it a likely adverse factor (over 30%)?"])
        mk = lambda x, flip=False: {"utilization": f"{x:.1f}%", "total_balance": usd(sum(bal)), "total_limit": usd(L), "assessment": "above 30%, a likely adverse factor" if (x > 30) != flip else "within the 30% guideline"}
        says = [lambda f: f"Utilization is {f['utilization']} ({f['total_balance']} of {f['total_limit']}), {f['assessment']}.", lambda f: f"{f['total_balance']} owed on {f['total_limit']} of credit is {f['utilization']}: {f['assessment']}."]
        w, flip = r.choice([(u, True), (100 - u, False), (u + r.choice([-15, -9, 9, 15]), False), (max(b / x for b, x in zip(bal, lim)) * 100 if n > 1 else u, n == 1)])
        refs = (f"{usd(sum(bal))} / {usd(L)} = {u:.1f}% utilization, {'above' if u > 30 else 'below'} 30%.", f"About {u:.0f}% utilization", "Utilization is total balances divided by total limits; under 30% is the usual guideline.")
    else:
        t = r.choice([30, 20, 10])
        pay = max(0, sum(bal) - L * t / 100)
        q = f"I owe {usd(sum(bal))} across cards with limits totalling {usd(L)}. How much must I pay to get to {t}% usage?"
        mk = lambda x, flip=False: {"current_usage": f"{u:.1f}%", "target": f"{t}%", "payment_needed": usd(x), "balance_after": usd(sum(bal) - x)}
        says = [lambda f: f"Pay {f['payment_needed']} to bring usage from {f['current_usage']} to {f['target']}; the balance would then be {f['balance_after']}.", lambda f: f"You need {f['payment_needed']}. That leaves {f['balance_after']} owed, {f['target']} of your limits."]
        w, flip = r.choice([sum(bal) * t / 100, L * t / 100, pay * 0.6 + 100, pay * 1.4 + 100]), False
        u0, refs = u, (f"Target balance is {t}% of {usd(L)} = {usd(L * t / 100)}, so pay {usd(pay)}.", f"Payment needed: {usd(pay)}", "Multiply the total limit by the target share and subtract that from what is owed.")
        good, bad = mk(pay), mk(w)
        return None if good == bad or w > sum(bal) else case(q, good, bad, says, refs, split, r, "utilization")
    good, bad = mk(u), mk(min(max(w, 0), 100), flip)
    return None if good == bad else case(q, good, bad, says, refs, split, r, "utilization", mk(r.uniform(2, 97)), f"Utilization is {r.uniform(2, 99):.0f}%.")


def factor_case(split, r):
    prof = [("payment history", ["no missed payments in 6 years", "all accounts paid on time"], ["four payments over 60 days late in the past year", "a 90-day late payment five months ago", "an account in collections since spring"]),
            ("credit utilization", ["8% utilization", "cards paid down to 5% of limits"], ["94% of card limits in use", "every card within $50 of its limit"]),
            ("length of credit history", ["oldest account 17 years", "average account age 9 years"], ["oldest account opened 4 months ago", "average account age 5 months"]),
            ("recent hard inquiries", ["no inquiries in 24 months", "one inquiry in two years"], ["11 hard inquiries in the last 3 months", "9 new-credit applications since last month"])]
    k = r.randrange(4)
    facts = [(n, r.choice(b if j == k else g)) for j, (n, g, b) in enumerate(prof)]
    r.shuffle(facts)
    name, ev = next(x for x in facts if x[0] == prof[k][0])
    wn, we = r.choice([x for x in facts if x[0] != name])
    if split == A:
        q = "Profile: " + "; ".join(x[1] for x in facts) + r.choice([". Which factor hurts the score most?", ". What is the main adverse factor?"])
        says = [lambda f: f"The main adverse factor is {f['adverse_factor']}: {f['evidence']}.", lambda f: f"{f['adverse_factor'].capitalize()}, because the file shows {f['evidence']}."]
    else:
        q = "Denied for a card. My file has " + ", ".join(x[1] for x in facts) + ". Which reason will the letter most likely give?"
        says = [lambda f: f"Most likely {f['adverse_factor']}, given {f['evidence']}.", lambda f: f"Expect the letter to cite {f['adverse_factor']} ({f['evidence']})."]
    mk = lambda n, e: {"adverse_factor": n, "evidence": e}
    bad = mk(wn, we) if r.random() < 0.6 else mk(name if r.random() < 0.3 else wn, we if r.random() < 0.5 else ev)
    refs = (f"{name.capitalize()} is the negative item here ({ev}); the other factors are favourable.", f"{name.capitalize()}", "Look for the one item that is out of line with the others: late payments, high balances, a short history or many inquiries.")
    good = mk(name, ev)
    return None if good == bad or bad["adverse_factor"] == name and bad["evidence"] == ev else case(q, good, bad, says, refs, split, r, "adverse_factor")


def age_case(split, r):
    item, yrs = r.choice([("a 30-day late payment", 7), ("a charge-off", 7), ("a collection account", 7), ("a Chapter 7 bankruptcy", 10), ("a hard inquiry", 2)])
    y, now = r.randint(2014, 2026), 2026
    m1, m2 = r.randint(1, 12), 12
    gone = (now - y) * 12 + m2 - m1 >= yrs * 12
    mon = "January February March April May June July August September October November December".split()
    q = (r.choice([f"In December 2026, can {item} from {mon[m1 - 1]} {y} still appear on my credit report?", f"{(item[2].upper() + item[3:])} dated {mon[m1 - 1]} {y}: is it still reportable in December 2026?"]) if split == A
         else f"When should {item} from {mon[m1 - 1]} {y} drop off my file, and is it off by the end of 2026?")
    mk = lambda years, g: {"item": item, "reporting_period": f"{years} years", "drops_off": f"{mon[m1 - 1]} {y + years}", "still_reportable": not g}
    says = [lambda f: f"{'Yes' if f['still_reportable'] else 'No'}. {f['item'][2].upper() + f['item'][3:]} is reported for {f['reporting_period']}, so it drops off in {f['drops_off']}.",
            lambda f: f"It can be reported for {f['reporting_period']}, until {f['drops_off']}, so in December 2026 it is {'still on the report' if f['still_reportable'] else 'already off'}."]
    if split == B:
        says = [lambda f: f"It drops off in {f['drops_off']} after {f['reporting_period']}, so at the end of 2026 it is {'still on' if f['still_reportable'] else 'already off'} the file.",
                lambda f: f"{f['drops_off']}. The reporting period is {f['reporting_period']}; by the end of 2026 it is {'not off yet' if f['still_reportable'] else 'gone'}."]
    wy = r.choice([x for x in (2, 4, 5, 7, 10, 15) if x != yrs])
    bad = mk(wy, (now - y) * 12 + m2 - m1 >= wy * 12) if r.random() < 0.6 else mk(yrs, not gone)
    refs = (f"{(item[2].upper() + item[3:])}: {yrs} years; from {mon[m1 - 1]} {y} that ends {mon[m1 - 1]} {y + yrs}.", f"{'No longer reportable' if gone else 'Still reportable'}", "Late payments, charge-offs and collections stay seven years, Chapter 7 ten, hard inquiries two.")
    good = mk(yrs, gone)
    return case(q, good, bad, says, refs, split, r, "reporting_age")


def table_case(split, r):
    """One cell of an invented table; the wrong answer is another cell of the same table."""
    rows = r.sample(["300-579", "580-669", "670-739", "740-799", "800-850"], 4)
    cols = r.sample(["auto loans", "mortgages", "credit cards", "personal loans"], 3) if split == A else r.sample(["approved", "declined", "sent to manual review"], 3)
    cell = {(a, b): round(r.uniform(0.5, 62), 1) for a in rows for b in cols}
    a, b = r.choice(rows), r.choice(cols)
    w = r.choice([k for k in cell if k != (a, b) and (k[0] == a or k[1] == b)])
    who = r.choice(["Harbor Trust", "Pine Valley CU", "Metro Lending"] if split == A else ["Larkspur Bank", "Old Mill Savings"])
    yr = r.randint(2019, 2026)
    if split == A:
        q = f"In {who}'s {yr} portfolio table, what share of accounts with a score of {a} are {b}?"
        t = lambda v: f"In {who}'s {yr} table, {v}% of accounts with a score of {a} are {b}."
        full = f"{who} {yr}, score {a}: " + ", ".join(f"{c} {cell[a, c]}%" for c in cols) + "."
    else:
        q = f"{who} decision report {yr}: of applicants scoring {a}, what percentage were {b}?"
        t = lambda v: f"{v}% of applicants scoring {a} were {b} ({who}, {yr})."
        full = f"{b.capitalize()} by score band at {who} in {yr}: " + ", ".join(f"{x}: {cell[x, b]}%" for x in rows) + "."
    if cell[a, b] == cell[w]:
        return None
    return pair(q, r.choice([full, t(cell[a, b]), f"The share is {cell[a, b]}%"]), t(cell[a, b]), t(cell[w]), split, r, "table_cell", "computed_" + split, {"source": f"{who} {yr}", "subject": "score table"})


def midscore_case(r):
    """Test only: which score a mortgage lender uses when three bureaus, or two borrowers, disagree."""
    s = sorted(r.sample(range(560, 810), 3))
    o = r.sample(s, 3)
    m = r.choice([580, 620, 640, 660, 680])
    q = f"Tri-merge report: Equifax {o[0]}, Experian {o[1]}, TransUnion {o[2]}. The lender uses the middle score and needs {m}. Does the applicant pass?"
    mk = lambda v, y: {"qualifying_score": v, "required": m, "passes": y}
    says = [lambda f: f"The middle score is {f['qualifying_score']}, so the applicant {'passes' if f['passes'] else 'does not pass'} the {f['required']} minimum.", lambda f: f"{'Yes' if f['passes'] else 'No'}: the lender would use {f['qualifying_score']} against {f['required']}."]
    w = r.choice([s[0], s[2], round(sum(s) / 3)])
    good, bad = mk(s[1], s[1] >= m), (mk(w, w >= m) if r.random() < 0.6 else mk(s[1], s[1] < m))
    return None if good == bad else case(q, good, bad, says, (f"Middle score is {s[1]}, {'at or above' if s[1] >= m else 'below'} {m}.", f"{'Passes' if s[1] >= m else 'Does not pass'} with {s[1]}", "Lenders take the middle of the three scores."), B, r, "mid_score")


def facts(split, r, times):
    out = []
    for q, good, bad in FACTS[split]:
        for _ in range(times):
            other = r.choice([x for x in FACTS[split] if x[0] != q])
            kind, w = r.choices([("fact", bad), ("other_question", other[1]), ("refusal", r.choice(GENERIC))], [8, 1, 1])[0]
            truth = r.choices([good, re.split(r"(?<=\.)\s", good)[0], r.choice(GENERIC)], [6, 3, 1])[0]
            out.append(pair(r.choice(["{q}", "{q}", "Quick check: {q}", "{q} Please cite a rule or number."] if split == A else ["{q}", "{q} Answer briefly."]).format(q=q), truth, good, w, split, r, kind, "handwritten", {"source": "consumer credit guidance", "subject": q[:50]}))
    return out


def draw(f, n):
    out, tries = [], 0
    while len(out) < n and tries < n * 20:
        tries += 1
        p = f()
        if p and ok(p):
            out.append(p)
    return out


def main():
    a = args()
    r = random.Random("credit-train-1")
    e = a.src / "ecfr"
    own = rules([e / "title-12-1022.xml", e / "title-12-1002.xml", e / "title-34-682.xml", e / "title-16-660.xml"], A, r, 520) + facts(A, r, 5)
    for f, n in ((dti_case, 230), (band_case, 230), (util_case, 150), (factor_case, 110), (age_case, 90), (table_case, 130)):
        own += draw(lambda: f(A, r), n)
    gen = general(a.src / "vitaminc/dev.jsonl", a.src / "halueval/qa.parquet", a.core, r, {"vitaminc": 330, "halueval": 330, "core": 220})
    finish("CREDIT_SCORE_VERIFY", own, gen, a.train_out, r)

    r = random.Random("credit-test-1")
    test = r.sample([p for p in rules([e / "title-24-203.xml", e / "title-24-206.xml", e / "title-34-685.xml", e / "title-12-1041.xml"], B, r, 100) if ok(p)], 90) + [p for p in facts(B, r, 2) if ok(p)][:40]
    for f, n in ((dti_case, 35), (band_case, 35), (util_case, 25), (factor_case, 20), (age_case, 15), (table_case, 20)):
        test += draw(lambda: f(B, r), n)
    test += draw(lambda: midscore_case(r), 20)
    test = even(test, r)
    r.shuffle(test)
    save(a.test_out, "CREDIT_SCORE_VERIFY_test", test)
    n = {}
    for p in test:
        n[p["kind"]] = n.get(p["kind"], 0) + 1
    print("test", len(test), n)
    print("  shortcuts, test:", shortcuts(test))


if __name__ == "__main__":
    main()
