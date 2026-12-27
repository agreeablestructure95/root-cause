"""Raw runs to the page's data: python -m rootcause.score runs/held-out-1 web/data"""
import json, math, pathlib, sys
from .oncall import LOOKS, RULES, SETUPS
from .run import cases, mark
from .shop import KINDS, NAMES, alert, build

WHAT = {"alone": f"One model, {LOOKS} looks.", "specialists": f"Metrics, logs and changes, {LOOKS // 3} looks each. A lead who can't look decides from their reports.", "relay": f"{LOOKS // 3} looks each. Every one reads the last one's notes and goes further.", "vote": f"{LOOKS // 3} looks each, apart. Then they hear each other and vote.", "rich": f"The same vote with {LOOKS} looks each: three times the budget of anyone else."}
def interval(k, n, z=1.96):
    if not n: return [0, 1]
    p, d = k / n, 1 + z * z / n; mid, half = p + z * z / 2 / n, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n); return [max(0, (mid - half) / d), min(1, (mid + half) / d)]
def load(folder):
    runs = {}
    for f in sorted(pathlib.Path(folder).glob("*.json")): r = json.loads(f.read_text("utf8")); runs.setdefault((" + ".join(r["names"]), r["setup"]), []).extend(r["cases"])
    return {k: sorted(v, key=lambda c: c["seed"]) for k, v in runs.items()}
def tally(rows): n = len(rows); k = sum(r["right"] for r in rows); return {"n": n, "right": k, "service": sum(r["service_right"] for r in rows), "range": interval(k, n)}
def paired(a, b):
    """How often one set-up solved an outage the other missed, on the same outages, and the two-sided sign test on that."""
    a, b = {r["seed"]: r["right"] for r in a}, {r["seed"]: r["right"] for r in b}; both = a.keys() & b.keys(); x = sum(a[s] and not b[s] for s in both); y = sum(b[s] and not a[s] for s in both); n = x + y; p = min(1, 2 * sum(math.comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n) if n else 1; return {"only_first": x, "only_second": y, "p": round(p, 4)}

def export(folder, to, which="held-out"):
    runs = load(folder); to = pathlib.Path(to); to.mkdir(parents=True, exist_ok=True); shops = [build(*c) for c in cases(which)]; teams = sorted({t for t, _ in runs}, key=lambda t: (t.count("+"), t)); ids = [s for s in SETUPS if any(k[1] == s for k in runs)]
    out = {"set": which, "looks": LOOKS, "teams": teams, "setups": [{"id": s, "title": SETUPS[s][0], "what": WHAT[s]} for s in ids], "kinds": KINDS, "table": {t: {s: tally(runs[t, s]) for s in ids if (t, s) in runs} for t in teams}, "all": {s: tally([r for (t, x), rows in runs.items() if x == s and "+" not in t for r in rows]) for s in ids},
           "rules": {k: {"title": title, **tally([mark(shop, f(shop)[0]) for shop in shops])} for k, (title, f) in RULES.items()}, "against_alone": {s: paired([dict(r, seed=(t, r["seed"])) for (t, x), rows in runs.items() if x == "alone" for r in rows], [dict(r, seed=(t, r["seed"])) for (t, x), rows in runs.items() if x == s and "+" not in t for r in rows]) for s in ids if s != "alone"},
           "cases": [{"seed": s.seed, "cause": s.kind, "service": s.where, "alert": alert(s).split(". ", 1)[1], "errors": {n: [round(100 * v) for v in s.metrics[n]["errors"]] for n in NAMES}} for s in shops], "grid": {f"{t}|{s}": [[r["right"], r["service_right"]] for r in rows] for (t, s), rows in runs.items()}}
    for (t, s), rows in runs.items(): (to / f"{teams.index(t)}-{s}.json").write_text(json.dumps([{"answer": r["answer"], "right": r["right"], "service_right": r["service_right"], "team": r["team"]} for r in rows], ensure_ascii=False, separators=(",", ":")), "utf8")
    words = pathlib.Path(__file__).parent / "page.json"; out.update(json.loads(words.read_text("utf8")) if words.exists() else {})      # the text on the page
    (to / "results.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf8"); return out
if __name__ == "__main__":
    o = export(*sys.argv[1:4])
    for t, row in o["table"].items(): print(t, {s: f"{v['right']}/{v['n']}" for s, v in row.items()})
    print({s: f"{v['right']}/{v['n']}" for s, v in o["all"].items()}, {k: v["right"] for k, v in o["rules"].items()}, o["against_alone"])
