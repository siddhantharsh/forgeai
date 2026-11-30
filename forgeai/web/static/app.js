/* ForgeAI web. All text from run files and models is inserted with textContent (reports arrive pre-rendered with raw HTML off). */
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
/* accounts: only active when the server has a Firebase config */
const FIREBASE = "https://www.gstatic.com/firebasejs/10.12.2";
let account = { on: false, user: null };
const accountReady = (async () => {
  try {
    const { config } = await (await fetch("/api/auth/config")).json();
    if (!config) return;
    const [{ initializeApp }, fb] = await Promise.all([import(`${FIREBASE}/firebase-app.js`), import(`${FIREBASE}/firebase-auth.js`)]);
    // email and password only: no popup/redirect machinery, so no third-party frames or scripts are ever loaded
    const auth = fb.initializeAuth(initializeApp(config), { persistence: [fb.indexedDBLocalPersistence, fb.browserLocalPersistence] });
    account = { on: true, user: null, auth, fb };
    await new Promise(done => fb.onAuthStateChanged(auth, u => { account.user = u; paintAccount(); done(); }));
  } catch (e) { console.warn("accounts unavailable:", e.message); }
})();
function paintAccount() {
  const link = document.querySelector('.nav nav a[href="/account"]');
  if (link) link.textContent = account.user ? account.user.email.split("@")[0] : "Sign in";
}
/* a random id kept in this browser: on a public copy it keeps one visitor's builds apart from another's */
const visitor = (() => {
  try {
    let v = localStorage.getItem("forge-visitor");
    if (!v) { v = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, "0")).join(""); localStorage.setItem("forge-visitor", v); }
    return v;
  } catch (e) { return ""; }
})();
const api = async (url, opts = {}) => {
  await accountReady;
  const token = account.user ? { Authorization: `Bearer ${await account.user.getIdToken()}` } : {};
  const r = await fetch(url, { ...opts, headers: { "X-Forge": "1", "X-Visitor": visitor, ...token, ...(opts.headers || {}) } });
  if (!r.ok) { let d = r.statusText; try { d = (await r.json()).detail || d; } catch (e) {} throw new Error(d); }
  return r.json();
};
/* the zip is fetched with the sign-in token, so a plain link would not do */
function downloadButton(name, note) {
  const b = el("button", "primary", "Download agent (.zip)"); b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await accountReady;
      const headers = { "X-Visitor": visitor };
      if (account.user) headers.Authorization = `Bearer ${await account.user.getIdToken()}`;
      const r = await fetch(`/api/runs/${encodeURIComponent(name)}/download`, { headers });
      if (!r.ok) throw new Error(r.status === 404 ? "this build is no longer on the server (or is not yours)" : r.statusText);
      const a = el("a"); a.href = URL.createObjectURL(await r.blob()); a.download = `forgeai-agent-${name.replace(/[^A-Za-z0-9_-]+/g, "-")}.zip`;
      document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    } catch (e) { b.after(el("span", "msgline", "  " + e.message)); }
    b.disabled = false;
  };
  return b;
}
const frac = s => { const m = /(\d+)\s*\/\s*(\d+)/.exec(s || ""); return m ? [Number(m[1]), Number(m[2])] : null; };

$("#theme")?.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("forge-theme", next); } catch (e) {}
});

/* ---------------------------------------------------------------- model picker (chat and build) */
const SLOT = "forge-model";
const saved = () => { try { return JSON.parse(sessionStorage.getItem(SLOT)) || {}; } catch (e) { return {}; } };

