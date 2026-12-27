"""python -m rootcause.run --setup alone --models URL[,URL,URL] --names A[,B,C] --set practice --out runs/x.json"""
import argparse, json, pathlib, time
from .model import Model
from .oncall import RULES, SETUPS
from .shop import KINDS, WHERE, build

def cases(which):
    """Every kind of outage equally often. Practice and held-out outages come from different seeds."""
    n, base = {"practice": (1, 9000), "held-out": (4, 100)}[which]; out = []
    for i in range(n):
        for j, k in enumerate(KINDS): w = WHERE[k]; out.append((base + i * len(KINDS) + j, k, w[(i + (0 if which == "held-out" else 2)) % len(w)]))
    return out

def mark(shop, answer): s, c = answer["service"] == shop.where, answer["cause"] == shop.kind; return {"service_right": s, "right": s and c}

def main():
    p = argparse.ArgumentParser(); a = p.add_argument; a("--setup", choices=list(SETUPS), required=True); a("--models", default="http://127.0.0.1:8080/v1"); a("--names", default="local"); a("--set", default="practice"); a("--part", default="0/1"); a("--out", required=True); o = p.parse_args()
    models = [Model(u, n) for u, n in zip(o.models.split(","), o.names.split(","))]; k, n = map(int, o.part.split("/")); path = pathlib.Path(o.out); path.parent.mkdir(parents=True, exist_ok=True); rows = []; start = time.time()
    for seed, kind, where in cases(o.set)[k::n]:
        shop = build(seed, kind, where); before = sum(m.calls for m in models); answer, team = SETUPS[o.setup][1](models, shop, seed); rows.append({"seed": seed, "cause": kind, "service": where, "answer": answer, **mark(shop, answer), "team": team, "model_calls": sum(m.calls for m in models) - before})
        path.write_text(json.dumps({"setup": o.setup, "names": o.names.split(","), "set": o.set, "cases": rows}, ensure_ascii=False, indent=1), "utf8"); print(f"{time.time() - start:6.0f}s  {kind:20} {where:13} said {answer['service']}, {answer['cause']}  {'RIGHT' if rows[-1]['right'] else 'service only' if rows[-1]['service_right'] else 'wrong'}", flush=True)
if __name__ == "__main__": main()
