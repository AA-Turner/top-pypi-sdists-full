"use strict";

const byId = (id) => document.getElementById(id);
const numbers = new Intl.NumberFormat("en-US");
const compact = new Intl.NumberFormat("en-US", {notation: "compact", maximumFractionDigits: 1});
const currency = new Intl.NumberFormat("en-US", {style: "currency", currency: "CNY", currencyDisplay: "narrowSymbol"});
const date = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Shanghai", month: "short", day: "2-digit",
  hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});
let snapshot = {};
let queueFilter = "";

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value != null) node.textContent = value;
  return node;
}

function number(value, formatter = numbers) {
  return Number.isFinite(value) ? formatter.format(value) : "—";
}

function timestamp(value) {
  return Number.isFinite(value) ? date.format(value * 1000) : "—";
}

function percent(value) {
  return Number.isFinite(value) ? value.toFixed(1) + "%" : "—";
}

function age(value) {
  const minutes = Math.max(0, Math.floor(value / 60));
  return minutes < 60 ? minutes + "m" : Math.floor(minutes / 60) + "h " + minutes % 60 + "m";
}

function sourceText(name, state, staleSeconds) {
  if (!state?.sampled_at) return name + " unavailable";
  const stale = state.error || Date.now() / 1000 - state.sampled_at > staleSeconds;
  return name + " " + timestamp(state.sampled_at) + (stale ? " (stale)" : "");
}

function card(label, value, detail) {
  const node = element("article", null, "card");
  node.append(element("h3", label), element("p", value, "value"), element("p", detail, "muted"));
  return node;
}

function liveGroup(id, title, metrics, services = []) {
  const group = element("section", null, "panel live-group");
  const heading = element("h2", title);
  heading.id = "live-" + id;
  group.setAttribute("aria-labelledby", heading.id);
  const grid = element("dl", null, "live-metrics");
  for (const [label, value, detail] of metrics) grid.append(liveMetric(label, value, detail));
  group.append(heading, grid);
  if (services.length) {
    const row = element("dl", null, "live-services");
    for (const [label, value, detail] of services) row.append(liveMetric(label, value, detail));
    group.append(row);
  }
  return group;
}

function liveMetric(label, value, detail) {
  const metric = element("div", null, "live-metric");
  const reading = element("dd");
  reading.append(element("span", value, "value"));
  if (detail) reading.append(element("span", detail, "muted"));
  metric.append(element("dt", label), reading);
  return metric;
}

function queuedAgePanel(data) {
  if (!data) return element("p", "Queued job age unavailable.", "panel empty");
  const labels = [
    ["under_15m", "< 15 min"], ["15m_1h", "15–60 min"], ["1h_2h", "1–2 h"],
    ["2h_3h", "2–3 h"], ["3h_4h", "3–4 h"], ["4h_5h", "4–5 h"],
    ["5h_6h", "5–6 h"], ["over_6h", "> 6 h"],
  ];
  const values = labels.map(([key, label]) => ({label, count: data?.[key] ?? 0}));
  const total = values.reduce((sum, row) => sum + row.count, 0);
  const panel = element("section", null, "panel queued-age");
  panel.append(element("h2", "Queued job age"),
    element("p", number(total) + " queued jobs · Age since submission", "metadata"));
  const graph = element("div", null, "age-chart");
  graph.setAttribute("role", "img");
  graph.setAttribute("aria-label", "Queued job age distribution: " + values.map(row => row.label + " " + row.count).join(", "));
  const maximum = Math.max(1, ...values.map(row => row.count));
  for (const row of values) {
    const item = element("div", null, "age-column");
    item.append(element("strong", number(row.count), "age-count"));
    const track = element("div", null, "age-track");
    const fill = element("span", null, "age-fill");
    fill.style.height = (100 * row.count / maximum) + "%";
    track.append(fill);
    item.append(track, element("span", row.label, "age-label"));
    graph.append(item);
  }
  panel.append(graph);
  return panel;
}

