"""One agent on call, or several. Everyone gets the same total number of looks at the system, so a team can't win just by looking more."""
import json, re
from collections import Counter
from .shop import CALLS, KINDS, NAMES, alert, calls, changes, logs, metrics

LOOKS = 12
MAP = "; ".join(f"{a} calls {', '.join(b)}" for a, b in CALLS.items() if b)
ROOT = "Services pass trouble upwards: when one breaks, everything that calls it looks broken too. The service with the most errors is often a victim. Look for the one that has trouble of its own while the services it calls are fine."
TASK = f"You are on call for an online shop. Something broke in the last hour and you have to find the one root cause.\n\nHow it fits together: {MAP}.\n\n{ROOT}\n\nPossible causes:\n" + "\n".join(f"- {k}: {v}" for k, v in KINDS.items())
def tool(name, what, service=True): return {"type": "function", "function": {"name": name, "description": what, "parameters": {"type": "object", "properties": {"service": {"type": "string", "enum": NAMES}} if service else {}, "required": ["service"] if service else []}}}
TOOLS = {"metrics": tool("metrics", "Error rate, response time, load, cpu and memory of one service over the hour"), "logs": tool("logs", "The latest log lines of one service"), "calls": tool("calls", "Which of one service's calls are failing, in both directions"), "changes": tool("changes", "Every release and settings change today", False)}
VERDICT = {"type": "object", "properties": {"reason": {"type": "string", "maxLength": 400}, "service": {"type": "string", "enum": NAMES}, "cause": {"type": "string", "enum": list(KINDS)}}, "required": ["reason", "service", "cause"]}

def look(shop, name, args):
    s = str(args.get("service", "")); return {"metrics": lambda: metrics(shop, s), "logs": lambda: logs(shop, s), "calls": lambda: calls(shop, s), "changes": lambda: changes(shop)}.get(name, lambda: f"There is no tool called {name}.")()

def investigate(model, shop, brief, looks, tools=tuple(TOOLS), seed=0, known=""):
    """Look around until the looks run out or the agent has seen enough. Returns the conversation and what was looked at."""
    chat = [{"role": "system", "content": TASK + "\n\n" + brief}, {"role": "user", "content": alert(shop) + (f"\n\nWhat your colleagues found so far:\n{known}" if known else "") + f"\n\nYou can look {looks} times. Look at one thing at a time."}]; seen = []
    while len(seen) < looks:
        said = model.chat(chat, [TOOLS[t] for t in tools], seed, 300); asked = said.get("tool_calls") or []
        if not asked: chat.append({"role": "assistant", "content": said.get("content") or "I have seen enough."}); break
        asked = asked[:looks - len(seen)]; chat.append({"role": "assistant", "content": said.get("content") or "", "tool_calls": asked})
        for c in asked:
            try: args = json.loads(c["function"]["arguments"] or "{}"); args = args if isinstance(args, dict) else {}
            except ValueError: args = {}
            result = look(shop, c["function"]["name"], args); seen.append({"tool": c["function"]["name"], "service": args.get("service"), "result": result}); chat.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": result})
    return chat, seen

def decide(model, chat, seed=0, ask="Name the root cause now, as JSON: reason (one or two sentences), service, cause."):
    said = model.chat(chat + [{"role": "user", "content": ask}], None, seed, 400, VERDICT)
    try: v = json.loads(said["content"]); return {"service": str(v["service"]), "cause": str(v["cause"]), "reason": str(v.get("reason", ""))}
    except (ValueError, KeyError, TypeError): return {"service": "", "cause": "", "reason": "It gave no usable answer."}

def report(model, chat, seed=0):
    return (model.chat(chat + [{"role": "user", "content": "Your looks are used up. In at most four short sentences, tell your colleagues what you saw that matters, with service names and times, what looks healthy, and what you think the cause is."}], None, seed, 220).get("content") or "").strip()

def alone(models, shop, seed=0):
    chat, seen = investigate(models[0], shop, "You are working alone.", LOOKS, seed=seed); return decide(models[0], chat, seed), [{"who": "On call", "looks": seen}]

