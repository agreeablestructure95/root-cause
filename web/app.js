const $ = (s) => document.querySelector(s), NS = "http://www.w3.org/2000/svg", el = (t, p = {}, ...k) => { const e = Object.assign(document.createElement(t), p); e.append(...k.filter((x) => x != null)); return e; }, sv = (t, a = {}, ...k) => { const e = document.createElementNS(NS, t); for (const [n, v] of Object.entries(a)) e.setAttribute(n, v); e.append(...k); return e; };
const R = await (await fetch("data/results.json")).json(), cache = {}, at = { case: 0, setup: R.setups[0].id, team: 0, stop: 0 }, load = (t, s) => cache[t + s] ??= fetch(`data/${t}-${s}.json`).then((r) => { if (!r.ok) throw Error(r.status); return r.json(); });
const cap = (x) => x[0].toUpperCase() + x.slice(1), calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
// each customer journey is one line on the map
const LINES = [["Sign in", "#0a57b8", ["website", "gateway", "login", "accounts-db"]], ["Search", "#7a3aa0", ["website", "gateway", "search", "search-index"]], ["Browse", "#00965a", ["website", "gateway", "catalogue", "cache"], ["catalogue", "catalogue-db"]], ["Basket", "#e39a00", ["website", "gateway", "basket", "cache"], ["basket", "orders-db"]], ["Buy", "#0093a8", ["website", "gateway", "checkout", "payments", "bank-api"], ["checkout", "stock", "orders-db"], ["checkout", "email"], ["checkout", "orders-db"]]];
const WIDE = { w: 1100, h: 560, website: [80, 280], gateway: [265, 280], login: [480, 60], "accounts-db": [760, 60], search: [480, 140], "search-index": [760, 140], catalogue: [480, 220], "catalogue-db": [760, 210], cache: [760, 290], basket: [480, 300], checkout: [480, 420], payments: [730, 365], "bank-api": [960, 365], stock: [730, 450], "orders-db": [960, 450], email: [730, 520] };
const TALL = { w: 400, h: 596, website: [44, 32], gateway: [44, 88], login: [130, 136], "accounts-db": [290, 136], search: [130, 192], "search-index": [290, 192], catalogue: [130, 248], "catalogue-db": [290, 248], cache: [290, 304], basket: [130, 320], checkout: [130, 400], payments: [230, 444], "bank-api": [335, 444], stock: [230, 506], "orders-db": [335, 506], email: [230, 570] };
let L, nodes = {};
function track([x1, y1], [x2, y2], off, tall) {     // transit lines only run straight or at 45 degrees
  if (tall && Math.abs(x1 - x2) < 1) return `M${x1 + off} ${y1}V${y2}`;
  const dx = x2 - x1, dy = y2 - y1, k = Math.min(Math.abs(dy), Math.abs(dx) - 20), a = tall ? x1 + off : x1 + dx * .34 - k / 2 + (off * Math.sign(dy || 1)) * -.4;
  if (tall && y2 - y1 > 40 && x1 < 60) return `M${x1 + off} ${y1}V${y2 - 22 + off * .4}L${x1 + 22 + off * .6} ${y2}H${x2}`;
  const s = Math.max(x1 + 8, Math.min(a, x2 - k - 8)); return `M${x1} ${y1 + (dy ? 0 : off)}H${s}L${s + k} ${y2}${Math.abs(dy) > k ? "V" + y2 : ""}H${x2}`;
}
function draw() {
  const tall = innerWidth < 820; L = tall ? TALL : WIDE; const m = $("#map"); m.setAttribute("viewBox", `0 0 ${L.w} ${L.h}`); m.replaceChildren(); nodes = {}; const step = tall ? 6 : 9;
  LINES.forEach(([, colour, ...paths], i) => { const off = (i - 2) * step; for (const p of paths) for (let j = 0; j < p.length - 1; j++) { const trunk = p[j] === "website"; m.append(sv("path", { d: trunk ? (tall ? `M${L.website[0] + off} ${L.website[1]}V${L.gateway[1]}` : `M${L.website[0]} ${L.website[1] + off}H${L.gateway[0]}`) : track(L[p[j]], L[p[j + 1]], p[j] === "gateway" ? off : 0, tall), fill: "none", stroke: colour, "stroke-width": step - 1, "stroke-linejoin": "round" })); } });
  for (const n of Object.keys(L).filter((k) => k.length > 1)) {
    const [x, y] = L[n], big = n === "website" || n === "gateway", r = tall ? 11 : 14, g = sv("g", { "data-n": n }), below = tall ? !(x < 60) : true, shape = big ? sv("rect", { class: "st", x: x - r - (tall ? 6 : 0), y: y - r - (tall ? 0 : 12), width: 2 * r + (tall ? 12 : 0), height: 2 * r + (tall ? 0 : 24), rx: r }) : sv("circle", { class: "st", cx: x, cy: y, r });
    const bad = sv("circle", { class: "bad", cx: x, cy: y, r: 0 }), label = sv("text", below ? { x, y: y + (big && !tall ? r + 34 : r + (tall ? 17 : 21)), "text-anchor": "middle" } : { x: x + 32, y: y + 5 }); label.textContent = n; g.append(shape, bad, label); m.append(g); nodes[n] = { g, bad, x, y, r: r + (big ? 8 : 6) };
  }
}
function paint() { const e = R.cases[at.case].errors; for (const n in nodes) { const v = e[n][59]; nodes[n].bad.setAttribute("r", v < 3 ? 0 : 4 + (nodes[n].r - 4) * Math.sqrt(Math.min(1, v / 80))); } }