function trialQueuePanel(rows, selected = queueFilter) {
  const panel = element("section", null, "panel trial-queue");
  const heading = element("div", null, "trial-queue-head");
  heading.append(element("h2", "Active and pending trials"));
  const controls = element("div", null, "controls ranges");
  controls.setAttribute("aria-label", "Trial workload filter");
  for (const [value, label] of [["", "All"], ...workloads]) {
    const button = element("button", label);
    button.type = "button";
    button.setAttribute("aria-pressed", String(selected === value));
    button.addEventListener("click", () => {
      queueFilter = value;
      panel.replaceWith(trialQueuePanel(rows));
    });
    controls.append(button);
  }
  heading.append(controls);
  panel.append(heading);
  const filter = selected;
  const filtered = (rows ?? []).filter(row => !filter || row.workload === filter);
  const owners = new Map();
  for (const row of filtered) {
    if (!owners.has(row.owner)) owners.set(row.owner, {running: 0, pending: 0});
    owners.get(row.owner)[row.state === "running" ? "running" : "pending"] += row.count;
  }
  const tableRows = [...owners].sort((a, b) => b[1].running + b[1].pending - a[1].running - a[1].pending || a[0].localeCompare(b[0]))
    .map(([owner, value]) => [ownerLink(owner), number(value.running), number(value.pending)]);
  panel.append(table(["User", "Running trials", "Pending trials"], tableRows,
    rows ? "No active or pending trials." : "Trial queue sample unavailable."));
  return panel;
}

function diskMetric(path, usage) {
  return ["Disk " + path, percent(usage?.used_percent),
    Number.isFinite(usage?.available_bytes)
      ? number(Math.round(usage.available_bytes / 2 ** 30)) + " GiB free"
      : "Unavailable"];
}

function ackResources(source) {
  const panel = element("section", null, "panel ack-panel");
  const report = source.data?.ack;
  panel.append(element("h2", "ACK · " + (source.data?.namespace ?? "Executors")));
  if (!report) {
    panel.append(element("p", "Waiting for ACK samples", "metadata"));
    return panel;
  }
  const {current: now, average: avg, start, end, minutes} = report;
  const num = value => Number.isFinite(value) ? value.toLocaleString("en-US", {maximumFractionDigits: 1}) : "—";
  const stale = source.failed_at || Date.now()/1000 - end > 180;
  const actual = now.actual ?? now.observed;
  const measured = avg.actual;
  const scope = "Rolling 1h · " + timestamp(start) + " – " + timestamp(end) +
    " CST · " + minutes + "/60 samples · All users";
  panel.append(element("p", (stale ? "Stale data · " : "") + scope, "metadata"));
  const cards = element("div", null, "ack-grid");
  for (const [key, name, unit] of [["cpu","CPU","cores"],["memory","Memory","GiB"],
      ["storage","Ephemeral storage","GiB"],["pods","Pods","count"]]) {
    const q = now[key], m = avg[key];
    const item = element("article", null, "ack-cell");
    item.append(element("h3", name + " · " + unit));
    const head = element("div", null, "ack-reading");
    head.append(element("strong", num(q?.used)), element("span", " / " + num(q?.total), "muted"));
    item.append(head);
    if (q) {
      const meter = element("progress");
      meter.setAttribute("aria-label", name + " quota used");
      meter.max = q.total;
      meter.value = q.used;
      item.append(meter);
    }
    item.append(element("p", "Avg " + num(m?.used) + " · " + percent(m?.percent) +
      " · n=" + (m?.count ?? 0), "metadata"));
    if (q?.limit) item.append(element("small", "Limit quota " + num(q.limit), "muted"));
    if (key === "pods") item.append(element("small", num(now.running) + " running · " + num(now.pending) + " pending", "muted"));
    cards.append(item);
  }
  panel.append(element("h3", "Reserved now / request quota"), cards);
  const coverage = num(now.measured) + "/" + num(now.running) + " running Pods";
  const currentLabel = now.actual ? "Measured now" : now.observed ? "Measured subtotal" : "Measurement unavailable";
  panel.append(liveGroup("ack-actual", currentLabel + " · " + coverage, [
    ["CPU · cores", num(actual?.cpu), "Average " + num(measured?.cpu)],
    ["Memory · GiB", num(actual?.memory), "Average " + num(measured?.memory)],
    ["Complete samples", (measured?.count ?? 0) + " / " + minutes, "Only complete readings enter the average"]
  ]));
  if (avg.observed && avg.observed.count > (measured?.count ?? 0)) {
    const obs = avg.observed;
    panel.append(element("p", "Mean measured subtotal · " + num(obs.cpu) + " cores · " +
      num(obs.memory) + " GiB · " + obs.count + " readings · " + obs.covered + "/" +
      obs.running + " Pod observations", "metadata"));
  }
  return panel;
}