async function modelPanel(host) {
  const status = await api("/api/status");
  const choice = { provider: "default", model: "", grader: "", key: "", base_url: "", ...saved() };
  const field = (label, input) => { const l = el("label", "field"); l.append(el("span", "", label), input); return l; };
  const provider = el("select"), key = el("input"), base = el("input"), load = el("button", "", "Load models"),
        model = el("input"), grader = el("input"), list = el("datalist"), note = el("p", "msgline");
  list.id = "model-list"; load.type = "button";
  key.type = "password"; key.autocomplete = "off"; base.type = "text"; base.placeholder = "https://host/v1";
  for (const i of [model, grader]) { i.type = "text"; i.setAttribute("list", list.id); i.autocomplete = "off"; }
  model.placeholder = "load models, then choose"; grader.placeholder = "a different model is better";
  if (status.default_allowed) provider.append(new Option("This machine's default", "default"));
  else if (!choice.provider || choice.provider === "default") choice.provider = "groq";
  provider.append(...status.providers.map(p => new Option(p.label, p.id)));
  const keyField = field("Your API key", key), baseField = field("Base URL", base), modelField = field("Agent model", model),
        graderField = field("Grading model", grader), hint = el("p", "dim");
  const keep = () => { Object.assign(choice, { provider: provider.value, key: key.value, base_url: base.value, model: model.value, grader: grader.value });
    try { sessionStorage.setItem(SLOT, JSON.stringify(choice)); } catch (e) {} };
  const redraw = () => {
    const p = status.providers.find(x => x.id === provider.value), custom = provider.value;
    const picking = custom !== "default";
    keyField.hidden = !picking || custom === "local"; baseField.hidden = custom !== "custom";
    load.hidden = modelField.hidden = graderField.hidden = !picking;
    key.placeholder = p?.saved ? "using your saved key" : p?.has_key ? "using the key in .env on this machine" : "paste your key";
    hint.textContent = !picking ? `Uses forgeai/models.yaml. Local model server: ${status.local ? "running" : "not running"}.`
      : custom === "local" ? `Local model server: ${status.local ? "running" : "not running (see Install)"}.`
      : "A typed key stays in this browser tab and the app's memory. It is never written to disk.";
  };
  const fill = async () => {
    note.textContent = "loading models...";
    try {
      const { models } = await api("/api/models", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider: provider.value, key: key.value, base_url: base.value }) });
      list.replaceChildren(...models.map(m => new Option(m)));
      const prefer = (...wants) => wants.map(w => models.find(m => m.includes(w))).find(Boolean);
      if (!models.includes(model.value)) model.value = prefer("qwen", "llama", "gpt-oss-20b", "gemma") || models[0] || "";
      // Cerebras allows very few requests a minute on its gpt-oss model, so grading there would stall a build
      if (!models.includes(grader.value)) grader.value = provider.value === "cerebras" ? model.value
        : prefer("gpt-oss-120b", "gemma", "llama") || models.find(m => m !== model.value) || model.value;
      note.textContent = `${models.length} models available`; keep();
    } catch (e) { note.textContent = e.message; }
  };
  provider.value = choice.provider; key.value = choice.key; base.value = choice.base_url; model.value = choice.model; grader.value = choice.grader;
  provider.onchange = () => { model.value = grader.value = key.value = ""; list.replaceChildren(); note.textContent = ""; keep(); redraw();
    if (status.providers.find(x => x.id === provider.value)?.has_key || provider.value === "local") fill(); };
  load.onclick = fill;
  if (status.accounts && !account.user) { const a = el("a", "", "Sign in"); a.href = "/account"; note.append(a, el("span", "", " to chat and build.")); }
  for (const i of [key, base, model, grader]) i.oninput = keep;
  host.replaceChildren(field("Provider", provider), baseField, keyField, load, modelField, graderField, list, note, hint);
  redraw();
  if (status.public) {
    host.append(el("p", "dim", "Online demo: no model runs on this server. Use your own API key; a free key is enough to chat."));
    const profile = document.querySelector('#buildform select[name="profile"]');
    if (profile) { profile.value = "light"; [...profile.options].forEach(o => { o.disabled = o.value !== "light"; }); }
    if (choice.key) fill();
  }
}
const modelChoice = () => { const c = saved(); return c.provider && c.provider !== "default" ? c : null; };

