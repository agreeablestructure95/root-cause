import json
import pytest
from rootcause.oncall import LOOKS, RULES, SETUPS, TOOLS, follow, look
from rootcause.run import cases, mark
from rootcause.shop import *

everything = [(k, w) for k in KINDS for w in WHERE[k]]

@pytest.mark.parametrize("kind,where", everything)
def test_every_outage_starts_on_time_reaches_the_customer_and_leaves_evidence(kind, where):
    s = build(5, kind, where); m = s.metrics; calm = max(m["website"]["errors"][:20]); assert calm < .06
    if kind != "slow query": assert sum(m["website"]["errors"][-10:]) / 10 > 1.5 * sum(m["website"]["errors"][:20]) / 20, "nobody would have been paged"
    else: assert sum(m[where]["ms"][-10:]) > 5 * sum(m[where]["ms"][:10])
    clue = {"bad release": "Error|Exception", "memory leak": "Out of memory", "slow query": "Slow query", "disk full": "no space", "expired certificate": "certificate has expired", "provider down": None, "traffic spike": "queue is", "wrong setting": "limit:|max_", "connections used up": "Connection limit"}[kind]
    if kind == "provider down": assert "bank-api" in logs(s, "payments")
    else: import re; assert re.search(clue, "\n".join(logs(s, x) for x in NAMES if x not in OUTSIDE)), "the logs hold no clue"

def test_the_same_seed_is_the_same_outage(): assert build(7).logs == build(7).logs and build(7).metrics == build(7).metrics and build(7).logs != build(8).logs
def test_changes_happen_before_the_trouble_and_mislead():
    for i in range(40): s = build(i); assert all(0 <= t <= 36 for t, _ in s.changes) and len(s.changes) >= 2
def test_numbers_make_sense():
    for i in range(30):
        s = build(i)
        for n in NAMES: m = s.metrics[n]; assert all(0 <= v <= 1 for v in m["errors"]) and all(v <= 100 for v in m["cpu"] + m["mem"]) and all(v > 0 for v in m["ms"])
def test_practice_and_held_out_are_different_outages():
    a, b = cases("practice"), cases("held-out"); assert len(a) == 9 and len(b) == 36 and not {x[0] for x in a} & {x[0] for x in b}; assert {k: sum(x[1] == k for x in b) for k in KINDS} == dict.fromkeys(KINDS, 4)

class Eager:
    """Always wants one more look, and always blames the same thing."""
    calls = 0
    def chat(self, messages, tools=None, seed=0, limit=500, schema=None):
        self.calls += 1
        if schema: return {"content": json.dumps({"reason": "r", "service": "orders-db", "cause": "disk full"})}
        if tools: n = tools[0]["function"]["name"]; return {"content": "", "tool_calls": [{"id": "1", "function": {"name": n, "arguments": json.dumps({"service": "checkout"})}}] * 2}
        return {"content": "Orders-db is full."}
@pytest.mark.parametrize("setup", list(SETUPS))
def test_nobody_gets_more_looks_than_anybody_else(setup):
    s = build(1, "disk full", "orders-db"); answer, team = SETUPS[setup][1]([Eager()], s, 0); assert sum(len(t["looks"]) for t in team) == LOOKS * (3 if setup == "rich" else 1) and mark(s, answer) == {"service_right": True, "right": True}
def test_a_wrong_name_is_an_answer_not_a_crash(): s = build(1); assert "no service" in look(s, "metrics", {"service": "nope"}) and "no tool" in look(s, "x", {}) and "can't be read" in look(s, "logs", {"service": "bank-api"})
def test_marking(): s = build(1, "disk full", "orders-db"); assert mark(s, {"service": "orders-db", "cause": "slow query"}) == {"service_right": True, "right": False}
