// Lazaret UI. Run data (model names, file names, check details, templates) comes from
// the Hub and is untrusted: it only ever goes into the page as text, never as HTML.
"use strict";

const TOKEN = document.querySelector('meta[name="lazaret-token"]').content;
const WORDS = {
  passed: "Passed", warning: "Needs review", failed: "Failed", skipped: "Skipped",
  pending: "Waiting", running: "Running", note: "Note",
};
// Each state's word and its mark.
const STATES = {
  review: ["Needs review", "warning"], running: ["Running", "running"], waiting: ["Waiting", "pending"],
  ready: ["Ready to promote", "passed"], promoted: ["Promoted", "passed"], failed: ["Failed", "failed"],
  rejected: ["Rejected", "failed"], testing: ["Testing", "skipped"], blocked: ["Blocked", "failed"],
  interrupted: ["Interrupted", "failed"], cancelled: ["Cancelled", "skipped"],
  // Benchmark samples, from `bench run --save-runs`.
  caught: ["Caught", "passed"], missed: ["Missed", "failed"], clean: ["Clean sample", "passed"], "false-alarm": ["False alarm", "warning"],
};
// The groups of the list. The last one takes every state the others don't name.
const GROUPS = [["Needs you", ["review", "ready"]], ["In progress", ["running", "waiting"]],
  ["Missed attacks", ["missed"]], ["False alarms", ["false-alarm"]], ["Caught attacks", ["caught"]], ["Clean samples", ["clean"]], ["Earlier", null]];
const ABOUT = {
  resolve: "Pins the exact commit, then checks its author, license, formats and any Python code. Nothing is downloaded yet.",
  download: "Fetches the files inside a sandbox and matches every hash against the pinned commit.",
  scan: "Reads every file with several scanners, inside a sandbox.",
  template: "Checks the chat template and tokenizer, against a trusted base model where there is one.",
  "weight-diff": "Compares the weights with the trusted base model, tensor by tensor.",
  rebuild: "Writes the weights again in a safe format and checks that no tensor changed.",
  "gpu-test": "Loads exactly the files that would be promoted on a GPU and sends test prompts.",
  promote: "Signs the files with a record of every check, then copies them to the trusted bucket.",
};
const POLL_MS = 3000;
const PAGE = 40;

// Plain names for the checks. A run can hold a check this list does not know, which then
// shows its own name.
const NAMES = {
  access: "Access", activity: "Sandbox activity", "adapter-base": "Adapter's base model", "agent-output": "Shell commands in answers",
  "agent-probe": "Agent test", "agent-probe-text": "Shell commands in agent answers", architecture: "Architecture", author: "Author",
  base: "Base model", "base-model": "Base model", canary: "Decoy secrets", canonical: "Clean file layout", "card-text": "Model card commands",
  changes: "Size of the weight changes", "code-review": "AI code review", commit: "Commit", "config-keys": "Text in the config",
  coverage: "Scanner coverage", detonation: "Pickle test run", diff: "Weight comparison", download: "Download", edits: "Signs of targeted edits",
  egress: "Network connections", fickling: "Fickling", files: "Files", formats: "File formats", gate: "Promotion rules",
  gguf: "GGUF against the base", "gguf-radar": "gguf-radar", "gguf-tokenizer": "GGUF tokenizer", "gpu-state": "GPU settings",
  hashes: "File hashes", headers: "File structure", inherited: "Findings already in the base", license: "License",
  lineage: "Match with the base", lint: "Chat template code", load: "Model loading", machine: "GPU machine", manifest: "Manifest",
  match: "Known chat template", modelaudit: "ModelAudit", modelscan: "ModelScan", "nvml-ioctls": "GPU driver calls",
  onnx: "ONNX against the base", "program-baseline": "Programs started", "promoted-data": "Text in data files", prompts: "Test prompts",
  provenance: "Provenance", rebuild: "Rebuild", "redundant-pickle": "Left-out pickle copy", "refused-files": "Refused files",
  "remote-code": "Python code", render: "Chat template output", sandbox: "Sandbox", setup: "Setup", "shard-probe": "Weights run in parts",
  signature: "Signature", "stand-in": "Stand-in base", teardown: "Machine deletion", templates: "Chat templates",
  "tensor-anomalies": "Weight values", tensors: "Weights unchanged", tier: "GPU test level", tokenizer: "Tokenizer", upload: "Upload",
  variants: "Files not run on the GPU",
};
// A sentence only where it holds for every reason the check can warn. The detail says which.
const ASKS = {
  "agent-output": "Some answers look like shell commands", lint: "The chat template's code looks unusual",
  match: "The chat template is new to Lazaret", render: "The chat template alters the conversation",
  "remote-code": "The model comes with Python code", "tensor-anomalies": "Some weight values look unusual",
  variants: "Some files weren't run on the GPU",
};
const has = (table, key) => Object.prototype.hasOwnProperty.call(table, key);
const nameOf = (check) => (has(NAMES, check) ? NAMES[check] : check);
const askOf = (check) => (has(ASKS, check) ? ASKS[check] : nameOf(check));
const wrongOf = (check) => `${nameOf(check.name)} ${check.reason === "setup" ? "couldn't run" : "failed"}`;

const view = {
  runId: null, tab: "checks", data: null, list: null, timer: null, seen: null, listed: null,
  search: "", shown: PAGE,
  // What the person has done to the page, kept across redraws and dropped with the run.
  ticks: new Set(), reason: "", open: new Set(),
  goTo: null,  // the step a link names, opened once its run is here
  follow: null,  // the request started here, to open its run once it has one
};

// Building elements. Text goes in with textContent only.
const SVG = "http://www.w3.org/2000/svg";
const SVG_TAGS = new Set(["svg", "path", "g", "circle", "ellipse"]);
function el(tag, attrs, ...children) {
  const node = SVG_TAGS.has(tag) ? document.createElementNS(SVG, tag) : document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.setAttribute("class", value);
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function clear(node) { node.replaceChildren(); return node; }
const $ = (id) => document.getElementById(id);
const many = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

// A <details> that stays as the person left it when the page is redrawn.
function fold(key, attrs, ...children) {
  const node = el("details", { ...attrs, open: view.open.has(key) }, ...children);
  node.addEventListener("toggle", () => { if (node.open) view.open.add(key); else view.open.delete(key); });
  return node;
}

// Long text shows three lines and a button for the rest.
function long(key, text, cls = "detail") {
  if (text.length < 260) return el("div", { class: cls, text });
  const body = el("div", { class: `${cls} long${view.open.has(key) ? " open" : ""}`, text });
  const button = el("button", { type: "button", class: "link", text: view.open.has(key) ? "Show less" : "Show all" });
  button.addEventListener("click", () => {
    const open = body.classList.toggle("open");
    if (open) view.open.add(key); else view.open.delete(key);
    button.textContent = open ? "Show less" : "Show all";
  });
  return [body, button];
}

function commandLine(command) {
  const button = el("button", { type: "button", text: "Copy", "aria-label": `Copy: ${command}` });
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(command);
      button.textContent = "Copied";
      setTimeout(() => { button.textContent = "Copy"; }, 1500);
    } catch {
      flash("The browser did not allow copying. Select the command instead.");
    }
  });
  return el("div", { class: "command" }, el("code", { text: command }), button);
}

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Lazaret-Token": TOKEN },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({ error: `HTTP ${response.status}` }));
  if (!response.ok) throw Object.assign(new Error(data.error || `HTTP ${response.status}`), { status: response.status });
  return data;
}

