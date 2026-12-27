# Root Cause

**When an online shop breaks, does a team of AI agents find the cause better than one?**

**[Walk through the outages](https://agreeablestructure95.github.io/root-cause/)**

![One outage on the map, with where the agents looked](docs/page.jpg)

A shop made of 16 services goes down. One service is broken, and everything that depends on it looks broken too. The agents read metrics, logs and recent changes, and name the one cause.

## No team beat one agent

| Set-up | Looks | Outages solved | |
|---|---|---|---|
| One agent | 12 looks | 43 of 108 | 40% |
| Three specialists and a lead | 4 looks each | 37 of 108 | 34% |
| A relay of three | 4 looks each, passing notes | 41 of 108 | 38% |
| Three who vote | 4 looks each | 12 of 108 | 11% |
| Three who vote, each with a full budget | 12 looks each | 40 of 108 | 37% |
| *No AI: follow the failing calls* | | 31 of 36 | 86% |
| *No AI: blame the loudest* | | 4 of 36 | 11% |

- **Same budget, no gain.** Specialists and a relay land within luck of one agent (exact McNemar test, p = 0.43 and 0.82).
- **Splitting the work and voting is far worse** (12 of 108, p < 0.001). Four looks each is rarely enough to reach the source.
- **Three times the budget only gets voting back level.**
- **Copies agree with each other.** Three Qwens gave the same final answer in 36 of 36 outages, so the vote corrected nothing.
- **A short script beat them all.** It was written knowing how this shop breaks, so read it as what a good runbook is worth.

Per model:

| | One agent | Three specialists and a lead | A relay of three | Three who vote | Three who vote, each with a full budget |
|---|---|---|---|---|---|
| Gemma 4 E4B | 15/36 | 15/36 | 16/36 | 2/36 | 13/36 |
| Granite 4.2 3B | 4/36 | 4/36 | 2/36 | 1/36 | 6/36 |
| Qwen3.5 4B | 24/36 | 18/36 | 23/36 | 9/36 | 21/36 |
| One of each | – | 12/36 | 14/36 | 10/36 | – |

## How it is measured

- **Known answers.** The shop is simulated, with nine kinds of outage. An answer counts only if the service and the cause are both right.
- **Same total looks for every team**, so a team can't win by looking more. The last set-up breaks this on purpose.
- **36 new outages, run once,** after the prompts were settled on nine others. Slices that crashed when a model wrote a garbled request were repeated.
- **One blank cell:** the mixed team with a full budget each ran out of memory on the free machines.
- **All models are open** and ran on GitHub's free machines with [llama.cpp](https://github.com/ggml-org/llama.cpp). Raw runs are on the [`runs`](https://github.com/agreeablestructure95/root-cause/tree/runs/runs/final) branch.

**Limits.** One simulated shop, small models, 36 outages. The three models saw the same outages, so the 108 aren't independent. Larger models, or outages too big for one agent to read, could favour teams.

## Run it

```sh
python -m rootcause.run --help                         # needs a server that speaks the OpenAI chat format
python -m rootcause.score runs/final web/data          # numbers and outages for the page
python -m pytest
python -m http.server -d web
```

```
rootcause/shop.py    the shop, the outages, the metrics and the logs
rootcause/oncall.py  the five set-ups and the two rules without AI
rootcause/score.py   from raw runs to the page
```

Code: MIT. Typefaces: Hammersmith One and Cabin, SIL Open Font License.

Built by [Siddharth T. Selvan](https://agreeablestructure95.github.io/), with Claude as a coding assistant.
