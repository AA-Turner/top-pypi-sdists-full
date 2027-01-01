"use strict";

function ownerLink(owner) {
  return owner ? trialButton(owner, () => chooseOwner(owner), "table-link") : "—";
}

function chooseOwner(owner, page = "users") {
  filters.owner = owner;
  selection = trendData = null;
  detailRequest?.abort();
  byId("search").value = "";
  byId("user-search").value = "";
  byId("owner").value = owner;
  if (owner) location.hash = page;
  window.scrollTo(0, 0);
  if (snapshot.queue) {
    renderLive();
    renderTables();
  }
  refreshTrends(true);
}

function ownerRows() {
  const users = new Map();
  function get(name) {
    if (!users.has(name)) users.set(name, {name, running: 0, queued: 0, builds: 0, finished: 0,
      errors: 0, platform: 0, cancelled: 0, latest: null, oldest: null});
    return users.get(name);
  }
  if (filters.owner) get(filters.owner);
  for (const row of trendData?.owners ?? []) {
    if (!row.owner) continue;
    const user = get(row.owner);
    if (filters.workload && filters.workload !== row.workload) continue;
    for (const key of ["finished", "errors", "platform", "cancelled"]) user[key] += row[key] ?? 0;
    user.latest = Math.max(user.latest, row.latest);
  }
  for (const row of snapshot.queue?.data?.trial_counts ?? []) get(row.owner)[row.state] += row.count;
  for (const row of snapshot.queue?.data?.runs ?? []) {
    const user = get(row.owner);
    if (row.waiting_since && (!user.oldest || user.oldest > row.waiting_since)) user.oldest = row.waiting_since;
  }
  for (const row of snapshot.builds?.data?.rows ?? []) if (row.owner) get(row.owner).builds++;
  return [...users.values()].sort((a, b) => b.platform - a.platform || b.queued - a.queued || b.errors - a.errors);
}

function renderOwners() {
  const users = ownerRows();
  const names = users.map(row => row.name).sort();
  const picker = byId("owner");
  if (JSON.stringify(names) !== picker.dataset.names) {
    picker.replaceChildren(new Option("All users", ""), ...names.map(name => new Option(name, name)));
    picker.dataset.names = JSON.stringify(names);
    picker.value = filters.owner;
  }
  const owner = filters.owner;
  byId("reset-owner").hidden = !owner;
  byId("owner-focus").hidden = !owner;
  const queue = snapshot.queue?.data;
  const ago = stamp => stamp ? age(Date.now() / 1000 - stamp) : "—";
  const live = value => queue ? number(value) : "—";
  const builds = value => snapshot.builds?.data ? number(value) : "—";
  const rows = users;
  byId("user-list").replaceChildren(table(
    ["User", "Running", "Queued", "Oldest wait", "Images", "Finished", "Errors", "Platform", "Error rate", "Last finish"],
    rows.map(user => [ownerLink(user.name), live(user.running), live(user.queued), ago(user.oldest), builds(user.builds),
      number(user.finished), errorButton(user, "all"), errorButton(user, "cosmosforge"),
      percent(rate(user.errors, user.finished - user.cancelled)), timestamp(user.latest)]), "No matching users.", {
      searchId: "user-search",
      quick: [["Queued", i => rows[i].queued], ["Building", i => rows[i].builds],
        ["Errors", i => rows[i].errors], ["Platform errors", i => rows[i].platform]],
      keys: {3: i => rows[i].oldest ? -rows[i].oldest : null, 9: i => rows[i].latest},
    }));
  if (!owner) return;
  const user = users.find(row => row.name === owner);
  byId("focus-title").textContent = owner;
  byId("owner-results").href = "#results?tab=accounts&owner=" + encodeURIComponent(owner);
  byId("focus-totals").replaceChildren(
    card("Live jobs", live(user.running), live(user.queued) + " queued · Oldest " + ago(user.oldest)),
    card("Live images", builds(user.builds), "All active preparations"),
    card("Execution errors", number(user.errors), number(user.platform) + " platform · " + number(user.finished) + " finished"),
    card("Error rate", percent(rate(user.errors, user.finished - user.cancelled)), "Excludes cancellations"),
  );
  byId("focus-totals").children[2].append(trialButton("Inspect errors →", () => investigate(owner, "all"), "table-link"));
  const runs = queue?.runs?.filter(row => row.owner === owner);
  byId("owner-runs").replaceChildren(table(["Active run", "Type", "Running", "Queued", "Oldest wait", "Longest running"],
    (runs ?? []).map(row => [trialLink(row, row.run_id), workloadLabel(row.workload), number(row.running), number(row.queued),
      ago(row.waiting_since), ago(row.running_since)]), runs ? "No active runs in this sample." : "Waiting for live runs.", {
      facets: [["types", 1]], keys: {4: i => runs[i].waiting_since ? -runs[i].waiting_since : null,
        5: i => runs[i].running_since ? -runs[i].running_since : null},
    }));
  if (queue?.runs_truncated) byId("owner-runs").append(element("p", "Limited to the first 1,000 live runs across users.", "metadata"));
}

