"""Turn plan.json into one job per team, set-up and slice of the outages. "mixed" puts three different models in one team."""
import json, pathlib
here = pathlib.Path(__file__).parent; models = json.loads((here / "models.json").read_text()); plan = json.loads((here / "plan.json").read_text())
rows = [{"setup": s, "names": ",".join(t), "files": ",".join(models[m] for m in t), "part": f"{k}/{plan['parts']}", "file": f"{'+'.join(t)}.{s}.{k}"} for t in plan["teams"] for s in plan["setups"] if len(t) == 1 or s != "alone" for k in range(plan["parts"])]
if plan.get("only"): rows = [r for r in rows if r["file"] in plan["only"]]      # to repeat slices that crashed
for k, v in {"plan": json.dumps(rows), "set": plan["set"], "id": plan["id"]}.items(): print(f"{k}={v}")