/* The board. One row an outage, and its result for whoever is sent. The letters flap over when the answer changes. */
const key = () => R.teams[at.team] + "|" + at.setup, SAY = (ok, near) => (ok ? "Found" : near ? "Close" : "Missed");
function flap(cell, text) { if (cell.dataset.is === text) return; cell.dataset.is = text; cell.replaceChildren(...[...text].map((c, i) => { const s = el("span", { textContent: c === " " ? "\u00a0" : c }); s.style.setProperty("--i", i); return s; })); }
const rows = R.cases.map((c, i) => { const b = el("button", { type: "button" }, el("span", { textContent: i + 1 }), el("span", { textContent: cap(c.cause) }), el("span", { textContent: c.service }), el("span", { className: "flap" })); b.onclick = () => { at.case = i; ride(true); }; const li = el("li", {}, b); $("#rows").append(li); return b; });
function board() {
  const grid = R.grid[key()]; rows.forEach((b, i) => { const [ok, near] = grid[i], word = SAY(ok, near); flap(b.lastChild, word); b.className = word.toLowerCase(); b.setAttribute("aria-current", i === at.case); b.setAttribute("aria-label", `Outage ${i + 1}, ${R.cases[i].cause} in ${R.cases[i].service}: ${word.toLowerCase()}`); });
  for (const b of $("#setups").children) { b.setAttribute("aria-pressed", b.value === at.setup); b.disabled = !R.grid[R.teams[at.team] + "|" + b.value]; } for (const b of $("#teams").children) b.setAttribute("aria-pressed", +b.value === at.team);
}
$("#setups").append(...R.setups.map((s) => el("button", { type: "button", value: s.id, textContent: s.title, title: s.what, onclick: () => { at.setup = s.id; ride(); } })));
$("#teams").append(...R.teams.map((t, i) => el("button", { type: "button", value: i, textContent: t.includes("+") ? "All three" : t, onclick: () => { at.team = i; if (!R.grid[key()]) at.setup = R.setups.find((s) => R.grid[t + "|" + s.id]).id; ride(); } })));