function providerPanel(sample) {
  const panel = element("section", null, "panel provider-panel");
  const heading = element("div", null, "trial-queue-head");
  const data = sample?.data;
  const stale = sample?.error || !sample?.sampled_at || Date.now()/1000 - sample.sampled_at > 60;
  heading.append(element("h2", "DeepSeek routing"),
    element("span", stale ? sourceText("Channels", sample, 60) :
      "All users · " + number(data?.waiting) + " waiting for provider · " + number(data?.failovers) + " total failovers", "metadata"));
  panel.append(heading);
  const grid = element("div", null, "provider-grid");
  const reasons = {balance: "402 · Insufficient balance", auth: "Credentials rejected",
    limit: "429 · Rate limit", transport: "Upstream error", manual: "Paused by operator"};
  for (const [id, label] of [["bingxing", "Bingxing"], ["deepseek", "DeepSeek official"]]) {
    const p = data?.channels?.[id];
    if (!p) continue;
    const row = element("div", null, "provider-row");
    const state = stale ? "stale" : p.state;
    const badge = element("span", state, "provider-state " + state);
    const line = element("div", null, "provider-line");
    const usage = number(p.active) + (p.effective != null ? " / " + number(p.effective) : "") + " slots";
    line.append(element("strong", label), badge, element("strong", usage));
    row.append(line);
    if (p.limit != null) {
      const meter = element("progress");
      meter.max = Math.max(1, p.effective);
      meter.value = p.active;
      meter.setAttribute("aria-label", label + " reserved slots");
      row.append(meter);
    }
    const detail = [p.limit != null ? "Configured cap " + number(p.limit) : "Shared scheduler capacity"];
    if (p.reason) detail.push(reasons[p.reason] || "Channel unavailable");
    if (p.until && state === "cooldown") detail.push("Probe due " + timestamp(p.until) + " UTC+8");
    if (state === "probing") detail.push("Checking availability");
    row.append(element("div", detail.join(" · "), "metadata"));
    grid.append(row);
  }
  panel.append(grid);
  return panel;
}

