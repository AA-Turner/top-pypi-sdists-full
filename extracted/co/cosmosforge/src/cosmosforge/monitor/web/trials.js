const trialDialog = document.getElementById("trial-dialog");
let trialLocation;
let trialRequest;

function trialButton(label, action, className) {
  const button = element("button", label, className);
  button.type = "button";
  button.addEventListener("click", action);
  return button;
}

function trialLink(row, label) {
  return trialButton(label, () => openTrials(row.run_id, row.job), "table-link");
}

function openTrials(run, job, trial) {
  trialLocation = {run, job, trial, offset: 0, jobCursors: [""]};
  if (!trialDialog.open) trialDialog.showModal();
  loadTrials();
}

function openTrial(row) {
  trialLocation = {...trialLocation, trial: row.id, offset: 0, selected: row};
  loadTrials();
}

function trialPager(offset, next, size) {
  const controls = element("div", null, "controls trial-pager");
  const go = (value) => {
    trialLocation.offset = value;
    loadTrials();
  };
  if (offset) controls.append(trialButton("Previous", () => go(Math.max(0, offset - size))));
  if (next != null) controls.append(trialButton("Next", () => go(next)));
  return controls;
}

function renderTbsBatch(content, stats) {
  const box = element("section", null, "tbs-batch");
  box.append(element("h3", "Scientific review · " + stats.analyzed + " / " + stats.total));
  const progress = element("progress");
  progress.max = stats.total;
  progress.value = stats.analyzed;
  progress.setAttribute("aria-label", "Reports available");
  box.append(progress);
  const counts = values => Object.entries(values).map(([name, count]) =>
    name.replaceAll("_", " ") + " " + count).join(" · ");
  box.append(element("p", counts(stats.verdicts)), element("p", counts(stats.categories), "metadata"),
    element("p", "Full traces " + (stats.traces.complete || 0) + " / " + stats.analyzed +
      " · " + stats.trials + " trials · " + stats.events + " events"));
  for (const [name, rows] of [["Ability levels", stats.abilities], ["Risk evidence", stats.risks]]) {
    if (Object.keys(rows).length) box.append(trialText(name + " · task counts",
      Object.entries(rows).sort().map(([axis, values]) => axis + "   " + counts(values)).join("\n"), true));
  }
  content.append(box);
}

function renderRunJobs(content, data) {
  if (data.trace_audit_summary) {
    const s = data.trace_audit_summary;
    const counts = obj => Object.entries(obj).map(([k, v]) => k + " " + v).join(" · ");
    const rate = n => n == null ? "—" : (100 * n).toFixed(1) + "%";
    const progress = element("progress");
    progress.max = s.total;
    progress.value = s.audited + (s.verdicts.skipped || 0);
    progress.setAttribute("aria-label", "Trace audit reports available");
    content.append(element("h3", "Trace audit · " + progress.value + " / " + s.total), progress,
      element("p", counts(s.verdicts)), element("p", counts(s.primary), "metadata"),
      element("p", "Effective success " + rate(s.effective.success_rate) +
        " · Task defects " + rate(s.defect_rate) + " · Environment failures " + rate(s.environment_rate)));
  }
  if (data.tbs_summary) renderTbsBatch(content, data.tbs_summary);
  const list = element("div", null, "trial-list");
  for (const row of data.jobs) {
    const label = row.task_id + (row.index ? " · Trial " + row.index + " / " + row.total : "");
    const button = trialButton(label, () => {
      trialLocation = {...trialLocation, job: row.job, offset: 0};
      loadTrials();
    }, "trial-row");
    button.append(element("span", workloadLabel(row.workload) + " · " + row.state, "metadata"));
    list.append(button);
  }
  if (!data.jobs.length) list.append(element("p", "No queue records found for this run.", "empty"));
  content.append(list);
  const pages = element("div", null, "controls trial-pager");
  if (trialLocation.jobCursors.length > 1) pages.append(trialButton("Previous jobs", () => {
    trialLocation.jobCursors.pop();
    loadTrials();
  }));
  if (data.next) pages.append(trialButton("Next jobs", () => {
    trialLocation.jobCursors.push(data.next);
    loadTrials();
  }));
  content.append(pages);
}