function setOrigin(origin) {
  filters.origin = origin;
  for (const item of byId("origins").children) item.setAttribute("aria-pressed", String(item.dataset.origin === origin));
}

function accountErrors() {
  const accounts = new Map();
  const matches = row => !filters.workload || row.workload === filters.workload;
  for (const row of trendData.owners.filter(matches)) {
    if (!accounts.has(row.owner)) accounts.set(row.owner, {
      owner: row.owner, eligible: 0, runs: 0, errors: 0, categories: new Map(),
    });
    const item = accounts.get(row.owner);
    item.eligible += row.finished - row.cancelled;
    item.runs += row.user_runs;
  }
  for (const row of trendData.user_errors.filter(matches)) {
    const item = accounts.get(row.owner);
    item.errors += row.count;
    item.categories.set(row.error, (item.categories.get(row.error) ?? 0) + row.count);
  }
  return [...accounts.values()].filter(item => item.errors).sort((a, b) => b.errors - a.errors);
}

function errorRing(total) {
  const ring = element("div", null, "account-ring");
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 200 200");
  svg.setAttribute("aria-hidden", "true");
  const label = element("b", number(total));
  const detail = element("span", "errors", "muted");
  ring.append(svg, label, detail);
  let offset = 0;
  function slice(count, color, open) {
    const arc = document.createElementNS(svg.namespaceURI, "circle");
    const length = 100 * count / total;
    for (const [key, value] of Object.entries({cx: 100, cy: 100, r: 82, pathLength: 100, stroke: color,
      "stroke-dasharray": length + " 100", "stroke-dashoffset": -offset, transform: "rotate(-90 100 100)"})) {
      arc.setAttribute(key, value);
    }
    offset += length;
    if (open) arc.onclick = open;
    svg.append(arc);
    return arc;
  }
  return {ring, label, detail, slice};
}

function renderAccountErrors() {
  const ranked = accountErrors();
  const total = ranked.reduce((n, item) => n + item.errors, 0);
  const colors = [...palette.slice(0, 5), "#1686bf", "#a86450", "#8291aa"];
  byId("origin-accounts").hidden = filters.origin !== "user";
  for (const panel of [byId("user-accounts"), byId("origin-accounts")]) {
    if (panel.hidden) continue;
    panel.replaceChildren(element("h2", "User-side errors by account"),
      element("p", ["All accounts", workloadLabel(filters.workload) || "All workloads", interval(trendData),
        "Select an account to see error types and Run IDs"].join(" · "), "metadata"));
    if (!total) {
      panel.append(element("p", "No user-side errors recorded in this window.", "empty"));
      continue;
    }
    const layout = element("div", null, "account-layout");
    const {ring, label, detail, slice} = errorRing(total);
    const scroll = element("div", null, "table-wrap");
    const arcs = [];
    const rows = ranked.map((item, index) => {
      const name = item.owner || "Unattributed";
      const share = percent(rate(item.errors, total));
      const color = colors[Math.min(index, colors.length - 1)];
      const open = () => investigate(item.owner, "user");
      const link = item.owner ? trialButton(name, open, "table-link") : element("span", name);
      link.style.setProperty("--swatch", color);
      const arc = slice(item.errors, color, item.owner ? open : null);
      arcs.push(arc);
      const highlight = active => {
        label.textContent = active ? share : number(total);
        detail.textContent = active ? name : "errors";
        arcs.forEach((other, i) => other.classList.toggle("dim", active && i !== index));
        scroll.querySelectorAll("tbody tr").forEach((row, i) => row.classList.toggle("highlight", active && i === index));
      };
      for (const node of [link, arc]) {
        node.onpointerenter = node.onfocus = () => highlight(true);
        node.onpointerleave = node.onblur = () => highlight(false);
      }
      const [category, count] = [...item.categories].sort((a, b) => b[1] - a[1])[0];
      return [link, item.owner ? trialButton(number(item.errors), open, "table-link") : number(item.errors), share, number(item.runs), number(item.eligible),
        percent(rate(item.errors, item.eligible)), category + " · " + number(count)];
    });
    scroll.append(table(["Account", "Errors", "Share", "Runs", "Eligible jobs", "Account rate", "Top category"], rows));
    layout.append(ring, scroll);
    panel.append(layout, element("p", "Share uses all user-side errors. Account rate uses that account’s finished jobs excluding cancellations." +
      (rows.length > colors.length ? " Accounts from rank 8 share gray." : ""), "metadata"));
  }
}