function renderLive() {
  const queue = snapshot.queue?.data;
  const host = snapshot.host?.data;
  const k8s = snapshot.k8s?.data;
  const singapore = snapshot.singapore?.data;
  const count = (state, backend) => queue?.counts
    .filter((r) => r.state === state && (!backend || backend === r.backend))
    .reduce((sum, r) => sum + r.count, 0);
  const queued = queue?.counts.filter((r) => r.state === "queued" && r.oldest != null) ?? [];
  const oldest = queued.length ? Math.min(...queued.map((r) => r.oldest)) : null;
  const slots = (backend) => [
    number(count("running", backend)), number(queue?.limits[backend]),
  ].join(" / ");
  const workload = liveGroup("workload", "Workload and capacity", [
    ["Queued", number(count("queued")), oldest ? "Oldest " + age(Date.now() / 1000 - oldest) : ""],
    ["Running", number(count("running")), "Task slots"],
    ["Docker", slots("docker"), "Slots in use"],
    ["Kubernetes", slots("k8s"), "Slots in use"],
  ]);
  const monitor = liveGroup("monitor", "Monitor host", [
    ["CPU", percent(host?.cpu_percent)],
    ["Memory", percent(host?.memory?.used_percent)],
    ...["/", "/data"].map((path) => diskMetric(path, host?.disks?.[path])),
  ]);
  const hosts = element("div", null, singapore ? "live-hosts" : "");
  hosts.append(monitor);
  if (singapore) {
    const cleanup = singapore.cleanup;
    const result = cleanup ? (cleanup.ok ? "Succeeded" : "Failed") : "No run recorded";
    const cleanupDetails = cleanup
      ? timestamp(cleanup.last_finished) + " · " + number(cleanup.removed_tags) + " tags removed"
        + (cleanup.cache_reclaimed ? " · " + cleanup.cache_reclaimed + " cache reclaimed" : "")
      : "";
    hosts.append(liveGroup("singapore", "Singapore build host", [
      ["CPU", percent(singapore.cpu_percent)],
      ["Memory", percent(singapore.memory_percent)],
      ...["/", "/mnt/hot"].map((path) => diskMetric(path, singapore.disks?.[path])),
    ], [
      ["Docker engine", singapore.docker_active ? "Running" : "Unavailable"],
      ["Image cleanup", result, (singapore.cleanup_active ? "Scheduled" : "Timer inactive")
        + (cleanupDetails ? " · " + cleanupDetails : "")],
    ]));
  }
  const queuePanels = element("div", null, "queue-panels");
  queuePanels.append(queuedAgePanel(queue?.queued_age), trialQueuePanel(queue?.trial_counts));
  byId("live").replaceChildren(workload, providerPanel(snapshot.providers), queuePanels);
  byId("image-live").replaceChildren(capacityPanel(snapshot.builds, snapshot.singapore), imageBuildPanel(snapshot.builds), downloadPanel(snapshot.builds));
  const groups = [hosts];
  const ackPanel = byId("ack-resources");
  if (ackPanel) {
    ackPanel.hidden = !snapshot.k8s;
    if (snapshot.k8s) ackPanel.replaceChildren(ackResources(snapshot.k8s));
  }
  byId("hosts").replaceChildren(...groups);
  const pulse = byId("pulse");
  pulse.replaceChildren(element("strong", "Fleet"));
  for (const [target, label, value] of [
    ["runs", "Running", number(count("running"))],
    ["runs", "Queued", number(count("queued"))],
    ["builds", "Image waits", number(snapshot.builds?.data?.waiting)],
    ["runs", "Oldest wait", oldest ? age(Date.now() / 1000 - oldest) : "—"],
    ...(k8s?.ack ? [["resources", "ACK Pods", number(k8s.ack.current.pods?.used) + " / " +
      number(k8s.ack.current.pods?.total)]] : []),
    ["resources", "CPU", percent(host?.cpu_percent)],
    ["resources", "Memory", percent(host?.memory?.used_percent)],
    ...["/", "/data"].map(path => ["resources", path, diskMetric(path, host?.disks?.[path])[2]]),
  ]) {
    const link = element("a", label);
    link.href = "#" + target;
    link.append(element("b", value));
    pulse.append(link);
  }
  renderOperations();
  renderOwners();
  const sources = [sourceText("Queue", snapshot.queue, 60), sourceText("Host", snapshot.host, 90)];
  if (snapshot.singapore) sources.push(sourceText("Singapore", snapshot.singapore, 90));
  if (snapshot.k8s) {
    sources.push(sourceText("K8s", snapshot.k8s, 180));
    const unavailable = Object.keys(k8s?.unavailable ?? {}).filter((key) => !["nodes", "node_metrics"].includes(key));
    if (unavailable.length) sources.push("K8s unavailable: " + unavailable.join(", "));
  }
  byId("source-status").textContent = sources.join(" · ");
}

