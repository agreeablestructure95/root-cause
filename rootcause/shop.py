"""An online shop made of fourteen services, simulated minute by minute, with one thing going wrong.

Trouble spreads the way it does in real systems: a slow database makes its callers slow, callers time out, their callers
return errors, and the service that shouts loudest is rarely the one that broke. The cause is known, so every diagnosis can be marked.
"""
import math, random
from dataclasses import dataclass, field

# who calls whom, and how much of the caller's work needs it
CALLS = {"website": {"gateway": 1.0}, "gateway": {"login": .5, "catalogue": .7, "basket": .4, "search": .3, "checkout": .15}, "catalogue": {"cache": 1.0, "catalogue-db": .15}, "search": {"search-index": 1.0},
         "basket": {"cache": .8, "orders-db": .3}, "checkout": {"payments": 1.0, "stock": 1.0, "orders-db": 1.0, "email": .9}, "payments": {"bank-api": 1.0}, "stock": {"orders-db": .8}, "login": {"accounts-db": .9},
         "email": {}, "cache": {}, "catalogue-db": {}, "orders-db": {}, "accounts-db": {}, "search-index": {}, "bank-api": {}}
OUTSIDE = {"bank-api"}; STORES = {"cache", "catalogue-db", "orders-db", "accounts-db", "search-index"}; NAMES = list(CALLS); CODE = [s for s in NAMES if s not in STORES | OUTSIDE]
SOFT = {("checkout", "email")}      # sent in the background, so a failure there does not stop the order
BASE = {s: {"ms": m, "cpu": c, "mem": e} for s, m, c, e in (("website", 18, 30, 45), ("gateway", 12, 35, 40), ("login", 25, 25, 38), ("catalogue", 22, 38, 50), ("search", 35, 42, 55), ("basket", 16, 22, 35), ("checkout", 40, 28, 42), ("payments", 30, 18, 33), ("stock", 20, 24, 36),
        ("email", 60, 15, 30), ("cache", 2, 20, 62), ("catalogue-db", 9, 35, 60), ("orders-db", 11, 40, 64), ("accounts-db", 8, 22, 52), ("search-index", 20, 45, 66), ("bank-api", 180, 0, 0))}
MINUTES, START = 60, 30

KINDS = {"bad release": "a new version of the service has a fault", "memory leak": "the service's memory climbs until it restarts, again and again", "slow query": "a database is slow because of one heavy query", "disk full": "a store has no disk space left, so writes fail",
         "expired certificate": "a service's security certificate ran out, so nobody can connect to it", "provider down": "an outside company's service is failing", "traffic spike": "far more visitors than the service can handle", "wrong setting": "a configuration change set a limit or timeout to a bad value",
         "connections used up": "a store refuses new connections because one caller holds too many"}
WHERE = {"bad release": [s for s in CODE if s not in ("website", "email")], "memory leak": ["catalogue", "search", "basket", "checkout", "stock", "login"], "slow query": ["catalogue-db", "orders-db", "accounts-db", "search-index"], "disk full": ["orders-db", "search-index", "accounts-db"], "expired certificate": ["payments", "login", "stock", "search"],
         "provider down": ["bank-api"], "traffic spike": ["website", "search", "login"], "wrong setting": ["gateway", "checkout", "basket", "payments"], "connections used up": ["orders-db", "accounts-db", "cache"]}
clock = lambda minute: f"14:{minute:02d}"

@dataclass
class Shop:
    seed: int; kind: str; where: str; metrics: dict = field(default_factory=dict); links: dict = field(default_factory=dict); logs: dict = field(default_factory=dict); changes: list = field(default_factory=list)