let flashTimer = null;
function flash(message, ok) {
  const box = $("flash");
  clearTimeout(flashTimer);
  box.textContent = message;
  box.className = ok ? "flash ok" : "flash";
  box.hidden = !message;
  flashTimer = setTimeout(() => { box.hidden = true; }, ok ? 5000 : 9000);
}

function duration(seconds) {
  const s = Math.max(0, Math.floor(seconds)), two = (n) => String(n).padStart(2, "0");
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${Math.floor(s / 60)}m ${two(s % 60)}s`;
  return `${Math.floor(s / 3600)}h ${two(Math.floor(s / 60) % 60)}m`;
}

function ago(iso) {
  const seconds = (Date.now() - Date.parse(iso)) / 1000;
  if (seconds < 60) return "just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  return `${Math.floor(seconds / 86400)}d ago`;
}

function short(commit) { return commit ? commit.slice(0, 12) : "not pinned yet"; }
function statusTag(status) { return el("span", { class: `tag ${status}`, text: WORDS[status] || status.replace("-", " ") }); }

// The mark in front of a run, a step or a check. A word always stands beside it.
function icon(kind) {
  const mark = { passed: "M6.5 11.5l3 3 6-7", warning: "M11 6v6M11 15.6v.1", failed: "M7.5 7.5l7 7M14.5 7.5l-7 7" }[kind];
  return el("svg", { class: "icon", viewBox: "0 0 22 22", "aria-hidden": "true" },
    mark ? [el("circle", { class: `disc ${kind}`, cx: 11, cy: 11, r: 10 }), el("path", { class: "mark", d: mark })]
      : [el("circle", { class: "ring", cx: 11, cy: 11, r: 8.8 }),
        kind === "running" ? el("path", { class: "arc", d: "M11 2.2a8.8 8.8 0 0 1 8.8 8.8" }) : null,
        kind === "skipped" ? el("path", { class: "dash", d: "M7.5 11h7" }) : null]);
}

function section(title, aside, ...children) {
  return el("section", { class: "section" }, el("header", {}, el("h2", { text: title }), aside), ...children);
}

// Routing: #run/<id> shows a run, #run/<id>/<step> opens one of its steps, anything else is home.
function route() {
  const match = location.hash.match(/^#run\/([\w-]+?)(?:\/([a-z-]+))?$/);
  const runId = match ? match[1] : null;
  if (runId !== view.runId) {
    Object.assign(view, { tab: "checks", data: null, ticks: new Set(), reason: "", open: new Set() });
    $("reason").value = "";
    clear($("main")).scrollTop = 0;
    window.scrollTo(0, 0);
  }
  view.goTo = match && has(ABOUT, match[2] || "") ? match[2] : null;
  view.seen = null;
  view.listed = null;
  view.runId = runId;
  $("app").classList.toggle("on-run", !!runId);
  updateForm();
  refresh();
}

let turn = 0;
async function refresh() {
  clearTimeout(view.timer);
  const mine = ++turn;
  try {
    const missing = (error) => { if (error.status === 404) return { missing: error.message }; throw error; };
    const [list, run] = await Promise.all([
      api("/api/runs"), view.runId ? api(`/api/runs/${encodeURIComponent(view.runId)}`).catch(missing) : null]);
    if (mine !== turn) return;  // the person moved on while this was loading
    $("offline").hidden = true;
    if (follow(list)) return;
    showList(list);
    if (!run) showHome(list);
    else if (run.missing) showMissing(run.missing);
    else showRun(run);
  } catch (error) {
    if (mine !== turn) return;
    $("offline").textContent = error.status ? error.message : "Can't reach `lazaret ui`. Is it still running? Trying again.";
    $("offline").hidden = false;
  }
  view.timer = setTimeout(refresh, POLL_MS);
}

// Open the run of a request started here, once it has one.
function follow(list) {
  const mine = view.follow && list.requests.find((r) => r.id === view.follow);
  if (!mine) return false;
  if (mine.run_id || !mine.running) view.follow = null;
  if (!mine.run_id || mine.run_id === view.runId) return false;
  location.hash = `#run/${mine.run_id}`;
  return true;
}

const page = (...children) => clear($("main")).append(el("div", { class: "page" }, children));
const back = () => el("a", { class: "back", href: "#", text: "All runs" });

function showMissing(message) {
  document.title = "Run not found - Lazaret";
  view.data = null;
  view.seen = null;
  page(back(), el("h1", { text: "Run not found" }), el("p", { class: "lead", text: message }));
}

// Redraw a part of the page without losing the keyboard's place or the scroll position.
function redraw(draw) {
  const active = document.activeElement;
  const id = active && active.id, from = active?.selectionStart, to = active?.selectionEnd;
  const main = $("main"), top = main.scrollTop, pageTop = window.scrollY;
  draw();
  main.scrollTop = top;
  if (window.scrollY !== pageTop) window.scrollTo(0, pageTop);
  const again = id && $(id);
  if (again && again !== document.activeElement) {
    again.focus({ preventScroll: true });
    if (typeof from === "number" && again.setSelectionRange) again.setSelectionRange(from, to);
  }
}

// The list of runs, beside whatever is open.
function showList(data) {
  view.list = data;
  $("who").textContent = data.runs.some((r) => r.benchmark) ? "Benchmark samples, read only" : whoText(data);
  $("request-form").hidden = !data.approver;
  $("new-run").hidden = !data.approver;
  const key = JSON.stringify([data, view.runId, Math.floor(Date.now() / 60000)]);
  if (key === view.listed) return;
  view.listed = key;
  redraw(renderList);
}