function renderAnalysis(content, report) {
  const src = report.source;
  content.append(element("h3", "TBS · " + report.category + " · " + report.verdict, "trace-heading"),
    element("p", report.summary),
    element("p", [src.rollout_run_id, src.trace_status, src.trials.length + " trajectories",
      report.events.length + " observed events"].filter(Boolean).join(" · "), "metadata"));
  const axes = element("dl", null, "trial-facts");
  for (const [key, field] of Object.entries(report.abilities)) {
    const meter = element("meter");
    meter.min = 0;
    meter.max = 5;
    meter.value = field.value ?? 0;
    meter.title = field.evidence;
    const score = element("dd", field.value == null ? "Unknown" : field.value + "/5 ");
    if (field.value != null) score.append(meter);
    axes.append(element("dt", key), score);
  }
  content.append(axes, trialText("Scientific judgments", report.judgments),
    trialText("Recommendation", report.recommendation, true));
  for (const [risk, field] of Object.entries(report.risks)) {
    content.append(trialText(risk + " · priority " + (field.priority ?? "unknown"), field.evidence));
  }
  for (const event of report.events) {
    content.append(trialText("Trial " + event.trial + " · step " + event.step + " · " + event.kind, event.evidence));
  }
}

function renderJobTrials(content, data, offset) {
  if (data.trace_audit) {
    const a = data.trace_audit;
    content.append(element("h3", "Trace audit · " + a.verdict), element("p", a.summary),
      element("p", a.rollout_run_id, "metadata"));
    if (a.defect) content.append(trialText("Task defect", a.defect, true));
    for (const f of a.findings) {
      content.append(trialText("Trial " + f.trial + " · " + f.label +
        (f.primary ? " · primary" : " · secondary") + (f.step == null ? "" : " · step " + f.step),
        [f.gate, f.evidence].filter(Boolean).join("\n")));
    }
  }
  if (data.tbs) renderAnalysis(content, data.tbs);
  const job = data.job;
  byId("trial-context").textContent = job.run_id + " / " + job.task_id +
    (job.index ? " · Trial " + job.index + " / " + job.total : "");
  if (data.error) content.append(trialText("Job error", data.error, true));
  const list = element("div", null, "trial-list");
  for (const row of data.trials) {
    const button = trialButton(row.name, () => openTrial(row), "trial-row");
    button.append(element("span", [row.stage, row.harness, row.status].filter(Boolean).join(" · "), "metadata"));
    list.append(button);
  }
  if (!data.trials.length) list.append(element("p", "No Harbor trial artifacts retained for this job.", "empty"));
  content.append(list, trialPager(offset, data.next, 50));
}

function trialText(label, value, expanded = false) {
  const detail = element("details", null, "trial-text");
  detail.open = expanded;
  detail.append(element("summary", label), element("pre", value));
  return detail;
}

function renderTrialSummary(content, row) {
  const facts = element("dl", null, "trial-facts");
  for (const [label, value] of [
    ["Stage", row.stage], ["Harness", row.harness], ["Model", row.model], ["Status", row.status],
    ["Started", row.started ? timestamp(Date.parse(row.started) / 1000) : null],
    ["Finished", row.finished ? timestamp(Date.parse(row.finished) / 1000) : null],
    ["Reward", Object.entries(row.rewards ?? {}).map(([key, reward]) => key + " " + reward).join(" · ")],
  ]) {
    if (value) facts.append(element("dt", label), element("dd", value));
  }
  content.append(facts);
}