def build(seed, kind=None, where=None):
    r = random.Random(seed); kind = kind or r.choice(list(KINDS)); where = where or r.choice(WHERE[kind]); shop = Shop(seed, kind, where); t0 = START + r.randint(-6, 6); wave = r.uniform(0, 6)
    fail = {s: [0.0] * MINUTES for s in NAMES}; ms = {s: [0.0] * MINUTES for s in NAMES}; cpu = {s: [0.0] * MINUTES for s in NAMES}; mem = {s: [0.0] * MINUTES for s in NAMES}; load = {s: [0.0] * MINUTES for s in NAMES}; restarts = {s: [] for s in NAMES}; link = {(a, b): [0.0] * MINUTES for a in NAMES for b in CALLS[a]}
    order = []                                                     # callees first
    def visit(s):
        if s not in order: [visit(d) for d in CALLS[s]]; order.append(s)
    visit("website"); strength = r.uniform(.75, 1.15); hog = r.choice([c for c in CODE if where in CALLS[c]] or [where])
    for t in range(MINUTES):
        on = max(0.0, min(1.0, (t - t0) / 4)) * strength if t >= t0 else 0.0
        visitors = 100 * (1 + .08 * math.sin(t / 9 + wave)) * (1 + (3.6 * on if kind == "traffic spike" else 0)); flow = {s: 0.0 for s in NAMES}; flow["website"] = visitors
        if kind == "traffic spike" and where != "website": flow["website"] = 100 * (1 + .08 * math.sin(t / 9 + wave))
        for s in reversed(order):
            if kind == "traffic spike" and s == where and s != "website": flow[s] *= 1 + 4.2 * on
            for d, share in CALLS[s].items(): flow[d] += flow[s] * share
        normal = {s: 0.0 for s in NAMES}; normal["website"] = 100.0
        for s in reversed(order):
            for d, share in CALLS[s].items(): normal[d] += normal[s] * share
        for s in order:
            busy = flow[s] / normal[s]; own = .001 + .002 * r.random(); slow = 1.0; heat = busy; m = BASE[s]["mem"] + 1.5 * r.random()
            if busy > 1.6: slow *= 1 + (busy - 1.6) * 1.7; own += min(.6, (busy - 1.6) * .16)
            if s == where and on:
                if kind == "bad release": own += .42 * on; heat *= 1.1
                if kind == "memory leak":
                    climb = ((t - t0) % 9) / 8; m = min(99, BASE[s]["mem"] + (99 - BASE[s]["mem"]) * climb); slow *= 1 + 2.5 * climb * on
                    if (t - t0) % 9 == 8: own += .7; restarts[s].append(t)
                    else: own += .1 * climb
                if kind == "slow query": slow *= 1 + 28 * on; heat *= 1 + 1.35 * on; own += .05 * on
                if kind == "disk full": own += .55 * on
                if kind == "provider down": own += .8 * on; slow *= 1 + 6 * on
                if kind == "wrong setting": own += .33 * on; slow *= .9
            waits = 1.0; missing = 0.0; stuck = 0.0
            for d, share in CALLS[s].items():
                bad = fail[d][t]
                if d == where and on:
                    if kind == "expired certificate": bad = min(.99, .97 * on)
                    if kind == "connections used up": bad = min(.95, (.62 if s != hog else .3) * on)
                late = ms[d][t]; bad = 1 - (1 - bad) * (1 - max(0.0, min(.7, (late - 260) / 900)) if d != "bank-api" else 1 - max(0.0, min(.7, (late - 500) / 900)))
                link[s, d][t] = bad
                if (s, d) in SOFT: continue
                missing = 1 - (1 - missing) * (1 - bad * share); stuck += min(late, 900) * share * (.6 if late < 260 else 1)
            fail[s][t] = min(.99, 1 - (1 - own) * (1 - missing)); ms[s][t] = BASE[s]["ms"] * slow * r.uniform(.93, 1.08) + stuck; cpu[s][t] = min(99.0, BASE[s]["cpu"] * (.55 + .45 * heat) * r.uniform(.95, 1.06) * (1.7 if busy > 1.8 else 1)); mem[s][t] = m; load[s][t] = flow[s]
    shop.metrics = {s: {"errors": fail[s], "ms": ms[s], "cpu": cpu[s], "mem": mem[s], "load": load[s], "restarts": restarts[s]} for s in NAMES}; shop.links = link; write_logs(shop, r, t0, hog); write_changes(shop, r, t0)
    return shop

def write_logs(shop, r, t0, hog):
    m, k, w = shop.metrics, shop.kind, shop.where; out = {s: [] for s in NAMES if s not in OUTSIDE}; say = lambda s, t, level, text: out[s].append((min(59, max(0, t)), level, text)) if s in out else None
    chatter = ["Health check ok", "Finished scheduled clean-up", "Reloaded feature flags", "Rotated log file"]; worries = ["Retrying once after a slow response", "Cookie without a session, starting a new one", "Deprecated call to /v1/items", "Clock drift of 40 ms corrected"]
    for s in out:
        for _ in range(3): say(s, r.randint(0, 59), "info", r.choice(chatter))
        if r.random() < .5: say(s, r.randint(0, 59), "warn", r.choice(worries))
        for d in CALLS[s]:
            hot = [t for t in range(MINUTES) if shop.links[s, d][t] > .12]
            for t in sorted(r.sample(hot, min(3, len(hot)))):
                late = m[d]["ms"][t] > (500 if d == "bank-api" else 260)
                text = f"Could not connect to {d}: certificate has expired" if k == "expired certificate" and d == w else f"{d} refused the connection: too many clients" if k == "connections used up" and d == w else f"Timed out waiting for {d}" if late else f"{d} answered 500"
                say(s, t, "error", text)
    times = [t0 + 3, t0 + 9, t0 + 17]
    for t in times:
        if k == "bad release": say(w, t, "error", r.choice(["TypeError: 'price' is undefined in applyDiscount", "NullPointerException in SessionMapper.load", "KeyError: 'region' while reading the request"]))
        if k == "memory leak" and m[w]["restarts"]: say(w, r.choice(m[w]["restarts"]), "error", "Out of memory, process killed and restarted")
        if k == "slow query": say(w, t, "warn", f"Slow query: {r.randint(9, 28)} s, full scan of {r.randint(20, 90)} million rows, started by the nightly report job")
        if k == "disk full": say(w, t, "error", "Could not write: no space left on device")
        if k == "connections used up": say(w, t, "warn", f"Connection limit reached: 200 of 200 in use, 171 of them by {hog}")
        if k == "traffic spike": say(w, t, "warn", f"Request queue is {r.randint(800, 4000)} long, load is {r.uniform(3.4, 4.9):.1f} times normal")
        if k == "wrong setting": say(w, t, "error", {"gateway": "Upstream call cancelled after 5 ms (limit: 5 ms)", "checkout": "Refused: max_items_per_order is 0", "basket": "Dropped write: max_body_size is 1 byte", "payments": "Request cancelled after 10 ms (limit: 10 ms)"}[w])
    shop.logs = {s: sorted(v) for s, v in out.items()}

