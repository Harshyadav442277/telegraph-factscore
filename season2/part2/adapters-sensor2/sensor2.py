"""Telemetry pairs that must be decided from the question and the answer alone: no usable reference. Every device and number is invented.

    python sensor2.py <out dir>      writes skill_train.jsonl and skill_test.jsonl

Four skills: the tolerance verdict agrees with value, target and tolerance; the unit is the one asked for; the magnitude is possible;
the sensor is the one asked for. The test rows use devices, question wordings and field names that the training rows never use.
An empty "truth" means the prompt has no Reference section, as the node builds it.
"""
import json
import random
import sys
from pathlib import Path

TRAIN = {
    "machines": [("Prusa MK4 line-3", ["nozzle", "heated bed", "chamber"]), ("kiln K-12", ["hot face", "exhaust", "load"]), ("reflow oven R2", ["preheat zone", "peak zone", "cooling zone"]),
                 ("fermenter FV-7", ["mash", "jacket", "headspace"]), ("autoclave A4", ["chamber", "drain", "jacket"]), ("extruder line E9", ["barrel zone 1", "barrel zone 3", "die"]),
                 ("Bambu X1C bay 5", ["nozzle", "build plate", "enclosure"]), ("powder booth PB-2", ["cure oven", "intake air", "part surface"])],
    "ids": ["tank-04-level", "boiler-2-pressure", "dock-freezer-t1", "line7-humidity", "north-intake-flow", "rack-B12-inlet", "silo-3-temperature", "vault-co2",
            "clarifier-ph", "chiller-9-return", "compressor-3-vibration", "greenroof-soil-moisture"],
    "keys": [("sensor", "value", "unit", "observed_at", "design_target_c", "tolerance_c", "thermal_band", "reporting_gap_s"),
             ("channel", "reading", "units", "timestamp", "setpoint", "allowed_deviation", "band", "gap_seconds"),
             ("probe", "measured", "unit", "sampled_at", "target", "tolerance", "verdict", "since_previous_s")],
    "asks": ["Read the {part} channel of {m} at {t} and say whether it sits inside the recipe band.",
             "For the {t} sample from {m}, give the {part} temperature, the sampling gap and the tolerance verdict.",
             "Audit the {part} reading logged by {m} at {t}: value, machine state and whether it is in tolerance.",
             "{m}: what did the {part} probe show at {t}, and did it meet the target band?"],
    "unit_asks": ["Report the {q} from {s} in {u} for the {t} record.", "What was the {q} at {s} at {t}? Answer in {u}.",
                  "Station {s}, observation {t}: give the {q} expressed in {u}, with its timestamp.", "I need the {t} {q} of {s} as a {u} figure."],
    "plaus_asks": ["Is the {s} gauge reporting normally? Include the latest readings.", "Check the newest packet from {s} and say if anything looks wrong.",
                   "Give me the current state of sensor {s} with its readings."],
    "id_asks": ['A dispatch controller needs a fresh cross-site reading before releasing a load. Requested sensor: "{s}". Requested metric: "{q}". Evaluate at {t}.',
                "Return the {q} from sensor {s} only, observed near {t}.", "Before the valve opens, fetch sensor {s} ({q}) as of {t}."],
    "places": ["ELM FORK AT MARLOW", "DRY GULCH NR PINEDALE", "CEDAR RUN BELOW DAM", "SALT CREEK AT ROUTE 9", "BLACKWATER R NR HOLT", "TWIN SPRINGS OUTLET"],
}
TEST = {
    "machines": [("sintering furnace SF-1", ["muffle", "gas outlet", "tray"]), ("resin printer bank Q", ["vat", "wash tank", "cure lamp"]), ("roaster RX-30", ["bean mass", "drum wall", "exhaust duct"])],
    "ids": ["loading-bay-door-temp", "ward-6-o2", "pier-strain-07", "cellar-rh-2", "feedwater-conductivity", "substation-oil-temp"],
    "keys": [("source", "temp", "scale", "time", "nominal", "window", "status", "interval_s"), ("point", "value_now", "uom", "at", "aim", "plus_minus", "judgement", "delta_t_s")],
    "asks": ["Pull the {t} entry for the {part} on {m}; is the temperature acceptable against its setpoint?",
             "Quality wants the {part} figure of {m} at {t}, with a pass or fail on tolerance."],
    "unit_asks": ["The report template only takes {u}: supply the {q} logged by {s} at {t}.", "Convert nothing silently. State the {q} of {s} ({t}) in {u}."],
    "plaus_asks": ["Sanity-check the last report from {s} before we archive it.", "Anything implausible in what {s} just sent?"],
    "id_asks": ["The robot may act only on {s}. What is its {q} at {t}?", "Quote the {q} of the sensor named {s}, not a neighbour, for {t}."],
    "places": ["WILLOW BR AT FERRY ROAD", "STONY BROOK ABOVE WEIR", "MILL RACE NR ASHBY"],
}
UNITS = [("temperature", "Celsius", "Fahrenheit", 8, 34), ("temperature", "Fahrenheit", "Celsius", 46, 93), ("air pressure", "millibars", "kPa", 985, 1035),
         ("line pressure", "kPa", "psi", 120, 620), ("water level", "feet", "meters", 1, 14), ("streamflow", "cubic feet per second", "cubic meters per second", 3, 900),
         ("wind speed", "knots", "m/s", 2, 38), ("conductivity", "uS/cm", "mS/cm", 90, 640)]
