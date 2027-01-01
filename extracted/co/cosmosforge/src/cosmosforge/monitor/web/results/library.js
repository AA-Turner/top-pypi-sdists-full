"use strict";

const resultDefaults = {days: "14", cohort: "dual", order: "latest", unit: "trial", mode: "pair"};
const resultFacets = ["owner", "folder", "domain", "field", "method", "model", "harness", "backend"];
const resultKinds = {
  mixed: "Mixed rewards", all_pass: "All full rewards", all_fail: "All zero rewards",
  nonbinary: "Nonbinary rewards", incomplete: "Incomplete evidence",
};
let resultRequest, resultKey, resultData;

function resultParams() {
  return new URLSearchParams(location.hash.split("?")[1] || "");
}

function resultHash(params) {
  return "#results" + (params.size ? "?" + params : "");
}

function resultUpdate(change) {
  const params = resultParams();
  for (const [key, value] of Object.entries(change)) {
    if (value !== null && value !== "" && value !== resultDefaults[key]) params.set(key, value);
    else params.delete(key);
  }
  const hash = resultHash(params);
  if (hash !== location.hash) location.hash = hash;
}

function resultEndpoint(params, csv = false) {
  const query = new URLSearchParams(params);
  if (!query.has("tab")) query.set("tab", "overview");
  query.set("view", csv ? "results-csv" : "results");
  return "api/snapshot?" + query;
}

function resultDrill(change) {
  resultUpdate({tab: "browse", offset: null, band: null, outcome: null, missing: null, ...change});
}