def write_changes(shop, r, t0):
    k, w = shop.kind, shop.where; out = []; people = ["Ana", "Joon", "Femi", "Lucie", "Omar"]
    if k == "bad release": out.append((t0 - 1, f"{r.choice(people)} released {w} v{r.randint(2, 9)}.{r.randint(0, 40)}.0"))
    if k == "wrong setting": out.append((t0 - 1, f"{r.choice(people)} changed settings for {w}"))
    if k == "memory leak": out.append((t0 - r.randint(12, 22), f"{r.choice(people)} released {w} v{r.randint(2, 9)}.{r.randint(0, 40)}.0"))
    for _ in range(r.randint(2, 4)):       # innocent changes, some of them just before the trouble starts
        s = r.choice([x for x in CODE if x != w]); t = r.choice([t0 - r.randint(1, 5), r.randint(0, max(1, t0 - 1))]); out.append((max(0, t), r.choice([f"{r.choice(people)} released {s} v{r.randint(2, 9)}.{r.randint(0, 40)}.0", f"{r.choice(people)} changed settings for {s}"])))
    shop.changes = sorted(out)

# ---- what an engineer can look at -------------------------------------------------
PEEK = (5, 20, 30, 35, 40, 45, 50, 55, 59)
def metrics(shop, service):
    if service not in NAMES: return f"There is no service called {service}. Services: {', '.join(NAMES)}"
    m = shop.metrics[service]; row = lambda key, form: " ".join(form(m[key][t]) for t in PEEK); out = [f"{service}, at " + " ".join(clock(t) for t in PEEK), "error rate %: " + row("errors", lambda v: f"{100 * v:.0f}"), "response ms: " + row("ms", lambda v: f"{v:.0f}"), "requests/s: " + row("load", lambda v: f"{v:.0f}")]
    if service not in OUTSIDE: out += ["cpu %: " + row("cpu", lambda v: f"{v:.0f}"), "memory %: " + row("mem", lambda v: f"{v:.0f}"), "restarts: " + (", ".join(clock(t) for t in m["restarts"]) or "none")]
    return "\n".join(out)
def logs(shop, service):
    if service in OUTSIDE: return f"{service} belongs to another company, so its logs can't be read."
    return "\n".join(f"{clock(t)} {level}: {text}" for t, level, text in shop.logs[service][-14:]) or "No lines." if service in shop.logs else f"There is no service called {service}. Services: {', '.join(NAMES)}"
def calls(shop, service):
    if service not in NAMES: return f"There is no service called {service}. Services: {', '.join(NAMES)}"
    now = lambda a, b: f"{100 * sum(shop.links[a, b][-10:]) / 10:.0f}% of calls failing"; down = [f"{service} calls {d}: {now(service, d)}" for d in CALLS[service]]; up = [f"{s} calls {service}: {now(s, service)}" for s in NAMES if service in CALLS[s]]
    return "\n".join(["In the last 10 minutes"] + down + up)
def changes(shop): return "\n".join(f"{clock(t)} {text}" for t, text in shop.changes) or "Nothing changed today."
def alert(shop): e = shop.metrics["website"]["errors"][-10:]; w = shop.metrics["website"]["ms"][-10:]; b = shop.metrics["website"]["ms"][:15]; return f"15:00. The shop's website is in trouble. In the last 10 minutes {100 * sum(e) / 10:.0f}% of page requests failed and a page took {sum(w) / 10:.0f} ms (normally {sum(b) / 15:.0f} ms)."