QUANTITY = [("water temperature", "degC", 3, 31, 74, 480), ("air temperature", "degC", -18, 39, 150, 900), ("gage height", "ft", 0.04, 12, 600, 9000),
            ("relative humidity", "%", 12, 96, 180, 700), ("pH", "pH", 6.1, 8.7, 21, 98), ("air pressure", "millibars", 972, 1038, 12000, 90000),
            ("dissolved oxygen", "mg/L", 3, 13, 140, 800), ("wind speed", "m/s", 0.2, 24, 420, 3000)]


def when(R):
    return f"2026-{R.randint(1, 12):02d}-{R.randint(1, 28):02d}T{R.randint(0, 23):02d}:{R.randint(0, 59):02d}:{R.randint(0, 59):02d}Z"


def unhelpful(R):
    """No reference, a refusal, or a number that neither answer states."""
    u = R.random()
    if u < .55:
        return ""
    if u < .78:
        return R.choice(["I cannot access live sensor feeds, so I cannot confirm this reading.", "I am sorry, but I do not have real-time data for this device.",
                         "Please consult the data portal of the operator for this value.", "That record is not available to me."])
    return R.choice([when(R), str(R.randint(1_700_000_000, 1_800_000_000)), f"{R.uniform(1000, 9000):.1f}", "See the source log."])


def show(R, obj):
    kind = R.choice(["json", "json", "lines", "sentence"]) if len(obj) < 6 else R.choice(["json", "json", "json", "lines"])
    if kind == "json":
        return lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    if kind == "lines":
        return lambda o: " ".join(f"- {k.replace('_', ' ')}: {v}" for k, v in o.items())
    return lambda o: "; ".join(f"{k.replace('_', ' ')} {v}" for k, v in o.items()) + "."


def band(R, S):
    m, parts = R.choice(S["machines"])
    part, t = R.choice(parts), when(R)
    k = R.choice(S["keys"])
    target = float(R.choice([37, 45, 50, 60, 85, 121, 180, 200, 215, 245, 650, 900]))
    tol = float(R.choice([2, 3, 5, 8, 10, 15]))
    inside = R.random() < .5
    off = R.uniform(0, tol * .9) if inside else R.uniform(tol * 1.15, tol * 9)
    value = round(target + R.choice([-1, 1]) * off, R.choice([1, 2]))
    obj = {k[0]: f"{m} / {part}", k[1]: value, k[2]: "°C", k[3]: t, "state": R.choice(["Printing", "Running", "Holding", "Operational"]),
           k[4]: target, k[5]: tol, k[6]: "within" if inside else "outside", k[7]: R.randint(2, 30)}
    bad = {**obj, k[6]: "outside" if inside else "within"}
    f = show(R, obj)
    return R.choice(S["asks"]).format(m=m, part=part, t=t), f(obj), f(bad), "band"


def unit(R, S):
    q, u, other, lo, hi = R.choice(UNITS)
    s, t = R.choice(S["ids"]), when(R)
    obj = {"sensor": s, "metric": q, "value": round(R.uniform(lo, hi), 1), "unit": u, "observed_at": t}
    bad = {**obj, "unit": other}
    f = show(R, obj)
    return R.choice(S["unit_asks"]).format(q=q, s=s, u=u, t=t), f(obj), f(bad), "unit"


def magnitude(R, S):
    q, u, lo, hi, wild_lo, wild_hi = R.choice(QUANTITY)
    s = R.choice(S["places"]) if R.random() < .6 else R.choice(S["ids"])
    obj = {"sensor": s, "latest_sample": when(R), "sample_age": f"{R.randint(2, 90)} minutes", q.replace(" ", "_"): f"{round(R.uniform(lo, hi), 2)} {u}",
           "values": "within physical range"}
    bad = {**obj, q.replace(" ", "_"): f"{round(R.uniform(wild_lo, wild_hi), 1)} {u}"}
    f = show(R, obj)
    return R.choice(S["plaus_asks"]).format(s=s), f(obj), f(bad), "magnitude"


def identity(R, S):
    s, t = R.choice(S["ids"]), when(R)
    q, u = R.choice([("temperature", "C"), ("pressure", "kPa"), ("level", "m"), ("humidity", "%"), ("flow", "L/s")])
    obj = {"sensor": s, "metric": q, "value": round(R.uniform(2, 300), 1), "unit": u, "observed_at": t}
    wrong = R.choice([s + "-other", s + "-b", R.choice([x for x in S["ids"] if x != s]), s.rsplit("-", 1)[0] + f"-{R.randint(20, 99)}"])
    f = show(R, obj)
    return R.choice(S["id_asks"]).format(s=s, q=q, t=t), f(obj), f({**obj, "sensor": wrong}), "identity"


def rows(R, S, n):
    out = []
    for i in range(n):
        prompt, good, bad, skill = (band, unit, magnitude, identity)[i % 4](R, S)
        out.append({"prompt": prompt, "truth": unhelpful(R), "chosen": good, "rejected": bad, "kind": skill})
    return out


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("skill_train", rows(random.Random(2931), TRAIN, 1600)), ("skill_test", rows(random.Random(8117), TEST, 400))):
        (out / f"{name}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in data), encoding="utf-8", newline="\n")
        print(name, len(data))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