/* ---------------------------------------------------------------- landing: ASCII hero */
function hero() {
  const cv = $("#ascii"); if (!cv) return;
  const ctx = cv.getContext("2d");
  const FONT = { F: ["11111","10000","10000","11110","10000","10000","10000"], O: ["01110","10001","10001","10001","10001","10001","01110"],
    R: ["11110","10001","10001","11110","10100","10010","10001"], G: ["01111","10000","10000","10111","10001","10001","01111"],
    E: ["11111","10000","10000","11110","10000","10000","11111"], A: ["01110","10001","10001","11111","10001","10001","10001"],
    I: ["11111","00100","00100","00100","00100","00100","11111"] };
  const WORD = "FORGEAI", still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let W, H, CW, CH, cols, rows, sparks = [];
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  function size() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    W = cv.clientWidth; H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    CW = 11; CH = 17; cols = Math.ceil(W / CW); rows = Math.ceil(H / CH);
    sparks = Array.from({ length: Math.round(cols * 0.5) }, () => spark(true));
  }
  function spark(anywhere) {
    const edge = Math.random() < 0.72, side = Math.random() < 0.5;
    const x = edge ? (side ? Math.random() * 0.18 : 1 - Math.random() * 0.18) * W : Math.random() * W;
    return { x, y: anywhere ? Math.random() * H : H + Math.random() * 60, v: 6 + Math.random() * 20,
             ch: "+×^'`*:;="[Math.floor(Math.random() * 9)], tone: Math.floor(Math.random() * 3), swap: Math.random() * 3 };
  }
  const noise = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
  let last = 0;
  function draw(ms) {
    const t = ms / 1000, dt = Math.min(0.05, t - last); last = t;
    const bands = ["--eggshell", "--tea", "--muted", "--tropical", "--slate"].map(css);
    const light = document.documentElement.dataset.theme === "light";
    if (light) { bands[0] = "#2c2f3a"; bands[1] = "#3f5f58"; bands[2] = "#2f7d78"; bands[3] = "#4d9591"; }
    ctx.clearRect(0, 0, W, H);
    ctx.textBaseline = "top";
    ctx.font = `13px "JetBrains Mono", "JetBrainsMono Nerd Font", monospace`;
    // side and floor field: block shades that drift slowly
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const fx = c / cols, fy = r / rows;
      const density = Math.max(0, Math.abs(fx - 0.5) * 2 - 0.62) * 1.5 + Math.max(0, fy - 0.8) * 1.6;
      if (density <= 0) continue;
      const n = noise(c, r + Math.floor(t * 0.8 + noise(c, 0) * 7));
      if (n < density * 0.42) { ctx.globalAlpha = 0.28; ctx.fillStyle = bands[2 + (c % 3)]; ctx.fillText("░▒"[n < density * 0.1 ? 1 : 0], c * CW, r * CH); }
    }
    // embers rising
    for (const s of sparks) {
      if (!still) { s.y -= s.v * dt; s.swap -= dt; }
      if (s.swap < 0) { s.ch = "+×^'`*:;="[Math.floor(Math.random() * 9)]; s.swap = 0.6 + Math.random() * 2; }
      if (s.y < -20) Object.assign(s, spark(false));
      ctx.globalAlpha = 0.45 * Math.min(1, s.y / (H * 0.5) + 0.2); ctx.fillStyle = bands[s.tone + 1]; ctx.fillText(s.ch, s.x, s.y);
    }
    // wordmark, drawn in character cells inside the reserved slot
    const slot = $(".hero .slot"), box = slot.getBoundingClientRect(), top = box.top - cv.getBoundingClientRect().top;
    const units = WORD.length * 6 - 1;
    const px = Math.floor(Math.min((W * 0.86) / units, box.height / 7));
    const x0 = (W - units * px) / 2, y0 = top + (box.height - 7 * px) / 2;
    const sweep = still ? -99 : (t * 14) % (units + 40) - 12;
    const sub = 2, cw = px / sub;
    ctx.font = `700 ${Math.ceil(cw * 1.55)}px "JetBrains Mono", "JetBrainsMono Nerd Font", monospace`;
    [...WORD].forEach((letter, li) => FONT[letter].forEach((bits, row) => [...bits].forEach((bit, col) => {
      if (bit !== "1") return;
      const gx = li * 6 + col, x = x0 + gx * px, y = y0 + row * px;
      const tone = bands[Math.min(4, Math.floor(row * 5 / 7))];
      const d = Math.abs(gx + row * 0.6 - sweep);
      for (let i = 0; i < sub; i++) for (let j = 0; j < sub; j++) {
        const hot = d < 2.2;
        const ch = hot ? "#%&$@"[Math.floor(noise(gx * 7 + i + Math.floor(t * 9), row * 5 + j) * 5)] : (row < 5 ? "█" : "▓");
        ctx.globalAlpha = 1; ctx.fillStyle = hot ? bands[0] : tone;
        // sweeping symbols are drawn smaller and clipped to their cell so they never pile onto each other
        ctx.font = `700 ${Math.ceil(cw * (hot ? 1.05 : 1.55))}px "JetBrains Mono", "JetBrainsMono Nerd Font", monospace`;
        if (hot) ctx.fillText(ch, x + i * cw + cw * 0.18, y + j * cw, cw * 0.72);
        else ctx.fillText(ch, x + i * cw, y + j * cw);
      }
    })));
    ctx.globalAlpha = 1;
    if (!still) requestAnimationFrame(draw);
  }
  addEventListener("resize", () => { size(); if (still) draw(0); });
  new MutationObserver(() => still && draw(0)).observe(document.documentElement, { attributes: true });
  size(); (document.fonts?.ready || Promise.resolve()).then(() => requestAnimationFrame(draw));
}