def specialists(models, shop, seed=0):
    parts = [("Metrics", "You are the metrics specialist. Your colleagues read the logs and the changes.", ("metrics", "calls")), ("Logs", "You are the logs specialist. Your colleagues look at the metrics and the changes.", ("logs", "calls")), ("Changes", "You check today's changes and whether they explain the trouble. Your colleagues look at metrics and logs.", ("changes", "metrics", "logs"))]; told, team = [], []
    for i, (who, brief, tools) in enumerate(parts): m = models[i % len(models)]; chat, seen = investigate(m, shop, brief, LOOKS // 3, tools, seed); said = report(m, chat, seed); told.append(f"{who}: {said}"); team.append({"who": who, "looks": seen, "said": said})
    lead = [{"role": "system", "content": TASK + "\n\nYou lead the call. You can't look yourself; you have three specialists' reports. They can be wrong, and they often blame a victim."}, {"role": "user", "content": alert(shop) + "\n\n" + "\n\n".join(told)}]; return decide(models[0], lead, seed), team

def relay(models, shop, seed=0):
    known, team = "", []
    for i, who in enumerate(("First", "Second", "Third")):
        m = models[i % len(models)]; chat, seen = investigate(m, shop, "You are part of a relay: check what the last person found, don't repeat their looks, and go further.", LOOKS // 3, seed=seed, known=known); last = i == 2
        said = "" if last else report(m, chat, seed); known += f"{who}: {said}\n"; team.append({"who": who, "looks": seen, "said": said})
    return decide(m, chat, seed), team

def vote(models, shop, seed=0, each=LOOKS // 3):
    """Three people look on their own, say what they think, hear each other, and vote."""
    team, first = [], []
    for i, who in enumerate(("Ana", "Joon", "Femi")): m = models[i % len(models)]; chat, seen = investigate(m, shop, "Two colleagues are investigating separately. You will compare notes afterwards.", each, seed=seed + i); v = decide(m, chat, seed); first.append((m, chat, v)); team.append({"who": who, "looks": seen, "said": f"{v['service']}, {v['cause']}: {v['reason']}"})
    notes = "\n".join(f"{t['who']}: {t['said']}" for t in team); final = [decide(m, chat, seed, f"Your colleagues' conclusions, each from different looks:\n{notes}\n\nWeigh their evidence against yours and give your final answer as JSON: reason, service, cause.") for m, chat, _ in first]
    for t, v in zip(team, final): t["final"] = f"{v['service']}, {v['cause']}"
    count = Counter((v["service"], v["cause"]) for v in final); best = max(count.values()); return next(v for v in final if count[v["service"], v["cause"]] == best), team

def rich_vote(models, shop, seed=0):
    """The same vote, but nobody shares a budget: three times the looks of anyone else. Separates "teams are worse" from "a third of the budget is worse"."""
    return vote(models, shop, seed, LOOKS)

# ---- no AI at all: the two rules of thumb a person would try first --------------------------
def loudest(shop):
    e = lambda s: sum(shop.metrics[s]["errors"][-10:]); return {"service": max((s for s in NAMES if s != "website"), key=e), "cause": "bad release", "reason": "It has the most errors."}, []
WORDS = [("no space left", "disk full"), ("Slow query", "slow query"), ("Out of memory", "memory leak"), ("certificate has expired", "expired certificate"), ("Connection limit", "connections used up"), ("queue is", "traffic spike"), ("limit:", "wrong setting"), ("max_", "wrong setting"), ("Error", "bad release"), ("Exception", "bad release")]
def follow(shop):
    """Follow the failing calls down to the last service that fails, then match its log lines against a list of known phrases."""
    at, looks = "gateway", []
    while True:
        worst = max(CALLS[at], key=lambda d: sum(shop.links[at, d][-10:]) + sum(shop.metrics[d]["errors"][-10:]), default=None); looks.append({"tool": "calls", "service": at})
        if worst is None or sum(shop.links[at, worst][-10:]) + sum(shop.metrics[worst]["errors"][-10:]) < .4: break
        up, at = at, worst
        if re.search("certificate has expired", logs(shop, up)): return {"service": at, "cause": "expired certificate", "reason": "The caller's log says so."}, looks
    text = logs(shop, at); looks.append({"tool": "logs", "service": at}); cause = "provider down" if at == "bank-api" else next((c for w, c in WORDS if w in text), "bad release"); return {"service": at, "cause": cause, "reason": "It is the last one failing."}, looks

SETUPS = {"alone": ("One agent", alone), "specialists": ("Three specialists and a lead", specialists), "relay": ("A relay of three", relay), "vote": ("Three who vote", vote), "rich": ("Three who vote, each with a full budget", rich_vote)}
RULES = {"loudest": ("Blame the loudest", loudest), "follow": ("Follow the failing calls", follow)}