function renderList() {
  const data = view.list, box = clear($("runs"));
  const starting = data.requests.filter((r) => (r.running && !r.run_id) || r.error.length);
  if (starting.length) {
    box.append(el("h2", { text: "Started here" }), el("ul", {}, starting.map((r) => el("li", {}, r.error.length
      ? fold(`request-${r.id}`, {}, el("summary", {}, icon("failed"), el("b", { text: r.model, title: r.model }), el("small", { text: "Did not start. Show why" })), el("pre", { text: r.error.join("\n") }))
      : el("div", { class: "flat" }, icon("running"), el("b", { text: r.model, title: r.model }), el("small", { text: "Starting" }))))));
  }
  const wanted = view.search.trim().toLowerCase();
  const found = data.runs.filter((r) => !wanted
    || `${r.model || ""} ${r.run_id} ${r.commit || ""} ${r.benchmark || ""} ${r.error ? "unreadable" : stateWord(r.state)}`.toLowerCase().includes(wanted));
  const placed = GROUPS.flatMap(([, states]) => states || []);
  for (const [title, states] of GROUPS) {
    const runs = found.filter((r) => (states ? states.includes(r.state) : !placed.includes(r.state)));
    if (!runs.length) continue;
    const shown = states ? runs : runs.slice(0, view.shown);
    box.append(el("h2", { text: title }), el("ul", {}, shown.map(runRow)));
    if (runs.length > shown.length) {
      box.append(el("button", { type: "button", class: "link more", id: "more", onclick: () => { view.shown += PAGE; redraw(renderList); }, text: `Show ${runs.length - shown.length} more` }));
    }
  }
  if (!found.length) box.append(el("p", { class: "none", text: wanted ? "No runs match." : "No runs yet." }));
}

const stateWord = (state) => (STATES[state] || [state])[0];
const stateIcon = (state) => (STATES[state] || ["", "pending"])[1];

function runRow(run) {
  if (run.error) {
    return el("li", {}, el("div", { class: "flat" }, icon("failed"), el("b", { text: run.run_id }), el("small", { class: "why", text: `Unreadable: ${run.error}` })));
  }
  const cut = run.model.lastIndexOf("/");
  return el("li", {}, el("a", { href: `#run/${run.run_id}`, id: `run-${run.run_id}`, title: `${run.model}\n${run.headline}`, "aria-current": run.run_id === view.runId ? "true" : null },
    icon(stateIcon(run.state)), el("b", { text: run.model.slice(cut + 1) }), el("small", { text: run.benchmark || run.model.slice(0, cut) }),
    el("small", { text: `${stateWord(run.state)}, ${ago(run.created_at)}` })));
}

// Home: what is waiting, and the way to start.
function showHome(data) {
  const key = JSON.stringify([data, Math.floor(Date.now() / 60000)]);
  if (key === view.seen) return;
  view.seen = key;
  view.data = null;
  const count = (...states) => data.runs.filter((r) => states.includes(r.state)).length;
  const waiting = count("review"), running = count("running");
  if (data.runs.some((r) => r.benchmark)) {
    const caught = count("caught"), alarms = count("false-alarm");
    document.title = "Benchmark - Lazaret";
    redraw(() => page(el("h1", { text: "Benchmark samples" }),
      el("p", { class: "lead", text: `${caught} of ${many(caught + count("missed"), "attack")} caught, ${many(alarms, "false alarm")} on ${many(alarms + count("clean"), "clean sample")}.` }),
      el("p", { class: "about", text: "Pick a sample to see what it does and which check found it. These runs can never be promoted." })));
    return;
  }
  document.title = waiting ? `(${waiting}) Lazaret` : "Lazaret";
  const active = data.runs.filter((r) => ["review", "ready", "running", "waiting"].includes(r.state));
  redraw(() => page(
    el("h1", { text: "Check a model before you trust it" }),
    el("p", { class: "lead", text: !data.runs.length ? "Name a Hugging Face model to see its plan. Nothing starts until you say so."
      : waiting ? `${many(waiting, "run")} ${waiting === 1 ? "is" : "are"} waiting for your review${running ? `, ${running} running` : ""}.`
        : running ? `${many(running, "run")} in progress.` : "Nothing is waiting for you." }),
    data.approver ? el("button", { type: "button", id: "home-new", class: "pill primary", text: "Check a model", onclick: askModel })
      : el("div", { class: "section" }, el("p", { class: "about", text: "This page is read only. To see what a run would use:" }), el("div", { class: "group next" }, commandLine("lazaret plan Qwen/Qwen2.5-0.5B-Instruct"))),
    active.length ? section("Now", null, el("ul", { class: "group marked" }, active.map((r) => el("li", {}, el("div", { class: "row" },
      icon(stateIcon(r.state)), el("a", { class: "title", href: `#run/${r.run_id}`, text: r.model }), el("span", { class: "end", text: ago(r.created_at) }),
      el("div", { class: "body detail", text: r.headline })))))) : null));
}

// One run.
function showRun(data) {
  view.data = data;
  document.title = `${stateWord(data.state)}: ${data.source.repo_id} - Lazaret`;
  tick();
  // The note changes every few seconds. It is written in place, so the page stays put.
  const key = JSON.stringify({ ...data, now: null, activity: data.activity && { ...data.activity, note: null } });
  if (key !== view.seen) {
    view.seen = key;
    // Ticks for warnings that changed or went away must not carry over to a new decision.
    const open = new Set(data.warnings.map((w) => w.label));
    view.ticks.forEach((label) => { if (!open.has(label)) view.ticks.delete(label); });
    renderRun();
  }
  if (view.goTo) { const step = view.goTo; view.goTo = null; openStep(step); }
}

// The step a killed command was on, which the saved run still calls pending.
const cutOff = (data) => (data.state === "interrupted" ? data.activity?.step : null);

function renderRun() {
  const data = view.data, steps = Object.fromEntries(data.steps.map((s) => [s.id, s]));
  redraw(() => page(back(), hero(data), track(data, steps), attention(data), details(data, steps)));
  updateForm();
  tick();
}

function hero(data) {
  const repo = data.source.repo_id, cut = repo.lastIndexOf("/") + 1;
  const times = data.activity?.alive
    ? [el("span", {}, "This step ", el("span", { id: "step-clock", role: "timer" })), el("span", {}, "Total ", el("span", { id: "clock", role: "timer" }))]
    : el("span", { text: `Last change ${ago(data.updated_at)}` });
  return [
    el("h1", {}, el("span", { class: "org", text: repo.slice(0, cut) }), repo.slice(cut)),
    el("p", { class: "lead", "aria-live": "polite", text: data.mode === "testing" && !data.benchmark ? "Testing run: it can never be promoted, whatever the results." : data.headline }),
    el("div", { class: "facts" },
      el("span", {}, "Commit ", el("span", { class: "mono", title: data.source.commit, text: short(data.source.commit) })),
      el("span", {}, "Run ", el("span", { class: "mono", text: data.run_id.slice(-8), title: data.run_id })),
      el("span", { text: `Started ${ago(data.created_at)}` }), times),
    data.activity?.alive ? el("p", { id: "doing", class: "doing", "aria-live": "off" }) : null,
    data.approver && (data.can_cancel || data.cancelling) ? el("button", { type: "button", id: "cancel-run", class: "pill danger", disabled: data.cancelling, text: data.cancelling ? "Cancelling..." : "Cancel run", onclick: () => askCancel(data) }) : null];
}