async function landing() {
  const strip = $("#strip"); if (!strip) return;
  const v = $("#demo");
  if (v) fetch("/media/demo.mp4", { method: "HEAD" }).then(r => {
    if (!r.ok) return;
    const video = el("video"); video.src = "/media/demo.mp4"; video.controls = true; video.preload = "metadata";
    video.onloadedmetadata = () => v.replaceChildren(video);
  }).catch(() => {});
  try {
    for (const r of (await api("/api/runs")).filter(r => !r.name.includes("~") && !r.name.startsWith("web-"))) {
      const s = el("a", "card"); s.href = `/results#${r.name}`; s.style.textDecoration = "none";
      s.append(el("span", "n", r.label), el("h2", "", (frac(r.sealed) || ["-", "-"]).join(" / ")), el("p", "", `sealed test score. ${r.title}`));
      strip.append(s);
    }
  } catch (e) { strip.append(el("p", "", e.message)); }
}

/* ---------------------------------------------------------------- results */
const STATS = [["Sealed-split score (headline, never optimised on)", "sealed test score"], ["Dev-split score (optimised on)", "dev test score"],
  ["Saboteur kill rate (before → after eval self-repair)", "saboteur kill rate"], ["Ghost Documents: removed value not recited from memory", "removed value not repeated"],
  ["Leak Trap follow rate (swap in index)", "followed a swapped fact"], ["Mirror pairs consistent (threshold logic, checked by code)", "threshold pairs consistent"]];
const toneOf = s => /accept|certif|support|valid|provisional/i.test(s) && !/not|reject|un/i.test(s) ? "good" : /reject|refut|fail|invalid/i.test(s) ? "bad" : "warn";