function errorButton(user, origin) {
  const count = origin === "all" ? user.errors : user.platform;
  return count ? trialButton(number(count), () => investigate(user.name, origin), "table-link") : "0";
}

let errorCase, caseRequest;
const caseDialog = document.getElementById("investigate");

function investigate(owner, origin) {
  const {since, until} = trendData;
  errorCase = {owner, origin, since, until, workload: filters.workload, search: "", category: "", offset: 0};
  byId("case-query").value = "";
  byId("case-title").textContent = owner + " · Execution errors";
  byId("case-range").textContent = interval(errorCase) + " UTC+8 · " + (workloadLabel(filters.workload) || "All workloads");
  byId("case-origins").replaceChildren(...Object.entries(origins).map(([key, label]) => {
    const btn = trialButton(label, () => loadCase({origin: key, category: ""}));
    btn.dataset.source = key;
    return btn;
  }));
  byId("case-profile").onclick = () => {
    caseDialog.close();
    chooseOwner(owner);
  };
  byId("case-layout").hidden = true;
  caseDialog.showModal();
  loadCase();
}

caseDialog.addEventListener("close", () => {
  caseRequest?.abort();
  caseRequest = null;
});
document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("case-query");
  document.getElementById("case-search").onsubmit = event => {
    event.preventDefault();
    loadCase({search: input.value.trim()});
  };
  input.addEventListener("search", () => { if (!input.value && errorCase.search) loadCase({search: ""}); });
});

function renderCaseChart(categories, selected) {
  const chart = byId("case-chart");
  const list = byId("case-categories");
  const total = categories.reduce((n, item) => n + item.count, 0);
  const all = trialButton("", () => loadCase({category: ""}));
  all.setAttribute("aria-pressed", String(!selected));
  all.append(element("span", "All categories"), element("b", number(total)));
  list.replaceChildren(all);
  chart.replaceChildren();
  if (!total) return;

  const {ring, label, detail, slice} = errorRing(total);
  const caption = element("p", null, "case-caption");
  chart.append(ring, caption);
  const choices = categories.map((item, index) => {
    const color = palette[index] ?? "hsl(" + (index * 137.51 % 360) + " 58% 44%)";
    const select = () => loadCase({category: selected === item.error ? "" : item.error});
    const share = percent(rate(item.count, total));
    const arc = slice(item.count, color, select);
    const btn = trialButton("", select);
    btn.style.setProperty("--swatch", color);
    btn.setAttribute("aria-pressed", String(item.error === selected));
    btn.append(element("span", item.error), element("b", number(item.count)),
      element("small", number(item.runs) + (item.runs === 1 ? " run · " : " runs · ") +
        share + " · " + timestamp(item.latest)));
    list.append(btn);
    return {arc, btn, item, share};
  });
  const active = choices.find(choice => choice.item.error === selected);
  function show(choice) {
    label.textContent = choice ? choice.share : number(total);
    detail.textContent = choice ? number(choice.item.count) + " / " + number(total) : total === 1 ? "error" : "errors";
    caption.textContent = choice ? choice.item.error : "Select a slice to filter jobs";
    for (const row of choices) {
      row.arc.classList.toggle("dim", Boolean(choice && row !== choice));
      row.btn.classList.toggle("preview", row === choice);
    }
  }
  for (const choice of choices) {
    for (const node of [choice.arc, choice.btn]) {
      node.onpointerenter = node.onfocus = () => show(choice);
      node.onpointerleave = node.onblur = () => show(active);
    }
  }
  show(active);
  list.scrollTop = 0;
  if (active) requestAnimationFrame(() => {
    list.scrollTop = Math.max(0, active.btn.offsetTop - list.clientHeight / 2);
  });
}