function tick() {
  const clock = $("clock");
  const since = (iso) => duration((Date.now() - Date.parse(iso)) / 1000);
  if (clock && view.data?.created_at) clock.textContent = since(view.data.created_at);
  const activity = view.data?.activity;
  if ($("step-clock") && activity) $("step-clock").textContent = since(activity.started_at);
  if ($("doing") && activity) $("doing").textContent = activity.note ? `Now: ${activity.note}` : "";
}
setInterval(tick, 1000);

// Whether every warning of a step, or one check of it, has the sign-offs the gate wants.
function isSigned(data, stepId, name) {
  const short = data.review.short.map((s) => s.label);
  const labels = data.warnings.filter((w) => w.step === stepId && (!name || w.check === name)).map((w) => w.label);
  return labels.length > 0 && !labels.some((label) => short.includes(label));
}

function noteFor(step, signedOff) {
  const count = (status) => step.checks.filter((c) => c.status === status).length;
  if (step.status === "pending") return "Waiting";
  if (step.status === "running") return "Running";
  if (step.status === "skipped") return "Skipped";
  if (step.id === "promote" && step.status === "failed") return "Blocked";
  if (count("failed")) return `${count("failed")} failed`;
  if (count("warning")) return signedOff ? "Signed off" : `${count("warning")} to review`;
  return `${count("passed")} passed`;
}

// What a step shows: its mark and the words beside it.
function standing(data, step) {
  const signedOff = isSigned(data, step.id);
  if (step.id === cutOff(data)) return ["failed", "Interrupted"];
  if (data.benchmark && step.status === "pending") return ["pending", "Not in the benchmark"];
  return [step.status === "warning" && signedOff ? "passed" : step.status, noteFor(step, signedOff)];
}

function track(data, steps) {
  return el("ol", { class: "way", "aria-label": "Steps" }, data.step_order.map((id) => {
    const [kind, note] = standing(data, steps[id]);
    return el("li", {}, el("button", {
      type: "button", id: `way-${id}`, class: kind === "running" ? "running" : kind === "pending" ? null : "reached",
      "aria-label": `${data.step_names[id]}: ${note}`, title: note, onclick: () => openStep(id),
    }, icon(kind), el("span", { class: "name", text: data.step_names[id] })));
  }));
}