function resultView(name, scope) {
  for (const link of byId("results").querySelectorAll(".result-nav a")) {
    const tab = link.dataset.tab;
    const params = new URLSearchParams(scope);
    for (const key of ["offset", "band", "outcome", "tab"]) params.delete(key);
    if (tab) params.set("tab", tab);
    link.href = resultHash(params);
    byId("result-" + (tab || "overview")).hidden = tab !== name;
    if (tab === name) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
}

function syncResultForm(params, options = {}) {
  const fields = byId("result-filters").elements;
  for (const facet of resultFacets) {
    const selected = params.get(facet) || "";
    const entries = new Set(options[facet] || []);
    if (selected) entries.add(selected);
    fields[facet].replaceChildren(new Option("All " + resultGroup[facet].toLowerCase() + "s", ""), ...[...entries].map(v => new Option(v, v)));
    fields[facet].value = selected;
  }
  for (const name of ["search", "cohort", "days"]) fields[name].value = params.get(name) || resultDefaults[name] || "";
  byId("result-order").value = params.get("order") || resultDefaults.order;
  byId("result-chips").replaceChildren(...[...resultFacets, "search", "source", "missing", "band", "outcome"]
    .filter(key => params.has(key)).map(key => {
      const value = params.get(key);
      const label = key === "band" ? "Interval " + (Number(value) + 1) :
        key === "missing" ? "Unrecorded " + value :
        key === "source" ? (value === "supplier" ? "Data supplier batches" : "Account tasks") : value;
      const button = trialButton(label + " ×", () => resultUpdate({
        [key]: null, offset: null, ...(key === "band" ? {outcome: null} : {}),
      }), "result-chip");
      return button;
    }));

}

function resultRate(passed, assessed) {
  return assessed ? percent(passed * 100 / assessed) : "—";
}

function renderResultTotals(t, count) {
  const link = trialButton("Browse matches →", () => resultUpdate({tab: "browse", offset: null, band: null}), "table-link");
  const dual = card("Dual-pass versions", number(t.dual),
    resultRate(t.dual, t.evaluated) + " of versions with both gates evaluated");
  dual.append(link);
  byId("result-totals").replaceChildren(dual,
    card("Ladder PASS", number(t.ladder_pass), number(t.ladder_assessed) + " assessed versions"),
    card("Rollout gate PASS", number(t.rollout_pass), number(t.rollout_assessed) + " assessed versions"),
    card("Versions in selected population", number(count), number(t.versions) + " indexed versions in scope"));
}

function resultTask(row) {
  const detail = element("details", null, "result-task");
  const title = element("summary", row.task);
  detail.append(title, element("p", [row.folder, row.domain, row.field, row.method].filter(Boolean).join(" · ") ||
    "No domain or method recorded.", "metadata"));
  const resources = [row.cpus ? row.cpus + " CPUs" : "", row.memory_mb ? row.memory_mb + " MB memory" : ""].filter(Boolean);
  if (resources.length) detail.append(element("p", resources.join(" · "), "metadata"));
  return detail;
}

function reviewResult(review) {
  if (!review) return element("span", "No review", "metadata");
  const box = element("div", null, "result-gate");
  const verdict = review.passed === true ? "PASS" : review.passed === false ? "FAIL" : "Unassessed";
  box.append(trialButton(verdict, () => openTrials(review.run, review.job),
    "result-pill " + (review.passed ? "result-good" : review.passed === false ? "result-bad" : "")));
  const failures = Object.entries(review.failures).map(([tier, count]) => tier + " " + count);
  if (failures.length) box.append(element("small", failures.join(" · "), "metadata"));
  return box;
}

function rolloutResult(rollout) {
  if (!rollout) return element("span", "No rollout", "metadata");
  const box = element("div", null, "result-gate");
  box.append(trialButton(resultKinds[rollout.status], () => openTrials(rollout.run),
    "result-pill " + (rollout.status === "mixed" ? "result-good" : "")));
  const trials = element("div", null, "result-trial-marks");
  for (const trial of rollout.trials) {
    const state = trial.error ? "Execution error" : trial.reward === 1 ? "Full reward" :
      trial.reward === 0 ? "Zero reward" : trial.reward != null ? "Reward " + trial.reward : "Unscored";
    const button = trialButton(String(trial.index), () => openTrials(rollout.run, trial.job), "result-pill " +
      (trial.error || trial.reward === 0 ? "result-bad" : trial.reward === 1 ? "result-good" : ""));
    button.title = "Trial " + trial.index + " · " + state + " · " +
      (trial.has_trace ? "Trace recorded" : "No trace recorded");
    button.setAttribute("aria-label", button.title);
    trials.append(button);
  }
  box.append(trials, element("small", number(rollout.wins) + " full / " + number(rollout.graded) +
    " graded · " + number(rollout.n) + " planned" +
    (rollout.trial_count > rollout.trials.length ? " · " + (rollout.trial_count - rollout.trials.length) + " more in run" : ""), "metadata"));
  return box;
}

function renderResultBrowse(data, params) {
  const offset = Number(params.get("offset") || 0);
  const section = byId("result-browse-table");
  const description = element("p", number(data.matching) + " matching versions" +
    (params.has("band") ? " · Interval filter applied" : "") + " · Upload timestamps shown in Beijing time.", "metadata");
  if (params.has("band")) description.append(" ", trialButton("Clear band", () => resultUpdate({band: null, outcome: null, offset: null}), "table-link"));
  const wrap = element("div", null, "table-wrap");
  const grid = element("table");
  const head = grid.createTHead().insertRow();
  for (const label of ["Task and properties", "Account / upload", "Ladder", "Rollout", "Harness / model", "Mean / best / pass @N"]) {
    const th = element("th", label);
    th.scope = "col";
    head.append(th);
  }
  const body = grid.createTBody();
  for (const row of data.rows) {
    const run = row.rollout || {};
    const provenance = element("div", null);
    provenance.append(trialButton(row.owner, () => resultUpdate({owner: row.owner, offset: null}), "table-link"),
      element("small", timestamp(row.version), "metadata"));
    const tr = body.insertRow();
    for (const cell of [resultTask(row), provenance, reviewResult(row.review), rolloutResult(row.rollout),
      [run.harness, run.model, run.backend].filter(Boolean).join(" · ") || "—",
      run.mean == null ? "—" : [resultValue("mean", run.mean), number(run.best), run.pass ? "1" : "0"].join(" / ")]) {
      tr.insertCell().append(cell);
    }
  }
  wrap.append(grid);
  section.replaceChildren(description, data.rows.length ? wrap : element("p", "No task versions match the selected filters.", "empty"));
  const paging = byId("result-pagination");
  paging.replaceChildren(element("span", data.rows.length ?
    number(offset + 1) + "–" + number(offset + data.rows.length) + " of " + number(data.matching) : "", "metadata"));
  if (offset) paging.append(trialButton("Previous", () => resultUpdate({offset: Math.max(0, offset - 25) || null})));
  if (data.next != null) paging.append(trialButton("Next", () => resultUpdate({offset: data.next})));

}

function paintResults(data, params, name) {
  const status = byId("result-status");
  const tail = data.positions.tail;
  const backfill = data.positions.backfill;
  const covered = backfill == null ? 0 : Math.max(0, Math.min(100, Math.floor((Date.now() / 1000 - backfill) / (data.days * 86400) * 100)));
  status.textContent = "Indexed through " + timestamp(tail) + " Beijing time · " +
    (covered === 100 ? "Backfill complete" : "Backfill " + covered + "% by time") +
    (Date.now() / 1000 - tail > 180 ? " · Index catching up" : "");
  const progress = byId("result-loading");
  progress.max = 100;
  progress.value = covered;
  progress.hidden = covered === 100;
  byId("result-count").textContent = number(data.matching) + " matching versions";
  byId("result-export").disabled = !data.matching;
  if (!name) {
    renderResultTotals(data.totals, data.cohort_count);
    byId("result-categories").replaceChildren(...resultCategories(data.analysis, params));
    byId("result-overview-table").replaceChildren(resultAccounts(data.analysis));
  } else if (name === "browse") renderResultBrowse(data, params);
  else if (name === "traces") byId("result-traces").replaceChildren(...resultTraceReport(data.analysis, params));
  else if (name === "relation") byId("result-relation").replaceChildren(...resultRelationship(data.analysis, params));
  else if (name === "quality") byId("result-quality").replaceChildren(...resultQuality(data.analysis));
  else byId("result-accounts").replaceChildren(resultAccounts(data.analysis));

}

async function loadResults(force = false) {
  if (location.hash.split("?")[0] !== "#results") {
    resultRequest?.abort();
    resultKey = undefined;
    return;
  }
  const key = location.hash;
  if (!force && key === resultKey) return;
  resultKey = key;
  const params = resultParams();
  const name = ["browse", "traces", "quality", "relation", "accounts"].includes(params.get("tab")) ? params.get("tab") : "";
  resultView(name, params);
  byId("result-export").disabled = true;
  syncResultForm(params, resultData?.options);
  resultRequest?.abort();
  const request = new AbortController();
  resultRequest = request;
  const progress = byId("result-loading");
  const status = byId("result-status");
  progress.removeAttribute("value");
  progress.hidden = false;
  status.textContent = "Loading the result index…";
  const content = byId("result-" + (name || "overview"));
  content.setAttribute("aria-busy", "true");
  content.classList.add("result-awaiting");
  try {
    const response = await fetch(resultEndpoint(params), {signal: AbortSignal.any([request.signal, AbortSignal.timeout(13000)])});
    if (!response.ok) throw new Error(response.status === 503 ? "The results index is initializing or unavailable." : "Unable to load results.");
    const data = await response.json();
    if (request !== resultRequest || key !== location.hash) return;
    resultData = data;
    syncResultForm(params, data.options);
    paintResults(data, params, name);
    content.classList.remove("result-awaiting");
  } catch (error) {
    if (request === resultRequest && key === location.hash) {
      progress.hidden = true;
      status.textContent = error.name === "TimeoutError" ? "The results request timed out. Use Refresh now to retry." :
        error.message + " Use Refresh now to retry.";
    }
  } finally {
    content.removeAttribute("aria-busy");
  }
}

function bindResultFilters() {
  const form = byId("result-filters");
  const apply = () => resultUpdate({...Object.fromEntries(new FormData(form)), band: null, outcome: null, offset: null});
  let timer;
  form.onsubmit = event => { event.preventDefault(); clearTimeout(timer); apply(); };
  form.onchange = event => { if (event.target.tagName === "SELECT") apply(); };
  form.elements.search.oninput = () => {
    clearTimeout(timer);
    const hash = location.hash;
    timer = setTimeout(() => { if (location.hash === hash) apply(); }, 260);
  };
  byId("result-more").onclick = () => {
    const panel = byId("result-extra");
    panel.hidden = !panel.hidden;
    byId("result-more").setAttribute("aria-expanded", String(!panel.hidden));
  };
  byId("result-reset").onclick = () => {
    resultUpdate(Object.fromEntries([...resultFacets, "days", "cohort", "search", "offset", "band", "outcome", "missing", "source"].map(k => [k, null])));
  };
  byId("result-order").onchange = event => resultUpdate({order: event.target.value, offset: null});
  byId("result-export").onclick = async () => {
    const button = byId("result-export");
    button.disabled = true;
    button.textContent = "Exporting…";
    try {
      const response = await fetch(resultEndpoint(resultParams(), true), {signal: AbortSignal.timeout(15000)});
      if (!response.ok) throw new Error("CSV export failed");
      const url = URL.createObjectURL(await response.blob());
      const link = element("a");
      link.href = url;
      link.download = "cosmosforge-results.csv";
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      byId("result-status").textContent = "CSV export failed. Please retry.";
    } finally {
      button.textContent = "Export CSV";
      button.disabled = false;
    }
  };
}