function renderTrialDetail(content, data, offset) {
  renderTrialSummary(content, data.trial);
  if (data.error || data.exception) content.append(trialText(data.exception || "Trial error", data.error, true));
  if (data.traceback) content.append(trialText("Exception traceback", data.traceback));
  if (data.log) content.append(trialText("Trial log excerpt", data.log));
  if (data.verifier_stderr) content.append(trialText("Verifier stderr excerpt", data.verifier_stderr));
  const trace = data.trace;
  content.append(element("h3", "Agent trace", "trace-heading"));
  if (!trace) {
    content.append(element("p", "No agent trace retained yet for this trial.", "empty"));
    return;
  }
  content.append(element("p", trace.format + (trace.partial ? " · Retained output excerpt" : " · " +
    trace.total + " steps"), "metadata"));
  if (trace.log) content.append(element("pre", trace.log, "trial-log"));
  if (!trace.steps) return;
  const timeline = element("ol", null, "trace-timeline");
  for (const [index, step] of trace.steps.entries()) {
    const item = element("li");
    const details = element("details", null, "trace-step");
    const summary = element("summary", "Step " + (step.id ?? offset + index + 1));
    summary.append(element("span", [step.source, step.model,
      step.timestamp && timestamp(Date.parse(step.timestamp) / 1000)].filter(Boolean).join(" · "), "metadata"));
    details.append(summary);
    for (const [label, value] of [
      ["Message", step.message], ["Reasoning", step.reasoning],
    ]) {
      if (value) details.append(trialText(label, value, label === "Message"));
    }
    for (const call of step.calls ?? []) {
      const tool = element("details", null, "trial-text");
      tool.append(element("summary", call.name || "Tool call"));
      if (call.arguments) tool.append(trialText("Arguments", call.arguments, true));
      if (call.output && call.output !== "[]") tool.append(trialText("Tool output", call.output, true));
      details.append(tool);
    }
    if (step.calls_omitted) details.append(element("p", step.calls_omitted + " more tool calls in the retained artifact.", "metadata"));
    if (step.observations) details.append(trialText("Observations", step.observations));
    if (step.metrics) details.append(trialText("Metrics", step.metrics));
    item.append(details);
    timeline.append(item);
  }
  content.append(timeline, trialPager(offset, trace.next, 20));
}

async function loadTrials() {
  trialRequest?.abort();
  const request = new AbortController();
  trialRequest = request;
  const {run, job, trial, jobCursors, offset, selected} = trialLocation;
  const content = byId("trial-content");
  byId("trial-title").textContent = selected?.name ?? (job ? "Harbor trials" : "Run jobs");
  byId("trial-context").textContent = run;
  byId("trial-back").hidden = !job;
  byId("trial-refresh").disabled = true;
  content.replaceChildren(element("p", "Loading…", "empty"));
  const params = new URLSearchParams({run, view: job ? "trials" : "run-jobs"});
  if (job) {
    params.set("job", job);
    params.set("offset", offset);
    if (trial) params.set("trial", trial);
  } else if (jobCursors.at(-1)) {
    params.set("after", jobCursors.at(-1));
  }
  try {
    const response = await fetch("api/snapshot?" + params, {
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(20_000)]),
      cache: "no-store",
    });
    if (request !== trialRequest) return;
    if (!response.headers.get("Content-Type")?.includes("application/json")) {
      throw new Error("Trial service returned an unexpected response (HTTP " + response.status + ").");
    }
    const data = await response.json();
    if (request !== trialRequest) return;
    content.replaceChildren();
    if (!response.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Trial details unavailable");
    } else if (trial) {
      byId("trial-title").textContent = data.trial.name;
      renderTrialDetail(content, data, offset);
    } else if (job) {
      renderJobTrials(content, data, offset);
    } else {
      renderRunJobs(content, data);
    }
  } catch (error) {
    if (request === trialRequest) content.replaceChildren(element("p",
      error.name === "TimeoutError" ? "Request timed out. Use Refresh to try again." : error.message, "empty"));
  } finally {
    if (request === trialRequest) byId("trial-refresh").disabled = false;
  }
}

function refreshTrials() {
  if (trialDialog.open) return loadTrials();
}

document.addEventListener("DOMContentLoaded", () => {
  if (location.hash.startsWith("#trials?")) {
    const params = new URLSearchParams(location.hash.slice("#trials?".length));
    const run = params.get("run");
    if (run) openTrials(run, params.get("job"), params.get("trial"));
  }
  byId("trial-search").addEventListener("submit", (event) => {
    event.preventDefault();
    const run = byId("trial-run").value.trim();
    if (run) openTrials(run);
  });
  byId("trial-refresh").addEventListener("click", refreshTrials);
  byId("trial-back").addEventListener("click", () => {
    if (trialLocation.trial) {
      delete trialLocation.trial;
      delete trialLocation.selected;
    } else {
      delete trialLocation.job;
    }
    trialLocation.offset = 0;
    loadTrials();
  });
  trialDialog.addEventListener("close", () => {
    trialRequest?.abort();
    trialRequest = null;
    byId("trial-content").replaceChildren();
  });
});