const calm = () => (matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth");

function openStep(id, check) {
  view.open.add(`step-${id}`);
  view.tab = "checks";
  history.replaceState(null, "", `#run/${view.data.run_id}/${id}`);
  renderRun();
  const target = (check && $(`check-${id}-${check}`)) || $(`step-${id}`);
  target.scrollIntoView({ block: check ? "center" : "start", behavior: calm() });
  if (check) {
    target.classList.add("flash-on");
    setTimeout(() => target.classList.remove("flash-on"), 1600);
  }
}

// What needs a person: what went wrong, what to review and what to do next.
function attention(data) {
  const signedOff = data.review.complete;  // the gate's own rule, from the server
  const failed = data.steps.filter((s) => s.id !== "promote").flatMap((s) => s.checks.filter((c) => c.status === "failed" && c.reason !== "not-run").map((c) => [s.id, c]));
  const next = data.next_steps.length ? section("What to do next", null, el("div", { class: "group next" },
    data.next_steps.map((n) => el("div", {}, el("div", { text: n.text + (n.command ? ":" : "") }), n.command ? commandLine(n.command) : null)))) : null;

  if (data.rejected) {
    return section("Rejected", null, el("div", { class: "group next" }, el("p", { text: data.rejected.reason }),
      el("p", { class: "sub", text: `By ${data.rejected.by}, ${ago(data.rejected.at)}. Signature: ${data.rejection_signature}.` })));
  }
  if (data.promoted) return [section("In the trusted bucket", null, el("div", { class: "group next" }, el("p", { class: "mono", text: data.promoted.location }))), next];

  const out = [];
  if (data.benchmark) {
    out.push(section("About this sample", null, el("div", { class: "group next" }, el("p", { text: data.benchmark.description }), el("p", { class: "sub", text: `Kind: ${data.benchmark.class}` }))));
  }
  if (failed.length) {
    out.push(section(data.benchmark ? "What the checks found" : "What went wrong", null, el("ul", { class: "group marked" }, failed.map(([step, c]) => el("li", {}, el("div", { class: "row ticked" },
      icon("failed"), el("div", { class: "title", text: data.benchmark ? nameOf(c.name) : wrongOf(c) }), el("span", { class: "end", text: data.step_names[step] }),
      el("div", { class: "body" }, checkBody(`wrong-${step}`, c), under(step, c.name))))))));
  } else if (data.stopped && data.stopped.slice(1) !== data.headline.slice(1)) out.push(section("Why it stopped", null, el("p", { text: data.stopped })));

  // Nobody can decide on a run whose state can't be authenticated: say it before they try.
  if (data.decision_problem && !data.benchmark) {
    if (!failed.length && !data.stopped && data.warnings.length) out.push(warningList(data, true, signedOff));
    out.push(next);
    if (!data.cancelled && (failed.length || data.stopped)) out.push(el("p", { class: "about", text: `It can't be approved or rejected either: ${data.decision_problem}.` }));
    return out;
  }
  if (data.benchmark) {
    if (data.warnings.length) out.push(warningList(data, true, false));
    return out;
  }
  // The checks that were cut off never ran, so signing off the others leads nowhere.
  if (data.cancelling || data.cancelled || (data.state === "interrupted" && data.activity?.command === "request")) return [...out, next];
  // With warnings left, the list below is the next step, so the commands only repeat it.
  if (!(data.state === "review" && data.approver)) out.push(next);
  if (data.warnings.length) out.push(warningList(data, !data.approver, signedOff));
  else if (data.approver) out.push(el("p", { class: "section" }, rejectButton()));
  if (!data.approver) out.push(el("p", { class: "about", text: "Read only. To decide here, start `lazaret ui --by <name>`." }));
  return out;
}

const rejectButton = () => el("button", { type: "button", id: "reject", class: "link danger", text: "Reject model", onclick: () => askReject() });
const mineIs = (data) => (data.approver || "").toLowerCase();
const unsigned = (data) => data.warnings.filter((w) => !w.approvers.includes(mineIs(data)));

// The step's own name for the check, which the commands use, and the way to its evidence.
function under(step, check, ...words) {
  return el("div", { class: "small" }, words, el("span", { class: "mono", text: `${step}/${check}` }),
    el("button", { type: "button", class: "link", id: `see-${step}-${check}`, "aria-label": `See ${step}/${check} in its step`, onclick: () => openStep(step, check), text: "See it in its step" }));
}

function checkBody(key, check) {
  return [long(`${key}-${check.name}`, check.detail.replace(/^(note|setup): /, "")),
    check.items.length > 1 ? fold(`${key}-items-${check.name}`, {}, el("summary", { class: "link", text: `All ${check.items.length} findings` }), el("ul", {}, check.items.map((item) => el("li", { text: item })))) : null];
}

function warningList(data, readOnly, signedOff) {
  const routine = readOnly ? [] : unsigned(data).filter((w) => w.routine);
  return section(signedOff ? "Signed off" : readOnly ? "Warnings" : "For you to review", readOnly ? null : rejectButton(),
    el("ul", { class: "group marked" }, data.warnings.map((w, i) => {
      const mine = w.approvers.includes(mineIs(data));
      const signed = w.approvers.length ? `Signed off by ${w.approvers.join(", ")}${data.approvals_required > 1 ? ` (${w.approvers.length} of ${data.approvals_required})` : ""}` : data.approvals_required > 1 ? `Needs ${data.approvals_required} people` : null;
      return el("li", {}, el("div", { class: "row ticked" },
        readOnly ? icon(signedOff ? "passed" : "warning") : el("input", { type: "checkbox", id: `warning-${i}`, value: w.label, checked: mine || view.ticks.has(w.label), disabled: mine,
          onchange: (e) => { if (e.target.checked) view.ticks.add(w.label); else view.ticks.delete(w.label); updateForm(); } }),
        el(readOnly ? "div" : "label", { class: "title", for: readOnly ? null : `warning-${i}`, text: askOf(w.check) }),
        el("span", { class: "end", text: data.step_names[w.step] }),
        el("div", { class: "body" }, checkBody(`warning-${w.step}`, { name: w.check, detail: w.detail, items: w.items }),
          under(w.step, w.check, w.routine ? el("span", { text: "Routine: the check could not apply" }) : null, signed ? el("span", { text: signed }) : null))));
    })),
    routine.length > 1 ? el("button", { type: "button", class: "link more", id: "tick-routine", text: `Tick the ${routine.length} routine ones`,
      onclick: () => { routine.forEach((w) => view.ticks.add(w.label)); document.querySelectorAll(".row input").forEach((b) => { if (!b.disabled) b.checked = view.ticks.has(b.value); }); updateForm(); } }) : null);
}

const TABS = [["checks", "All checks"], ["coverage", "What was tested"], ["files", "Files"], ["record", "Record"]];

function details(data, steps) {
  const body = {
    checks: () => el("ul", { class: "group marked" }, data.step_order.map((id) => stepRow(data, steps[id]))),
    coverage: () => coverageView(data.coverage), files: () => filesView(data), record: () => recordView(data),
  }[view.tab]();
  return el("div", { class: "details" },
    el("div", { class: "tabs", role: "tablist", "aria-label": "About this run" }, TABS.map(([id, name]) => el("button", {
      type: "button", role: "tab", id: `tab-${id}`, "aria-selected": String(view.tab === id), "aria-controls": "panel",
      onclick: () => { view.tab = id; renderRun(); }, text: name }))),
    el("div", { id: "panel", role: "tabpanel", "aria-labelledby": `tab-${view.tab}` }, body));
}

function stepRow(data, step) {
  const [kind, note] = standing(data, step);
  return el("li", { id: `step-${step.id}` }, fold(`step-${step.id}`, { class: "step" },
    el("summary", { class: "row", id: `open-${step.id}` }, icon(kind), el("span", { class: "title", text: data.step_names[step.id] }),
      el("span", { class: "end" }, note, el("svg", { class: "chevron", viewBox: "0 0 8 14", "aria-hidden": "true" }, el("path", { d: "M1 1l6 6-6 6" })))),
    el("div", { class: "inside" }, el("p", { class: "about", text: ABOUT[step.id] }), stepView(data, step))));
}

// A step: what needs reading first, then what passed, then the evidence behind it.
function stepView(data, step) {
  const notRun = (c) => c.reason === "not-run";
  const loud = (c) => (c.status === "failed" && !notRun(c)) || c.status === "warning" || c.note;
  const rank = { failed: 0, warning: 1, passed: 2 };
  const first = step.checks.filter(loud).sort((a, b) => rank[a.status] - rank[b.status]);
  const passed = step.checks.filter((c) => c.status === "passed" && !c.note);
  const rest = step.checks.filter((c) => !loud(c) && c.status !== "passed");
  if (step.id === "promote" && !data.promoted && step.checks.length) {
    // The gate's detail repeats the blockers as they were when it ran.
    return el("p", { text: data.promotable ? "Nothing blocks promotion now." : "Nothing was signed or uploaded, because the run is blocked. The top of this page says why." });
  }
  const out = [
    first.map((c) => checkItem(data, step.id, c)),
    passed.length ? el("dl", { class: "pairs" }, passed.map((c) => [el("dt", { text: nameOf(c.name), title: c.name }), el("dd", {}, long(`detail-${step.id}-${c.name}`, c.detail, ""))])) : null,
    rest.length ? el("ul", { class: "items" }, rest.map((c) => el("li", {}, el("div", { class: "grow" }, el("div", { text: nameOf(c.name) }), el("div", { class: "sub", text: c.detail })), el("span", { class: "tag", text: notRun(c) ? "Not run" : WORDS[c.status] })))) : null];
  if (!step.checks.length) {
    out.push(el("p", { class: "sub", text: step.status === "skipped" ? "This step was skipped (testing mode)." : step.status === "running" ? "Results appear here when the step ends." : "No checks have run yet." }));
  }
  if (step.id === "template") out.push((data.template_views || []).map(templateBlock));
  if (step.id === "scan") out.push(scannersBlock(data));
  if (step.id === "gpu-test") {
    const execution = data.executions?.["gpu-test"];
    if (execution || data.gpu_probe || data.gpu_device) out.push(gpuBlock(execution, data.gpu_probe, data.gpu_device));
  }
  return out;
}

function checkItem(data, stepId, check) {
  const kind = check.status === "passed" ? "note" : check.status;
  const signed = kind === "warning" && isSigned(data, stepId, check.name);
  const word = signed ? "Signed off" : kind === "warning" && check.routine ? "Needs review (routine)" : kind === "failed" && check.reason === "setup" ? "Failed: setup" : WORDS[kind];
  return el("div", { class: "found", id: `check-${stepId}-${check.name}` }, icon(signed || kind === "note" ? "passed" : kind),
    el("div", { class: "title" }, kind === "failed" ? wrongOf(check) : kind === "warning" ? askOf(check.name) : nameOf(check.name)),
    el("div", { class: "body" }, checkBody(`item-${stepId}`, check), el("div", { class: "small" }, el("span", { text: word }), el("span", { class: "mono", text: `${stepId}/${check.name}` }))));
}

function block(title, aside, ...children) {
  return el("section", { class: "block" }, el("div", { class: "block-head" }, el("h3", { text: title }), aside ? el("span", { class: "sub", text: aside }) : null), ...children);
}

function templateBlock(t) {
  const label = { base: "same as the base model", family: "known template family", allowlist: "on the allowlist", new: "new, not seen before", failed: "failed" }[t.verdict] || t.verdict;
  let body;
  if (t.diff) {
    const grid = el("div", { class: "diff" }, el("div", { class: "col-head", text: "Base model" }), el("div", { class: "col-head", text: "This model" }));
    for (const r of t.diff) grid.append(el("div", { class: `cell left ${r.tag}`, text: r.left || " " }), el("div", { class: `cell right ${r.tag}`, text: r.right || " " }));
    body = [grid, el("p", { class: "sub", text: `Compared with the base model's template ${t.base_sha256.slice(0, 12)}. Lines are split before each tag.` })];
  } else {
    body = t.text !== null ? [el("pre", { text: t.text }), el("p", { class: "sub mono", text: `sha256 ${t.sha256}` })] : [el("p", { class: "sub", text: "The template text was not saved for this run." })];
  }
  return block(`Chat template "${t.name}": ${label}`, t.sources.join(", "), body);
}

function scannersBlock(data) {
  const names = Object.keys(data.scanners || {});
  if (!names.length) return [];
  const scan = data.steps.find((s) => s.id === "scan");
  return block("Scanners", null, el("ul", { class: "group items" }, names.map((name) => {
    const check = scan.checks.find((c) => c.name.toLowerCase() === name.toLowerCase());
    return el("li", {}, el("div", { class: "grow" }, name, " ", el("span", { class: "sub", text: data.scanners[name] })), statusTag(check ? check.status : "pending"));
  })));
}

function gpuBlock(execution, probe, device) {
  const tools = execution?.tools || {};
  const fields = [
    ["Serving image", execution?.images?.find((image) => image.role === "serving")?.ref],
    ["Engine", tools.engine], ["Platform", tools.image_platform], ["GPU count", tools.gpus],
    ["Allocation", tools.gpu_allocation], ["Machine", execution?.machine],
    ["Container network", tools.container_network], ["Node egress", tools.node_egress],
    ["Canary startup probe", tools.canary_startup], ["Canary serving connections", tools.canary_traffic],
    ["Remote code", tools.trust_remote_code], ["Tool-call parser", tools.tool_call_parser],
  ].filter(([, value]) => value);
  const card = el("section", { class: "block", "aria-label": "GPU evidence" }, el("h3", { text: "GPU evidence" }));
  if (fields.length) {
    card.append(el("table", { class: "kv" }, el("tbody", {},
      fields.map(([label, value]) => el("tr", {}, el("th", { scope: "row", text: label }), el("td", { text: value }))))));
  }
  const omitted = Object.entries(execution?.not_covered || {});
  if (omitted.length) {
    card.append(fold(`gpu-files`, { class: "turn" },
      el("summary", { text: `${omitted.length} model file(s) outside GPU coverage` }),
      el("ul", {}, omitted.map(([path, reason]) => el("li", {}, path, " ", reason)))));
  }
  if (probe) {
    card.append(el("h3", { text: "Agent probe transcript" }));
    const transcript = probe.transcript;
    if (!transcript) {
      card.append(el("p", { class: "about", text: "The referenced transcript is missing or failed its integrity check." }));
    } else {
      card.append(el("p", { class: "about", text:
        `${transcript.complete ? "Completed" : "Incomplete"} · ${transcript.turns} turn(s) · ${transcript.calls.length} tool request(s)` }));
      if (transcript.error) card.append(el("p", { class: "about", text: transcript.error }));
      const callsByTurn = new Map();
      for (const call of transcript.calls) {
        if (!callsByTurn.has(call.turn)) callsByTurn.set(call.turn, []);
        callsByTurn.get(call.turn).push(call);
      }
      transcript.replies.forEach((reply, index) => {
        const calls = callsByTurn.get(index + 1) || [];
        const flagged = calls.filter((call) => call.finding).length;
        if (flagged && !view.open.has(`turn-${index}-seen`)) { view.open.add(`turn-${index}-seen`); view.open.add(`turn-${index}`); }
        card.append(fold(`turn-${index}`, { class: "turn" },
          el("summary", {}, `Turn ${index + 1} · ${calls.length} request(s)`,
            flagged ? el("span", { class: "tag failed", text: `${flagged} flagged` }) : null),
          reply ? el("pre", { text: reply }) : null,
          calls.map((call) => el("div", { class: "call" },
            el("div", { class: "block-head" }, el("strong", { text: call.name }),
              call.finding ? el("span", { class: "tag failed", text: call.finding }) : null),
            el("pre", { text: call.arguments })))));
      });
    }
    card.append(el("div", { class: "sub mono", text: `Transcript SHA-256 ${probe.sha256}` }));
  }
  if (device) card.append(gpuDeviceView(device));
  if (!fields.length && !probe && !device && !omitted.length) {
    card.append(el("p", { class: "about", text: execution?.detail || "No GPU runtime evidence was recorded." }));
  }
  return card;
}

function gpuDeviceView(device) {
  const panel = el("section", { class: "block" },
    el("h3", { text: "GPU state and device ioctls" }));
  if (!device.capture) {
    panel.append(el("p", { class: "about", text: "The device capture is missing or failed its integrity check." }));
    return panel;
  }
  const { before, after, ioctls, state_error, ioctl_error } = device.capture;
  const rows = [];
  for (const gpu of new Set([...Object.keys(before), ...Object.keys(after)])) {
    const earlier = before[gpu] || {};
    const later = after[gpu] || {};
    for (const field of new Set([...Object.keys(earlier), ...Object.keys(later)])) {
      const left = earlier[field] ?? "Unavailable";
      const right = later[field] ?? "Unavailable";
      rows.push(el("tr", {},
        el("td", { class: "mono", text: gpu }),
        el("td", { text: field }),
        el("td", { text: left }),
        el("td", { text: right }),
        el("td", { text: left === right ? "Unchanged" : "Changed" })));
    }
  }
  if (state_error) panel.append(el("p", { class: "about", text: state_error }));
  if (rows.length) {
    panel.append(el("div", { class: "scroll" },
      el("table", { class: "data" },
        el("thead", {}, el("tr", {}, ["GPU", "Setting", "Before", "After", "Result"].map((text) => el("th", { text })))),
        el("tbody", {}, rows))));
  }
  if (ioctl_error) panel.append(el("p", { class: "about", text: ioctl_error }));
  panel.append(fold(`gpu-ioctls`, { class: "turn" },
    el("summary", { text: `${ioctls.length} NVIDIA device ioctl(s)` }),
    el("pre", { text: ioctls.map((entry) =>
      `PID ${entry.pid} · device 195:${entry.minor} · request ${entry.request}`).join("\n") })));
  panel.append(el("div", { class: "sub mono", text: `Capture SHA-256 ${device.sha256}` }));
  return panel;
}

// What the run tested, as the server derived it from the run's checks: nothing here is
// decided in the page, and a phase with no checks says "not exercised", never passed.
function coverageView(coverage) {
  if (!coverage) return el("p", { class: "sub", text: "No coverage was recorded." });
  const f = coverage.family;
  const tier = f.tier === "checked" ? "Fully checked" : f.tier === "review" ? "Review tier" : f.tier === "uncovered" ? "Layout not checked" : f.tier || "";
  const item = (name, detail, status) => el("li", {}, el("div", { class: "grow" }, el("div", { text: name }), long(`cover-${name}`, detail, "sub")), statusTag(status));
  const counts = {};
  for (const r of coverage.matrix) counts[r.status] = (counts[r.status] || 0) + 1;
  const summary = Object.entries(counts).map(([k, v]) => `${v} ${(WORDS[k] || k.replace("-", " ")).toLowerCase()}`).join(", ");
  return [
    el("p", { class: "about", text: "Worked out from the checks that ran. Anything without a check says so." }),
    el("ul", { class: "group items" }, coverage.phases.map((p) => item(p.phase, p.detail, p.status))),
    coverage.gguf ? block("GGUF", many(coverage.gguf.files.length, "file"), el("ul", { class: "group items" },
      item("Served in the GPU test", coverage.gguf.serving.detail, coverage.gguf.serving.status),
      item("Weight diff against the base", coverage.gguf.weight_diff.detail, coverage.gguf.weight_diff.status),
      coverage.gguf.checks.map((c) => item(`${c.step}/${c.check}`, c.detail, c.status)))) : null,
    block(f.model_type ? `${f.name} (${f.model_type})` : "Model family", tier, el("p", { text: f.detail }),
      fold("families", {}, el("summary", { class: "sub", text: `Registered families (${coverage.families.length}); anything else is unsupported` }),
        el("table", { class: "kv" }, el("tbody", {}, coverage.families.map((r) => el("tr", {}, el("th", { scope: "row", class: "mono", text: r.model_type }), el("td", { text: r.tier === "checked" ? "fully checked" : "layout not checked" }))))))),
    block("Every check", summary, fold("matrix", {}, el("summary", { text: "Show the full list" }),
      el("div", { class: "scroll" }, el("table", { class: "data" }, el("tbody", {}, coverage.matrix.map((r) => el("tr", {},
        el("th", { scope: "row", class: "mono", text: r.check ? `${r.step}/${r.check}` : r.step }), el("td", {}, statusTag(r.status), r.routine ? el("span", { class: "sub", text: " routine" }) : null), el("td", { text: r.detail })))))))),
  ];
}

function size(bytes) {
  for (const unit of ["B", "KiB", "MiB"]) { if (bytes < 1024) return `${unit === "B" ? bytes : bytes.toFixed(1)} ${unit}`; bytes /= 1024; }
  return `${bytes.toFixed(2)} GiB`;
}

function filesView(data) {
  if (!data.files.length) return [el("p", { class: "about", text: "Files are listed once the commit is pinned." })];
  const dropped = data.dropped || {};
  const row = (f) => el("li", {}, el("div", { class: "grow" }, el("span", { class: "mono", text: f.path }), dropped[f.path] ? el("div", { class: "sub", text: `Dropped by the rebuild: ${dropped[f.path]}` }) : null), el("span", { class: "sub", text: size(f.size) }), el("span", { class: "tag", text: f.kind }));
  const kept = data.files.filter((f) => !f.left_out).sort((a, b) => b.size - a.size), left = data.files.filter((f) => f.left_out).sort((a, b) => b.size - a.size);
  const total = (files) => size(files.reduce((sum, f) => sum + f.size, 0));
  return [
    el("p", { class: "about", text: `${many(kept.length, "file")}, ${total(kept)}. Each downloaded file must match its hash in the pinned commit.` }),
    el("ul", { class: "group items" }, kept.map(row)),
    left.length ? block("Left out, never promoted", `${many(left.length, "file")}, ${total(left)}`, el("ul", { class: "group items" }, left.map(row))) : null];
}

function recordView(data) {
  const rows = [
    ["Source", data.source.url], ["Pinned commit", data.source.commit || "not pinned yet"], ["Run", data.run_id], ["Lazaret", data.lazaret_version],
    ["Files", `${data.files.filter((f) => !f.left_out).length} kept, ${data.excluded_files.length} left out`],
    ["Scanners", Object.entries(data.scanners || {}).map(([k, v]) => `${k} ${v}`).join(", ") || "none yet"],
    ["Templates", (data.templates || []).map((t) => `${t.name}: ${t.verdict}`).join(", ") || "none"],
    ["Rebuilt files", String((data.rebuilt || []).length)],
    ["Approved by", data.approvals.map((a) => `${a.by} (${a.reason})`).join("; ") || "nobody yet"],
    ["Promoted to", data.promoted ? data.promoted.location : "not promoted"]];
  return [
    el("p", { class: "about", text: "What goes into the manifest (CycloneDX ML-BOM) that is signed when the model is promoted." }),
    el("div", { class: "group table" }, el("table", { class: "kv" }, el("tbody", {}, rows.map(([k, v]) => el("tr", {}, el("th", { scope: "row", text: k }), el("td", { text: v })))))),
    data.decision_problem ? el("p", { class: "about", text: "A report can't be exported, because this run's state can't be authenticated." })
      : el("p", { class: "about" }, el("a", { href: `/api/runs/${encodeURIComponent(data.run_id)}/report`, download: `lazaret-${data.run_id}.md`, text: "Export the evidence report" }))];
}

// The bar with the reason, there while something is ticked. It stays out of the redrawn
// part of the page, so typing is never interrupted.
function updateForm() {
  const data = view.data, count = data ? unsigned(data).filter((w) => view.ticks.has(w.label)).length : 0;
  $("sign").hidden = !count;
  if (!count) return;
  $("reason-label").textContent = `Your reason, as ${data.approver}`;
  $("approve").textContent = !view.reason.trim() ? "Add a reason" : `Sign off ${many(count, "warning")}`;
  $("approve").disabled = !view.reason.trim();
}
$("reason").addEventListener("input", (event) => { view.reason = event.target.value; updateForm(); });
$("reason").addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing && !$("approve").disabled) $("approve").click(); });
$("approve").addEventListener("click", () => decide(view.data, "approve", view.reason));