async function results() {
  const picker = $("#runpick"); if (!picker) return;
  const runs = await api("/api/runs");
  if (!runs.length) { $("#result").append(el("p", "", "No runs yet. Build one on the Build page.")); return; }
  const show = async name => {
    [...picker.children].forEach(b => b.classList.toggle("on", b.dataset.name === name));
    history.replaceState(null, "", `#${name}`);
    const d = await api(`/api/runs/${encodeURIComponent(name)}`), out = $("#result");
    out.replaceChildren();
    const head = el("div");
    head.append(el("span", "stamp", d.status || "?"), el("h2", "", d.title));
    head.lastChild.style.marginTop = "14px";
    head.append(downloadButton(name), el("p", "dim", "The agent file, its documents, the test record and how to run it." +
      (name.startsWith("web-") ? " Download it now: the online server deletes builds when it restarts." : "")));
    const stats = el("div", "stats");
    for (const [key, label] of STATS) {
      const val = d.headline[key]; if (!val) continue;
      const s = el("div", "stat"); let main = String(val).split(" (")[0];
      const rate = /^([\d.]+) → ([\d.]+)$/.exec(main);
      if (rate) main = `${Math.round(100 * Number(rate[2]))}%`;
      s.append(el("b", "", main), el("span", "", label + (String(val).includes("(") ? " · " + String(val).split(" (")[1].replace(/\)$/, "") : "")));
      stats.append(s);
    }
    out.append(head, stats);
    if (d.sister) {
      const box = el("div", "compare"); box.append(el("h3", "", "ForgeAI agent next to a plain build of the same documents"));
      const sealed = frac(d.headline["Sealed-split score (headline, never optimised on)"]);
      const rows = [["tests passed", d.sister.controlled_all, d.scorecard.length ? null : sealed], ["refusal cases handled", d.sister.controlled_refusals, null]];
      const ours = /Score under[^\n]*/;
      const rep = d.reports.find(r => r.title === "Sister Ship");
      const table = rep ? new DOMParser().parseFromString(rep.html, "text/html") : null;
      const cell = label => { const tr = table && [...table.querySelectorAll("tr")].find(t => t.cells[0]?.textContent.startsWith(label)); return tr ? frac(tr.cells[2].textContent) : null; };
      rows[0][2] = cell("Score under"); rows[1][2] = cell("Refusal cases");
      for (const [label, plain, forge] of rows) {
        const row = el("div", "row"), bars = el("div", "bars");
        for (const [who, v, cls] of [["plain build", plain, ""], ["ForgeAI", forge, "us"]]) {
          if (!v) continue;
          const line = el("div", "bar-line"), track = el("div", "track"), fill = el("div", `fill ${cls}`);
          fill.style.width = `${v[1] ? 100 * v[0] / v[1] : 0}%`; track.append(fill);
          line.append(el("span", "", who), track, el("span", "", `${v[0]}/${v[1]}`)); bars.append(line);
        }
        row.append(el("span", "", label), bars); box.append(row);
      }
      if (d.sister.unsupported_claims !== undefined) box.append(el("p", "dim", `The plain build cited passages it never retrieved ${d.sister.unsupported_claims} times. ForgeAI blocks that while answering.`));
      out.append(box);
    }
    const section = (title, items, render) => { if (!items?.length) return; out.append(el("h3", "", title)); const l = el("div", "list"); items.forEach(i => l.append(render(i))); out.append(l); };
    section("Fix attempts, each tried against a placebo", d.patches.filter(p => p.category !== "-"), p => {
      const it = el("div", "item"), label = p.label || p.decision;
      it.append(el("span", `tag ${toneOf(label)}`, label), el("span", "", `  round ${p.iteration} · ${p.category}`),
        el("small", "", p.rationale || ""), el("small", "", p.reason || "")); return it; });
    section("Claims about this agent", d.claims, c => {
      const it = el("div", "item"); it.append(el("span", `tag ${toneOf(c.verdict)}`, c.verdict), el("span", "", `  ${c.text}`),
        el("small", "", (c.evidence || []).map(e => `${e.name}: ${e.value}`).join(" · "))); return it; });
    section("What still fails", d.failures, f => { const it = el("div", "item"); it.append(el("span", "", f.question || f.case), el("small", "", `${f.category || ""} · ${f.fix || f.why || ""}`)); return it; });
    section("Tools", d.tools, t => { const it = el("div", "item"); it.append(el("span", "", `${t.name}: ${t.decision}`), el("small", "", t.evidence || "")); return it; });
    out.append(el("h3", "", "Full reports"));
    const tabs = el("div", "tabs"), body = el("div", "report");
    d.reports.forEach((r, i) => { const b = el("button", i ? "" : "on", r.title); b.type = "button";
      b.onclick = () => { [...tabs.children].forEach(x => x.classList.toggle("on", x === b)); body.innerHTML = r.html; }; tabs.append(b); });
    if (d.reports[0]) body.innerHTML = d.reports[0].html;
    out.append(tabs, body);
  };
  for (const r of runs) { const b = el("button", "", r.label); b.type = "button"; b.dataset.name = r.name; b.onclick = () => show(r.name); picker.append(b); }
  const want = decodeURIComponent(location.hash.slice(1));
  show(runs.some(r => r.name === want) ? want : runs[0].name);
  addEventListener("hashchange", () => { const next = decodeURIComponent(location.hash.slice(1)); if (runs.some(r => r.name === next)) show(next); });
}