async function loadCase(update = {}) {
  Object.assign(errorCase, {offset: 0}, update);
  const {owner, origin, since, until, workload, category, search, offset} = errorCase;
  caseRequest?.abort();
  const request = caseRequest = new AbortController();
  const params = new URLSearchParams({view: "account-errors", owner, since, until, offset});
  for (const [key, value] of Object.entries({workload, category, search, origin: origin === "all" ? "" : origin})) {
    if (value) params.set(key, value);
  }
  for (const btn of byId("case-origins").children) btn.setAttribute("aria-pressed", String(btn.dataset.source === origin));
  const status = byId("case-status");
  status.replaceChildren();
  byId("case-busy").hidden = false;
  byId("case-layout").setAttribute("inert", "");
  try {
    const data = await fetchHistory(params, request, true);
    if (caseRequest !== request) return;
    renderCaseChart(data.categories, category);
    const summary = byId("case-summary");
    summary.replaceChildren(element("h3", category || "All categories"),
      element("p", number(data.count) + (data.count === 1 ? " error · " : " errors · ") + number(data.runs) + (data.runs === 1 ? " distinct run" : " distinct runs") +
        (data.latest ? " · Latest " + timestamp(data.latest) : ""), "metadata"));
    if (category) summary.append(trialButton("Clear category", () => loadCase({category: ""}), "table-link"));
    const jobs = byId("case-jobs");
    jobs.replaceChildren(...data.rows.map(caseJob));
    jobs.scrollTop = 0;
    if (!data.rows.length) jobs.append(element("p", "No matching errors. Clear the search or choose another category.", "empty"));
    const pager = byId("case-pager");
    pager.replaceChildren();
    if (offset > 0) pager.append(trialButton("Previous", () => loadCase({offset: Math.max(0, offset - 25)})));
    if (data.rows.length) pager.append(element("span", number(offset + 1) + "–" + number(offset + data.rows.length) +
      " of " + number(data.count), "muted"));
    if (data.next != null) pager.append(trialButton("Next", () => loadCase({offset: data.next})));
  } catch {
    if (caseRequest !== request) return;
    status.replaceChildren(element("span", "Could not load error details. "),
      trialButton("Retry", () => loadCase({offset})));
    byId("case-layout").hidden = true;
    return;
  } finally {
    if (caseRequest === request) {
      byId("case-busy").hidden = true;
      byId("case-layout").removeAttribute("inert");
    }
  }
  byId("case-layout").hidden = false;
}

function caseJob(row) {
  const job = element("article", null, "case-job");
  const line = element("div", null, "section-head");
  const links = element("div", null, "controls");
  if (row.run_id) {
    const copy = trialButton("Copy ID", async () => {
      try {
        await navigator.clipboard.writeText(row.run_id);
        copy.textContent = "Copied";
      } catch {
        const range = document.createRange();
        range.selectNodeContents(links.firstChild);
        window.getSelection().removeAllRanges();
        window.getSelection().addRange(range);
        copy.textContent = "ID selected";
      }
    });
    links.append(trialLink({run_id: row.run_id}, row.run_id), copy,
      trialButton("View job →", () => openTrials(row.run_id, row.job), "table-link"));
  } else links.append(element("span", "Run ID unavailable"));
  line.append(links, element("time", timestamp(row.stamp), "muted"));
  job.append(line, element("strong", row.error), element("div", row.task_id, "case-task"),
    element("p", [origins[row.error_origin], workloadLabel(row.workload), row.model, row.backend].filter(Boolean).join(" · "), "muted"));
  return job;
}