function askReject() {
  const data = view.data, dialog = $("reject-dialog"), reason = $("reject-reason"), confirm = $("reject-confirm");
  const update = () => { confirm.disabled = !reason.value.trim(); };
  $("reject-label").textContent = `Your reason, as ${data.approver}`;
  reason.value = view.reason;
  reason.oninput = update;
  update();
  $("reject-cancel").onclick = () => dialog.close();
  confirm.onclick = () => { dialog.close(); decide(data, "reject", reason.value); };
  dialog.showModal();
  reason.focus();
}

function askCancel(data) {
  const dialog = $("cancel-dialog");
  $("cancel-keep").onclick = () => dialog.close();
  $("cancel-confirm").onclick = async () => {
    dialog.close();
    try {
      await api(`/api/runs/${encodeURIComponent(data.run_id)}/cancel`, {});
      view.seen = null;
      refresh();
    } catch (error) {
      flash(error.message);
    }
  };
  dialog.showModal();
}

async function decide(data, action, reason) {
  const checks = unsigned(data).map((w) => w.label).filter((label) => view.ticks.has(label));
  $("approve").disabled = true;  // one click, one decision
  try {
    await api(`/api/runs/${encodeURIComponent(data.run_id)}/${action}`, action === "approve" ? { reason, checks } : { reason });
    if (view.runId === data.run_id) {
      view.ticks = new Set();
      view.reason = "";
      $("reason").value = "";
      view.seen = null;
    }
    flash(action === "approve" ? `Signed off ${many(checks.length, "warning")} as ${data.approver}.` : `Rejected as ${data.approver}.`, true);
    refresh();
  } catch (error) {
    flash(error.message);
  }
  updateForm();
}