/* ---------------------------------------------------------------- chat */
async function chat() {
  const log = $("#log"); if (!log) return;
  const agents = $("#agents"), samples = $("#samples"), evidence = $("#evidence"), form = $("#ask"), input = $("#question");
  let run = null, history_ = [];
  const say = (who, text, extra) => {
    const m = el("div", `msg ${who === "you" ? "you" : "bot"}`);
    m.append(el("span", "who", who), el("span", "", text));
    if (extra) m.append(el("div", "hand", extra));
    log.append(m); log.scrollTop = log.scrollHeight; return m;
  };
  const explain = a => {
    evidence.replaceChildren();
    const block = (title, items, f) => { evidence.append(el("h3", "", title)); const l = el("div", "list"); (items.length ? items.map(f) : [el("div", "item dim", "none")]).forEach(x => l.append(x)); evidence.append(l); };
    block("Claims and sources", a.claims, c => { const i = el("div", "item"); i.append(el("span", "", c.text), el("small", "", `[${c.chunk_id}]`)); return i; });
    if (a.tools.length) block("Tool calls", a.tools, t => { const i = el("div", "item"); i.append(el("span", "", `${t.name} ${JSON.stringify(t.args)}`), el("small", "", t.output)); return i; });
    block("Runtime guard", a.guard, g => { const i = el("div", "item"); i.append(el("span", "tag warn", g.kind.replace(/_/g, " ")), el("small", "", g.detail)); return i; });
    if (a.dropped.length) block("Dropped, unsupported", a.dropped, c => el("div", "item dim", c.text));
    evidence.append(el("p", "dim", `retrieved: ${a.retrieved.join(", ") || "nothing"}`), el("p", "dim", `answered by ${a.model} in ${a.seconds}s`));
  };
  const open = async name => {
    run = name; history_ = [];
    [...agents.children].forEach(b => b.classList.toggle("on", b.dataset.name === name));
    log.replaceChildren(); evidence.replaceChildren(el("p", "dim", "Sources, tool calls and guard decisions for each answer appear here."));
    const d = await api(`/api/runs/${encodeURIComponent(name)}`);
    say("agent", `I am the agent built for: ${d.title}. I answer only from the documents it was built on.`);
    samples.replaceChildren(...d.samples.map(s => { const b = el("button", "pick"); b.type = "button"; b.append(el("small", "", s.label), el("span", "", s.question));
      b.onclick = () => { input.value = s.question; form.requestSubmit(); }; return b; }));
  };
  form.addEventListener("submit", async ev => {
    ev.preventDefault();
    const q = input.value.trim(); if (!q || !run || form.dataset.busy) return;
    form.dataset.busy = "1"; input.value = ""; say("you", q);
    const wait = say("agent", "working...");
    try {
      const a = await api("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ run, message: q, history: history_, model: modelChoice() }) });
      wait.remove();
      const tag = a.status === "answer" ? "" : `[${a.status}${a.refusal_type ? " · " + a.refusal_type.replace(/_/g, " ") : ""}] `;
      say("agent", tag + a.answer, a.handoff);
      history_.push({ role: "user", content: q }, { role: "assistant", content: a.answer }); explain(a);
    } catch (e) { wait.remove(); say("agent", e.message); }
    delete form.dataset.busy; input.focus();
  });
  modelPanel($("#modelpanel"));
  const runs = await api("/api/runs");
  for (const r of runs) { const b = el("button", "pick", r.label); b.type = "button"; b.dataset.name = r.name; b.title = r.title; b.onclick = () => open(r.name); agents.append(b); }
  if (runs[0]) open(runs[0].name);
}

/* ---------------------------------------------------------------- build */
async function build() {
  const form = $("#buildform"); if (!form) return;
  const note = $("#buildnote"), log = $("#buildlog"), go = $("#go");
  modelPanel($("#modelpanel"));
  form.addEventListener("submit", async ev => {
    ev.preventDefault(); note.textContent = ""; go.disabled = true;
    try {
      const data = new FormData();
      data.append("brief", form.brief.value); data.append("profile", form.profile.value);
      data.append("choice", JSON.stringify(modelChoice() || {}));
      for (const f of form.files.files) data.append("files", f);
      const { id } = await api("/api/build", { method: "POST", body: data });
      log.textContent = `build ${id} started\n`;
      const poll = async () => {
        const s = await api(`/api/build/${id}`);
        log.textContent = s.log; log.scrollTop = log.scrollHeight;
        if (!s.done) return setTimeout(poll, 3000);
        go.disabled = false;
        if (s.error) note.textContent = s.error;
        else { note.textContent = "Done. "; const a = el("a", "", "Open the results"); a.href = `/results#${id}`;
          note.append(a, el("span", "", "  Take it with you before the server restarts:  "), downloadButton(id)); }
      };
      poll();
    } catch (e) { note.textContent = e.message; go.disabled = false; }
  });
}

/* ---------------------------------------------------------------- account page */
async function accountPage() {
  const root = $("#account"); if (!root) return;
  await accountReady;
  const note = $("#accountnote"), signed = $("#signedin"), signedOut = $("#signedout");
  if (!account.on) { $("#accountsoff").hidden = false; return; }
  const { auth, fb } = account;
  const explain = e => ({ "auth/invalid-credential": "wrong email or password", "auth/email-already-in-use": "that email already has an account",
    "auth/weak-password": "use at least 6 characters", "auth/invalid-email": "that is not an email address",
    "auth/operation-not-allowed": "email sign-in is not enabled in the Firebase console" })[e.code] || e.message;
  const paintKeys = async () => {
    const [{ providers }, { saved }] = [await api("/api/status"), await api("/api/keys")];
    $("#savedkeys").replaceChildren(...(saved.length ? saved : ["none yet"]).map(id => {
      const row = el("div", "item"); row.append(el("span", "", providers.find(p => p.id === id)?.label || id));
      if (saved.length) { const b = el("button", "ghost", "forget"); b.type = "button"; b.style.marginLeft = "12px";
        b.onclick = async () => { await api("/api/keys", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ provider: id, key: "" }) }); paintKeys(); };
        row.append(b); }
      return row; }));
    const pick = $("#keyprovider");
    if (!pick.options.length) pick.append(...providers.filter(p => p.id !== "local").map(p => new Option(p.label, p.id)));
  };
  const paint = () => { signed.hidden = !account.user; signedOut.hidden = !!account.user; paintAccount();
    if (account.user) { $("#who").textContent = account.user.email; paintKeys().catch(e => note.textContent = e.message); } };
  fb.onAuthStateChanged(auth, u => { account.user = u; paint(); });
  const form = $("#signform");
  const go = async make => {
    note.textContent = "";
    try { await make(auth, form.email.value.trim(), form.password.value); form.password.value = ""; }
    catch (e) { note.textContent = explain(e); }
  };
  form.addEventListener("submit", e => { e.preventDefault(); go(fb.signInWithEmailAndPassword); });
  $("#create").onclick = () => go(fb.createUserWithEmailAndPassword);
  $("#signout").onclick = () => fb.signOut(auth);
  $("#keyform").addEventListener("submit", async e => {
    e.preventDefault();
    const f = e.target;
    try { await api("/api/keys", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ provider: f.provider.value, key: f.key.value }) });
      f.key.value = ""; note.textContent = "key saved to your account, encrypted"; paintKeys(); }
    catch (err) { note.textContent = err.message; }
  });
}

hero(); landing(); results(); chat(); build(); accountPage();