const tableViews = new Map();
const collator = new Intl.Collator("en", {numeric: true, sensitivity: "base"});

function sharePanel(title, entries, facet) {
  const card = element("section", null, "share-panel");
  const legend = element("div", null, "share-legend");
  const {ring, detail, slice} = errorRing(entries.length);
  detail.textContent = "matches";
  const counts = new Map();
  for (const entry of entries) {
    const key = facet.read(entry);
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  const colors = [...palette, "#1686bf", "#a86450", "#8291aa"];
  const ranked = [...counts].sort((a, b) => b[1] - a[1] || collator.compare(a[0], b[0]));
  for (const [index, [key, amount]] of ranked.entries()) {
    const color = colors[index % colors.length];
    const active = facet.select.value === key;
    const toggle = () => {
      facet.select.value = active ? "" : key;
      facet.select.onchange();
    };
    const arc = slice(amount, color, toggle);
    const button = trialButton("", toggle, "share-item");
    button.setAttribute("aria-pressed", String(active));
    button.style.setProperty("--swatch", color);
    const share = percent(amount * 100 / entries.length);
    button.append(element("span", key), element("b", number(amount)), element("span", share));
    button.title = key + " · " + number(amount) + " · " + share;
    const hint = document.createElementNS(arc.namespaceURI, "title");
    hint.textContent = button.title;
    arc.append(hint);
    for (const target of [arc, button]) {
      target.onpointerenter = target.onfocus = () => {
        button.classList.add("preview");
        arc.style.opacity = ".68";
      };
      target.onpointerleave = target.onblur = () => {
        button.classList.remove("preview");
        arc.style.opacity = "";
      };
    }
    legend.append(button);
  }
  card.append(element("h3", title), ring, legend);
  return card;
}

function table(headers, rows, empty, options = {}) {
  const id = headers.join("|");
  if (!tableViews.has(id)) tableViews.set(id, {filters: new Map(), column: -1, query: ""});
  const view = tableViews.get(id);
  if (!rows.length) return element("p", empty, "empty");
  const root = element("div", null, "data-view");
  const tools = element("div", null, "data-tools");
  const count = element("span", null, "result-count");
  count.setAttribute("role", "status");
  const node = element("table");
  const head = node.createTHead().insertRow();
  const body = node.createTBody();
  const message = element("p", "No matches. Change the filters or reset this table.", "empty");
  const entries = rows.map((row, i) => {
    const values = row.map(value => value instanceof Node ? value.textContent : String(value ?? ""));
    const keys = values.map((value, column) => {
      if (options.keys?.[column]) return options.keys[column](i);
      if (!value || value === "—") return null;
      if (/^[0-9,.]+%?$/.test(value)) return Number(value.replace(/[%,]/g, ""));
      return value;
    });
    return {row, values, keys, i, text: values.join(" ").toLowerCase()};
  });
  const inputs = [];
  const facets = (options.facets ?? []).map(spec => {
    const [label, column] = spec;
    const read = entry => typeof column === "function" ? column(entry.i) : entry.values[column];
    const select = element("select");
    select.setAttribute("aria-label", label);
    select.add(new Option("All " + label, ""));
    const values = new Set(entries.map(read).filter(Boolean));
    if (label === "users" && view.owner !== filters.owner) {
      view.filters.delete(label);
      view.owner = filters.owner;
    }
    if (view.filters.get(label)) values.add(view.filters.get(label));
    for (const value of [...values].sort(collator.compare)) select.add(new Option(value, value));
    select.value = view.filters.get(label) || "";
    select.onchange = () => {
      view.filters.set(label, select.value);
      paint();
    };
    inputs.push(select);
    tools.append(select);
    return {label, read, select};
  });
  const search = options.searchId ? byId(options.searchId) : element("input");
  if (!options.searchId) {
    search.type = "search";
    search.placeholder = options.placeholder || "Search table";
    search.setAttribute("aria-label", search.placeholder);
    search.value = view.query;
    tools.prepend(search);
  }
  search.oninput = () => {
    view.query = search.value;
    paint();
  };
  inputs.push(search);
  const shares = element("div", null, "share-grid");
  const shortcuts = [];
  for (const [label, test] of options.quick ?? []) {
    const button = trialButton(label, () => {
      view.quick = view.quick === label ? null : label;
      paint();
    }, "data-chip");
    shortcuts.push({label, test, button});
    tools.append(button);
  }
  const reset = trialButton("Reset", () => {
    view.filters.clear();
    view.column = -1;
    view.quick = null;
    view.query = "";
    for (const input of inputs) input.value = "";
    paint();
  }, "data-reset");
  tools.append(count, reset);
  for (const [column, label] of headers.entries()) {
    const cell = element("th");
    cell.scope = "col";
    cell.append(trialButton(label, () => {
      view.desc = view.column === column ? !view.desc : entries.some(e => typeof e.keys[column] === "number");
      view.column = column;
      paint();
    }, "sort-column"));
    head.append(cell);
  }
  function paint() {
    const terms = search.value.toLowerCase().trim().split(/\s+/);
    let matches = entries.filter(e => terms.every(term => e.text.includes(term)) &&
      facets.every(({read, select}) => !select.value || select.value === read(e)));
    for (const {label, test, button} of shortcuts) {
      button.setAttribute("aria-pressed", String(view.quick === label));
      button.textContent = label + " · " + matches.filter(e => test(e.i)).length;
    }
    const quick = shortcuts.find(item => item.label === view.quick);
    if (quick) matches = matches.filter(e => quick.test(e.i));
    if (options.shares) {
      shares.hidden = !matches.length;
      shares.replaceChildren(...options.shares.map(([label, title]) =>
        sharePanel(title, matches, facets.find(f => f.label === label))));
    }
    const col = view.column;
    for (const [i, cell] of [...head.cells].entries()) {
      cell.setAttribute("aria-sort", i !== col ? "none" : view.desc ? "descending" : "ascending");
    }
    if (col >= 0) matches.sort((a, b) => {
      const x = a.keys[col], y = b.keys[col];
      if (x == null || y == null) return Number(x == null) - Number(y == null);
      const delta = typeof x === "number" && typeof y === "number" ? x - y : collator.compare(x, y);
      return view.desc ? -delta : delta;
    });
    count.textContent = number(matches.length) + " / " + number(rows.length);
    message.hidden = matches.length > 0;
    body.replaceChildren();
    for (const entry of matches) {
      if (!entry.tr) {
        entry.tr = document.createElement("tr");
        for (const value of entry.row) {
          const cell = entry.tr.insertCell();
          if (value instanceof Node) cell.append(value);
          else cell.title = cell.textContent = value ?? "—";
        }
      }
      body.append(entry.tr);
    }
  }
  root.append(tools, ...(options.shares ? [shares] : []), node, message);
  paint();
  const previous = view.root?.closest(".build-table, .table-wrap, .trial-queue");
  if (previous) {
    const {scrollTop, scrollLeft} = previous;
    queueMicrotask(() => root.closest(".build-table, .table-wrap, .trial-queue")?.scrollTo(scrollLeft, scrollTop));
  }
  const focused = document.activeElement;
  if (view.root?.contains(focused)) {
    const index = view.controls.indexOf(focused);
    const start = focused.selectionStart, end = focused.selectionEnd;
    queueMicrotask(() => {
      if (!root.isConnected || index < 0) return;
      controls[index].focus({preventScroll: true});
      if (start != null) controls[index].setSelectionRange(start, end);
    });
  }
  const controls = [...tools.children, ...head.querySelectorAll("button")];
  Object.assign(view, {root, controls});
  return root;
}

function renderTables() {
  const queue = snapshot.queue?.data;
  byId("live").hidden = byId("runtime-distribution").hidden = Boolean(filters.owner);
  renderRuntimeDistribution(queue);
  const rows = (queue?.active ?? []).filter(row => !filters.owner || row.owner === filters.owner);
  byId("active").replaceChildren(table(["Owner", "Task", "Run", "Type", "Model", "Backend", "Progress", "Started"],
    rows.map((row) => [ownerLink(row.owner), row.task_id, trialLink(row, row.run_id), workloadLabel(row.workload), row.model, row.backend,
      row.state === "cancelling" ? "Cancelling" :
        row.retrying_trial ? "Retry trial " + row.retrying_trial :
        row.trial_index ? row.trial_index + " / " + row.trial_total :
        row.stages?.length ? row.stages.join(", ") + (row.attempt > 1 ? " · attempt " + row.attempt : "") : row.state,
      timestamp(row.started_at)]),
    queue ? "No matching running tasks." : "Queue sample unavailable.", {
      searchId: "search", shares: [["users", "Running sample by user"], ["types", "Running sample by workload"]],
      facets: [["users", 0], ["types", 3], ["models", 4], ["backends", 5], ["states", i => rows[i].state]],
      quick: [["Retries", i => rows[i].retrying_trial || rows[i].attempt > 1]],
      keys: {7: i => rows[i].started_at},
    }));
  const active = queue?.trial_counts.filter(row => row.state === "running" && (!filters.owner || filters.owner === row.owner)).reduce((sum, row) => sum + row.count, 0);
  byId("active-status").textContent = queue ? "Sample contains " + rows.length + " of " + active + " running tasks. Details cover the first " + queue.active_limit + " across all users." : "";
}

function renderRuntimeDistribution(queue) {
  const panel = element("section", null, "panel runtime-distribution");
  panel.append(element("h3", "Running trial runtime"));
  const labels = [
    ["under_15m", "< 15 min"], ["15m_30m", "15–30 min"], ["30m_1h", "30–60 min"],
    ["1h_2h", "1–2 h"], ["2h_4h", "2–4 h"], ["4h_8h", "4–8 h"], ["over_8h", "> 8 h"],
  ];
  const rows = queue?.runtime_distribution;
  if (!Array.isArray(rows)) {
    panel.append(element("p", "Runtime distribution unavailable.", "empty"));
    byId("runtime-distribution").replaceChildren(panel);
    return;
  }
  const values = labels.map(([key, label]) => {
    const counts = workloads.map(([workload]) =>
      rows.find(row => row.workload === workload && row.bucket === key)?.count ?? 0);
    return {label, counts, total: counts.reduce((sum, count) => sum + count, 0)};
  });
  const total = values.reduce((sum, row) => sum + row.total, 0);
  panel.append(element("p", number(total) + " running trials · Age since claim", "metadata"));
  const graph = element("div", null, "runtime-chart");
  graph.setAttribute("role", "img");
  graph.setAttribute("aria-label", "Running trial runtime distribution: " + values.map(row =>
    [row.label, ...workloads.map(([, label], i) => label + " " + row.counts[i])].join(" · ")).join(", "));
  const maximum = Math.max(1, ...values.map(row => row.total));
  for (const row of values) {
    const item = element("div", null, "runtime-column");
    item.append(element("strong", number(row.total), "runtime-count"));
    const track = element("div", null, "runtime-track");
    workloads.forEach(([key], index) => {
      const fill = element("span", null, "runtime-fill " + key);
      fill.style.height = (100 * row.counts[index] / maximum) + "%";
      track.append(fill);
    });
    item.append(track, element("span", row.label, "runtime-label"));
    item.title = [row.label, ...workloads.map(([, label], i) => label + " " + row.counts[i])].join(" · ");
    graph.append(item);
  }
  const legend = element("div", null, "legend");
  legend.append(...workloads.map(([, label, color]) => element("span", label, color)));
  panel.append(graph, legend);
  byId("runtime-distribution").replaceChildren(panel);
}

let refreshing = false;
async function refreshSnapshot(force) {
  if (document.hidden || refreshing) return;
  refreshing = true;
  try {
    const response = await fetch("api/snapshot", {signal: AbortSignal.timeout(5000), cache: force ? "reload" : "default"});
    if (!response.ok) throw new Error("Snapshot unavailable");
    snapshot = await response.json();
    renderLive();
    renderTables();
    byId("connection").textContent = snapshot.queue?.sampled_at ?
      (snapshot.queue.error || Date.now() / 1000 - snapshot.queue.sampled_at > 60 ? "Queue data stale" : "Connected") : "Waiting for queue sample";
  } catch {
    byId("connection").textContent = "Disconnected";
  } finally {
    byId("connection").classList.toggle("online", byId("connection").textContent === "Connected");
    refreshing = false;
  }
}

const refreshInterval = 10 * 60_000;
let lastRefresh = -Infinity;
let refreshTask;
let refreshTimer;

async function refresh(force = false) {
  if (document.hidden) return;
  const remaining = refreshInterval - (performance.now() - lastRefresh);
  if (!force && remaining > 0) {
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(() => refresh(), remaining);
    return;
  }
  if (refreshTask) {
    if (!force) return;
    await refreshTask;
  }
  lastRefresh = performance.now();
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(() => refresh(), refreshInterval);
  const button = byId("refresh-now");
  button.disabled = true;
  button.textContent = "Refreshing…";
  refreshTask = Promise.allSettled([refreshSnapshot(force), refreshTrends(force), refreshTrials(), loadResults(force)]);
  await refreshTask;
  refreshTask = null;
  button.disabled = false;
  button.textContent = "Refresh now";
}


document.addEventListener("visibilitychange", () => {
  refreshSnapshot();
  refresh();
});
byId("refresh-now").addEventListener("click", () => refresh(true));
setInterval(() => refreshSnapshot(), 30_000);

function navigate() {
  const pages = [...document.querySelectorAll("[data-title]")];
  const current = pages.find(page => "#" + page.id === location.hash.split("?")[0]) ?? pages[0];
  for (const page of pages) page.hidden = page !== current || (!["builds", "resources"].includes(page.id) && isHistorical(page) && !trendData);
  for (const link of document.querySelectorAll("nav a")) {
    if (link.closest(".result-nav")) continue;
    if (link.hash === "#" + current.id) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  byId("ack-history").hidden = !trendData || trendData.ack_series === undefined;
  byId("resource-charts").hidden = byId("resource-note").hidden = !trendData;
  byId("page-title").textContent = current.dataset.title;
  byId("owner-picker").hidden = ["resources", "deployment", "results"].includes(current.id);
  byId("workload").parentNode.hidden = current.id === "resources";
  byId("filters").hidden = byId("scope").hidden = !isHistorical(current);
}
window.addEventListener("hashchange", () => { navigate(); loadResults(); window.scrollTo(0, 0); });
for (const picker of document.querySelectorAll("[data-charts]")) {
  const grid = byId(picker.dataset.charts);
  const apply = () => {
    for (const [index, chart] of [...grid.children].entries()) {
      chart.hidden = Boolean(picker.value) && !picker.value.split(",").includes(String(index));
    }
    grid.classList.toggle("one-chart", picker.value.length === 1);
  };
  picker.onchange = apply;
  new MutationObserver(apply).observe(grid, {childList: true});
}
bindFilters();
bindResultFilters();
navigate();
refresh();