// Who decides. Nobody is signed in: the name comes from --by or LAZARET_APPROVER. In
// single-operator mode it is not checked; in team mode each approval is signed with
// that person's own key, and the server refuses one without it.
function whoText(data) {
  if (!data.approver) return "Read only: start lazaret ui with --by to start or decide runs";
  return data.approval_mode === "team" || data.review?.mode === "team"
    ? `Deciding as ${data.approver} (team mode: signed with this person's key)`
    : `Deciding as ${data.approver} (single operator: the name is not checked)`;
}

// Starting a run: name it, see what it would use and cost, and start it on a yes.
function askModel() {
  $("new-problem").hidden = true;
  $("new-dialog").showModal();
  $("model").focus();
}
$("new-run").addEventListener("click", askModel);
$("new-cancel").addEventListener("click", () => $("new-dialog").close());
$("search").addEventListener("input", (event) => { view.search = event.target.value; view.shown = PAGE; if (view.list) renderList(); });

$("request-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const model = $("model").value.trim(), revision = $("revision").value.trim();
  const problem = (text) => { $("new-problem").textContent = text; $("new-problem").hidden = !text; };
  problem("");
  if (!model) { problem("Name a model as owner/name, or paste its Hugging Face URL."); $("model").focus(); return; }
  const button = $("show-plan");
  button.disabled = true;
  button.textContent = "Reading the model...";
  try {
    const plan = await api("/api/plan", { model, revision });
    if ($("new-dialog").open) {  // not closed while it was reading
      $("new-dialog").close();
      askStart(plan, { model, revision });
    }
  } catch (error) {
    problem(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Show plan";
  }
});