/* The train follows the tracks between the stations it checks. */
const roads = {}; for (const [, , ...paths] of LINES) for (const p of paths) for (let j = 0; j < p.length - 1; j++) { (roads[p[j]] ??= new Set()).add(p[j + 1]); (roads[p[j + 1]] ??= new Set()).add(p[j]); }
function way(a, b) { const from = { [a]: null }, line = [a]; for (const n of line) { if (n === b) break; for (const m of roads[n] ?? []) if (!(m in from)) { from[m] = n; line.push(m); } } const out = []; for (let n = b; n; n = from[n]) out.unshift(n); return out; }
let run = null, stops = [], train, timer = null;
function place(name, prior) {
  const p = nodes[name] ?? nodes.website, to = `translate(${p.x}px, ${p.y}px)`; if (prior && prior !== name && !calm) { const w = way(prior, name).map((n) => ({ transform: `translate(${nodes[n].x}px, ${nodes[n].y}px)` })); train.animate(w, { duration: 260 + 240 * w.length, easing: "cubic-bezier(.5,0,.2,1)" }); } train.style.transform = to;
}
const WHAT = { metrics: ["Checks the numbers at", "numbers"], logs: ["Reads the logs at", "logs"], calls: ["Checks the calls at", "calls"], changes: ["Reads today's changes", ""] };
function call(n) {
  const prior = stops[at.stop]?.service; at.stop = Math.max(0, Math.min(stops.length, n)); const s = stops[at.stop], end = at.stop === stops.length; $("#ticket").hidden = !end; $("#saw").hidden = $("#stop").hidden = end;
  for (const m of document.querySelectorAll("#map .seen")) m.remove(); for (const [name, ks] of Object.entries(Object.groupBy(stops.slice(0, at.stop + 1).filter((x) => nodes[x.service]), (x) => x.service))) { const p = nodes[name]; $("#map").insertBefore(sv("circle", { class: "seen", cx: p.x, cy: p.y, r: p.r + 5 + Math.min(4, ks.length) }), train); }
  $("#back").disabled = at.stop === 0; $("#next").disabled = end; if (!timer) $("#play").textContent = end ? "Ride again" : "Ride on";
  if (end) { const a = run.answer, c = R.cases[at.case]; $("#who").textContent = "Last stop"; place(a.service, prior); $("#ticket").className = SAY(run.right, run.service_right).toLowerCase(); $("#ticket").replaceChildren(el("h2", { textContent: run.right ? "Found it" : run.service_right ? "Right place, wrong cause" : "Wrong place" }), el("p", { textContent: `It blamed ${a.service || "nothing"}${a.cause ? ", " + a.cause : ""}.` }), ...(run.right ? [] : [el("p", { textContent: `It was ${c.service}, ${c.cause}.` })]), el("p", { className: "why", textContent: a.reason || "It gave no reason." })); flag(); }
  else { for (const f of document.querySelectorAll("#map .flag")) f.remove(); const at0 = s.service && nodes[s.service] ? s.service : prior ?? "website"; $("#who").textContent = `${run.team.length > 1 ? s.who + ", stop" : "Stop"} ${at.stop + 1} of ${stops.length}`; $("#stop").textContent = `${(WHAT[s.tool] ?? ["Tries"])[0]} ${s.tool === "changes" ? "" : s.service ?? "nowhere"}`; $("#saw").textContent = s.result; place(at0, prior && nodes[prior] ? prior : null); train.dataset.crew = s.crew; }
  history.replaceState(null, "", "#" + [at.case + 1, at.setup, at.team].join("/"));
}
function flag() { for (const f of document.querySelectorAll("#map .flag")) f.remove(); const f = nodes[R.cases[at.case].service]; $("#map").append(sv("g", { class: "flag" }, sv("path", { d: `M${f.x} ${f.y - 8}V${f.y - 48}l28 10-28 10` }))); }
function halt() { clearInterval(timer); timer = null; $("#play").textContent = at.stop === stops.length ? "Ride again" : "Ride on"; }
function go() { if (timer) return halt(); if (at.stop === stops.length) call(0); $("#play").textContent = "Stop"; timer = setInterval(() => { call(at.stop + 1); if (at.stop === stops.length) halt(); }, calm ? 2600 : 2100); }
async function ride(jump) {
  halt(); board(); draw(); paint(); train = sv("g", { class: "train" }, sv("rect", { x: -21, y: -13, width: 42, height: 26, rx: 9 }), sv("rect", { class: "glass", x: -13, y: -7, width: 11, height: 10, rx: 2 }), sv("rect", { class: "glass", x: 2, y: -7, width: 11, height: 10, rx: 2 })); $("#map").append(train);
  try { run = (await load(at.team, at.setup))[at.case]; } catch { $("#who").textContent = ""; $("#stop").hidden = false; $("#stop").textContent = "This run didn't load"; $("#saw").textContent = "Check your connection and pick it again."; return; }
  stops = run.team.flatMap((w, crew) => w.looks.map((l) => ({ ...l, who: w.who, crew }))); at.stop = 0; call(0); if (jump) { $(".line").scrollIntoView({ behavior: calm ? "auto" : "smooth" }); if (!calm) setTimeout(() => !timer && go(), 900); }
}
$("#back").onclick = () => { halt(); call(at.stop - 1); }; $("#next").onclick = () => { halt(); call(at.stop + 1); }; $("#play").onclick = go;

/* A track for each crew: the train stands as far along as the share of outages it solved. */
const crews = [...R.setups.map((s) => [s.title, R.all[s.id], s.what]), ["A short script, no AI", R.rules.follow, "Follows the failing calls and matches the logs against known phrases."]].sort((a, b) => b[1].right / b[1].n - a[1].right / a[1].n);
$("#track").append(...crews.map(([t, x, w], i) => { const d = el("div", { className: "lane" }, el("h3", { textContent: t }), el("p", { textContent: w }), el("div", { className: "rail" }, el("b", { textContent: `${x.right} of ${x.n}` }))); d.style.setProperty("--at", x.right / x.n); d.style.setProperty("--c", ["#d6001c", "#0a57b8", "#00965a", "#7a3aa0", "#0093a8", "#e39a00"][i]); return d; }));
$("#r-note").textContent = "Solved means both the service and the cause were right. The end of each track would be all of them.";
$("#findings").replaceChildren(...(R.findings ?? []).map(([h, p]) => el("article", {}, el("h3", { textContent: h }), el("p", { textContent: p })))); $("#how").replaceChildren(...(R.how ?? []).map((p) => el("p", { textContent: p }))); $("#headline").textContent = R.headline ?? "";
const [c0, s0, t0] = location.hash.slice(1).split("/"), asked = R.cases[c0 - 1] && R.setups.some((s) => s.id === s0) && R.teams[t0]; Object.assign(at, R.start ?? {}); if (asked) Object.assign(at, { case: c0 - 1, setup: s0, team: +t0 }); if (!R.grid[key()]) at.setup = R.setups.find((s) => R.grid[R.teams[at.team] + "|" + s.id]).id;
let was = innerWidth < 820; addEventListener("resize", () => { if (innerWidth < 820 !== was) { was = !was; ride(); } });
await ride(asked); rows[at.case].scrollIntoView({ block: "nearest" }); if (!asked) scrollTo(0, 0);