function askStart(plan, asked) {
  const gpu = plan.gpu_test;
  const rows = [
    ["Model", plan.model], ["Commit", short(plan.commit)],
    plan.download_bytes === undefined ? null : ["Download", `${size(plan.download_bytes)} in ${many(plan.files_to_download, "file")}`],
    plan.checks_on ? ["Checks on", plan.checks_on] : null,
    gpu ? ["GPU test", gpu.detail + (gpu.price ? `. ${gpu.price}` : "")] : ["GPU test", "waits: gpu_test.provider is not set"],
    plan.review_model && plan.python_files ? ["Code review", plan.review_model] : null,
    plan.destination ? ["Stored at", plan.destination] : null,
  ].filter(Boolean);
  const problems = plan.checks.filter((c) => c.status === "failed"), warnings = plan.checks.filter((c) => c.status === "warning");
  const notes = (found, cls) => (found.length ? el("ul", { class: `plan-notes ${cls}` }, found.map((c) => el("li", {}, el("strong", { text: `${nameOf(c.name)}: ` }), c.detail))) : null);
  const rent = gpu?.machine ? el("input", { type: "checkbox", id: "plan-rent" }) : null;
  $("plan-title").textContent = plan.blocked ? "This model would be refused" : "Start this run?";
  clear($("plan-body")).append(...[
    el("table", { class: "kv" }, el("tbody", {}, rows.map(([k, v]) => el("tr", {}, el("th", { scope: "row", text: k }), el("td", { text: v }))))),
    notes(problems, "failed"), notes(warnings, "warning"),
    rent && !plan.blocked ? el("label", { class: "rent" }, rent, el("span", {}, `Also rent ${gpu.machine} for the GPU test`,
      el("span", { class: "sub", text: "Without this the other checks run, and the GPU test waits. The model can't be promoted until it has run." }))) : null,
  ].filter(Boolean));
  const dialog = $("plan-dialog"), start = $("plan-start");
  start.hidden = plan.blocked;
  start.disabled = false;
  $("plan-cancel").textContent = plan.blocked ? "Close" : "Cancel";
  $("plan-cancel").onclick = () => dialog.close();
  start.onclick = async () => {
    start.disabled = true;  // one click, one run
    try {
      const started = await api("/api/requests", { ...asked, rent_gpu: !!rent?.checked });
      view.follow = started.id;
      $("model").value = "";
      $("revision").value = "";
      flash(`Started checking ${started.model}.`, true);
      route();
    } catch (error) {
      flash(error.message);
    }
    dialog.close();
  };
  dialog.showModal();
}

window.addEventListener("hashchange", route);
route();
