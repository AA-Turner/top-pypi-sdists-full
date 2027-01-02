"use strict";

const workloads = [
  ["review", "Review", "green", "#16acaa"],
  ["rollout", "Rollout", "blue", "#456bf2"],
  ["tbs-analyze", "TBS Analyze", "purple", "#9064df"],
  ["trace-audit", "Trace Audit", "audit", "#d97706"],
];
const modelAttempts = workloads.map(([name]) => name === "review" ? "rubrics" : name);
const supplierWorkload = ["supplier", "Supplier rollout", "", "#bb476c"];
const workloadLabel = key => workloads.find(([value]) => value === key)?.[1] ?? key;
const filters = {hours: 24, owner: "", workload: "", origin: "all"};
const origins = {all: "Total", user: "User-side", cosmosforge: "CosmosForge-side", unresolved: "Needs review"};
const palette = ["#456bf2", "#16acaa", "#9064df", "#ef9b39", "#ed6384", "#7c8da9", "#378344"];
const isHistorical = page => ["overview", "users", "trends", "resources", "builds"].includes(page.id);
const interval = ({since, until}) => timestamp(since) + " – " + timestamp(until);
const windowLabel = hours => hours >= 48 && hours % 24 === 0 ? hours / 24 + "d" : hours + "h";
const rate = (count, total) => total ? 100 * count / total : null;
let trendData, trendRequest, detailRequest, selection;
let supplierEnabled = false;

function aggregate(history, includeSupplier = false) {
  const {since, until, bucket_seconds: step, coverage_start, processed_through} = history;
  const bins = new Map();
  for (let stamp = Math.floor((since + 28800) / step) * step - 28800; stamp < until; stamp += step) {
    const start = Math.max(stamp, since), end = Math.min(stamp + step, until);
    const partial = coverage_start == null || processed_through == null || start < coverage_start || end > processed_through;
    bins.set(stamp, {stamp, since: start, until: end, partial, categories: new Map(), eligible: 0, failed: 0});
  }
  const models = new Map();
  const byWorkload = new Map(workloads.filter(([key]) => !filters.workload || filters.workload === key)
    .map(([key, label, , color]) => [key, {label, color}]));
  const usageWorkloads = includeSupplier ? [...workloads, supplierWorkload] : workloads;
  if (includeSupplier) byWorkload.set(supplierWorkload[0], {label: supplierWorkload[1], color: supplierWorkload[3]});
  const matches = row => !filters.workload || row.workload === filters.workload;
  for (const row of history.series) {
    const bin = bins.get(row.bucket);
    const isSupplier = row.usage_source === "supplier";
    if (!bin || !matches(row) || (isSupplier && !includeSupplier)) continue;
    const workload = isSupplier ? supplierWorkload[0] : row.workload;
    const add = (key, value) => {
      if (value != null) bin[key] = (bin[key] ?? 0) + value;
    };
    if (row.kind === "job") {
      add("eligible", row.count - row.cancelled);
      add("completed", row.count - row.cancelled - row.errors);
      for (const key of ["cancelled", "errors", "passed", "evaluated"]) add(key, row[key]);
    } else {
      add(row.kind, row.count);
      if (modelAttempts.includes(row.kind)) {
        add("trials", row.count);
        for (const key of ["priced", "observed", "output"]) add(key, row[key]);
        const cached = row.cached <= row.input ? row.cached : null;
        if (row.input != null) add("uncached", row.input - (cached ?? 0));
        add("cached", cached);
        add(workload + "Cost", row.cost);
        add(workload + "Priced", row.priced);
        add("cacheInput", row.cache_input);
        add("cacheHitsKnown", row.cache_hits);
        const name = row.model_name || "Unknown";
        if (!models.has(name)) models.set(name, {label: name, key: "modelSpend" + models.size});
        const model = models.get(name);
        for (const prefix of [workload, model.key]) {
          add(prefix + "Input", row.cache_input);
          add(prefix + "Hits", row.cache_hits);
        }
        add(model.key, row.cost);
        for (const group of [model, byWorkload.get(workload)]) {
          if (!group) continue;
          for (const key of ["input", "output", "count", "priced", "cost", "cache_input", "cache_hits"]) {
            if (row[key] != null) group[key] = (group[key] ?? 0) + row[key];
          }
        }
      }
    }
  }
  const totals = new Map();
  for (const row of history.error_origin_series) {
    const bin = bins.get(row.bucket);
    if (!bin || !matches(row) || (filters.origin !== "all" && filters.origin !== row.error_origin)) continue;
    bin.failed += row.count;
    for (const map of [totals, bin.categories]) map.set(row.error, (map.get(row.error) ?? 0) + row.count);
  }
  const entries = [...bins.values()];
  for (const bin of entries) bin.rate = rate(bin.failed, bin.eligible);
  const sum = key => entries.reduce((total, bin) => total + (bin[key] ?? 0), 0);
  const ordered = [...models.values()].sort((a, b) => (b.cost ?? -1) - (a.cost ?? -1));
  ordered.forEach((item, i) => { item.color = palette[i] ?? "hsl(" + (i * 137 % 360) + " 62% 45%)"; });
  for (const bin of entries) {
    for (const key of [...byWorkload.keys(), ...ordered.map(item => item.key)]) {
      bin[key + "Rate"] = rate(bin[key + "Hits"], bin[key + "Input"]);
    }
  }
  return {entries, sum, models: ordered, usageWorkloads, byWorkload: [...byWorkload.values()],
    ranked: [...totals].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))};
}

function usageChart(title, bins, layers, detail, format = numbers, ratio = false, stacked = false) {
  const panel = element("article", null, "panel usage-chart");
  const heading = element("div", null, "usage-heading");
  const scaleButton = element("button", "Full scale");
  scaleButton.type = "button";
  heading.append(element("h2", title));
  if (ratio) heading.append(scaleButton);
  const frame = element("div", null, "usage-frame");
  const graph = element("div", null, "usage-lines");
  const scale = element("div", null, "usage-scale");
  const axis = element("div", null, "usage-time");
  const legend = element("div", null, "usage-key");
  const tooltip = element("div", null, "usage-tooltip");
  tooltip.hidden = true;
  frame.append(scale, graph, axis);
  panel.append(heading, element("p", detail, "metadata"), frame, legend);
  const fmt = value => value == null ? "—" : ratio ? percent(value) : number(value, format);
  const short = name => name.replace(/^DeepSeek-V4\.1-Flash-/i, "Flash ")
    .replace(/^kimi-k3\.1-pro$/i, "Kimi K3.1 Pro").replace(/^deepseek-flash$/i, "Flash (alias)");
  const visible = new Set(layers.map(([key]) => key));
  const svgNode = tag => document.createElementNS("http://www.w3.org/2000/svg", tag);
  let full = false;
  const redraw = () => {
    const active = layers.filter(([key]) => visible.has(key));
    const values = bins.flatMap(bin => active.map(([key]) => bin[key]).filter(Number.isFinite));
    const totals = bins.map(bin => active.some(([key]) => Number.isFinite(bin[key]))
      ? active.reduce((sum, [key]) => sum + (bin[key] ?? 0), 0) : null);
    const max = Math.max(0, ...(stacked ? totals : values));
    const min = Math.min(100, ...values);
    const sorted = values.slice().sort((a, b) => a - b);
    const typical = sorted[Math.floor(sorted.length * .05)] ?? 0;
    const floor = ratio && !full && values.length ?
      Math.max(0, 100 - Math.max(8, Math.ceil((101 - typical) / 8) * 8)) : 0;
    const raw = Math.max(max, format === numbers ? 4 : .01) / 4;
    const power = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find(v => v * power >= raw) * power;
    const high = ratio ? 100 : 4 * step;
    const tick = v => ratio ? Math.round(v) + "%" :
      (format === currency ? "¥" : "") + number(v, compact);
    scaleButton.textContent = full ? "Zoom in" : min < floor ? "↓ " + values.filter(v => v < floor).length + " below · Full scale" : "Full scale";
    scaleButton.hidden = !full && floor === 0;
    scaleButton.setAttribute("aria-pressed", String(full));
    scale.replaceChildren();
    for (let i = 4; i >= 0; i--) scale.append(element("span", tick(floor + (high - floor) * i / 4)));
    const svg = svgNode("svg");
    svg.setAttribute("viewBox", "0 0 800 180");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    tooltip.hidden = true;
    graph.replaceChildren(svg);
    const count = bins.length;
    const x = i => (i + .5) * 100 / count;
    const y = v => 100 * (high - v) / (high - floor);
    if (!stacked) for (const [key, , color] of active) {
      let path = "", connected = false;
      bins.forEach((bin, i) => {
        const v = bin[key];
        if (v == null || v < floor) {
          if (v != null) {
            const flag = element("i", null, "usage-low");
            flag.style.left = x(i) + "%";
            flag.style.color = color;
            graph.append(flag);
          }
          connected = false;
          return;
        }
        path += (connected ? "L" : "M") + (x(i) * 8) + " " + (y(v) * 1.8) + " ";
        if ((!connected && bins[i + 1]?.[key] == null) || i === count - 1) {
          const point = element("i", null, "usage-point");
          point.style.cssText = "left:" + x(i) + "%;top:" + y(v) + "%;background:" + color;
          graph.append(point);
        }
        connected = true;
      });
      const line = svgNode("path");
      line.setAttribute("d", path);
      line.setAttribute("stroke", color);
      line.setAttribute("vector-effect", "non-scaling-stroke");
      svg.append(line);
    }
    const dismiss = () => { tooltip.hidden = true; };
    bins.forEach((bin, i) => {
      const hit = element("button", null, "usage-hit" + (bin.partial ? " partial" : ""));
      hit.type = "button";
      if (stacked) for (const [key, , color] of active) {
        if (!bin[key]) continue;
        const segment = element("span");
        segment.style.height = 100 * bin[key] / high + "%";
        segment.style.background = color;
        hit.append(segment);
      }
      const stamp = interval(bin) + (bin.partial ? " · Partial" : "");
      hit.setAttribute("aria-label", [stamp, ...active.map(([key, name]) => name + " " + fmt(bin[key]))].join(" · "));
      hit.onpointerenter = hit.onfocus = hit.onclick = () => {
        tooltip.replaceChildren(element("strong", stamp));
        for (const [key, name, color] of active) {
          const row = element("div");
          const label = element("span", short(name), "usage-label");
          label.style.setProperty("--swatch", color);
          row.append(label, element("b", fmt(bin[key])));
          tooltip.append(row);
        }
        if (stacked) {
          const row = element("div");
          row.append(element("span", "Total"), element("b", fmt(totals[i])));
          tooltip.append(row);
        }
        tooltip.style.left = i < count / 2 ? "auto" : "4px";
        tooltip.style.right = i < count / 2 ? "4px" : "auto";
        tooltip.hidden = false;
      };
      hit.onblur = hit.onpointerleave = dismiss;
      hit.onkeydown = e => { if (e.key === "Escape") dismiss(); };
      graph.append(hit);
    });
    if (!values.length) graph.append(element("span", "No recorded data", "usage-empty"));
    graph.append(tooltip);
  };
  scaleButton.onclick = () => { full = !full; redraw(); };
  const time = new Intl.DateTimeFormat("en-GB", bins.at(-1).until - bins[0].since > 86400 ?
    {timeZone: "Asia/Shanghai", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"} :
    {timeZone: "Asia/Shanghai", hour: "2-digit", minute: "2-digit"});
  for (const fraction of [0, .25, .5, .75, 1]) {
    const stamp = bins[0].since + (bins.at(-1).until - bins[0].since) * fraction;
    axis.append(element("span", time.format(stamp * 1000)));
  }
  for (const [key, name, color] of layers) {
    const chip = element("button", short(name), "usage-label");
    chip.type = "button";
    chip.title = name;
    chip.style.setProperty("--swatch", color);
    chip.setAttribute("aria-pressed", "true");
    chip.onclick = () => {
      if (visible.has(key)) {
        if (visible.size === 1) return;
        visible.delete(key);
      } else visible.add(key);
      chip.setAttribute("aria-pressed", String(visible.has(key)));
      redraw();
    };
    legend.append(chip);
  }
  redraw();
  return panel;
}

function usageBars(title, bins, layers, detail, format) {
  return usageChart(title, bins, layers, detail, format, false, true);
}

function usageBreakdown(groups, title, dimension = "Workload") {
  const panel = element("article", null, "panel usage-breakdown");
  panel.append(element("h2", title), element("p",
    "Cache hit rate uses input tokens with known cache counts. Spend includes priced attempts only.", "metadata"));
  const rows = groups.map(group => {
    const label = element("span", group.label, "usage-label");
    label.style.setProperty("--swatch", group.color);
    const hit = rate(group.cache_hits, group.cache_input);
    const meter = element("span", hit == null ? "—" : percent(hit), "usage-rate");
    if (hit != null) {
      meter.style.setProperty("--hit", hit + "%");
      meter.style.setProperty("--swatch", group.color);
      meter.title = number(group.cache_hits) + " / " + number(group.cache_input) + " input tokens";
    }
    return [label, number(group.input ?? null, compact), number(group.cache_hits ?? null, compact),
      meter, number(group.output ?? null, compact), number(group.priced ?? 0) + " / " + number(group.count ?? 0),
      number(group.priced ? group.cost : null, currency)];
  });
  panel.append(table([dimension, "Input", "Cache hits", "Hit rate", "Output", "Priced / attempts", "Est. spend"],
    rows, "No model attempts in this window"));
  return panel;
}

function bars(bins, layers, format = numbers, drill = false) {
  const block = element("div", null, "plot");
  const graph = element("div", null, "series");
  const values = bins.map(bin => layers.map(([key]) => bin[key] ?? 0));
  const totals = values.map(row => row.reduce((a, b) => a + b, 0));
  const peak = Math.max(...totals);
  const info = element("p", null, "chart-detail");
  const reset = () => {
    info.textContent = peak ? "Peak " + number(peak, format) + "  ·  " + interval(bins[totals.indexOf(peak)]) +
      (drill ? "  ·  Select a bar to inspect runs" : "") : "No recorded activity in this window";
  };
  reset();
  for (const [index, bin] of bins.entries()) {
    const bar = element("button", null, bin.partial ? "bar partial" : "bar");
    bar.dataset.bucket = bin.stamp;
    const labels = [interval(bin), number(totals[index], format)];
    layers.forEach(([, label, color], i) => {
      const value = values[index][i];
      if (!value) return;
      const segment = element("span");
      segment.style.background = color;
      segment.style.height = 100 * value / peak + "%";
      labels.push(label + " " + number(value, format));
      bar.append(segment);
    });
    if (bin.partial) labels.push("Partial coverage");
    const caption = labels.join(" · ");
    bar.setAttribute("aria-label", caption);
    bar.title = caption;
    bar.onpointerenter = bar.onfocus = () => { info.textContent = caption; };
    bar.onpointerleave = bar.onblur = reset;
    if (drill) bar.onclick = () => inspect({bucket: bin.stamp});
    graph.append(bar);
  }
  const axis = element("div", null, "axis");
  axis.append(element("span", timestamp(bins[0].since)), element("span", timestamp(bins.at(-1).until)));
  block.append(graph, axis);
  if (!drill) {
    const legend = element("div", null, "legend");
    for (const [, label, color] of layers) {
      const item = element("span", label);
      item.style.setProperty("--swatch", color);
      legend.append(item);
    }
    block.append(legend);
  }
  block.append(info);
  return block;
}

function chart(title, bins, layers, detail, format) {
  const panel = element("article", null, "panel chart");
  panel.append(element("h2", title), element("p", detail, "metadata"), bars(bins, layers, format));
  return panel;
}

function renderDistribution({entries, ranked, sum}) {
  const total = sum("failed");
  const layers = ranked.slice(0, 5).map(([name], i) => ["cat" + i, name, palette[i]]);
  for (const bin of entries) {
    bin.other = bin.failed;
    for (const [key, name] of layers) {
      bin[key] = bin.categories.get(name) ?? 0;
      bin.other -= bin[key];
    }
  }
  if (ranked.length > layers.length) layers.push(["other", "Other categories", palette[5]]);
  const list = element("div", null, "ranking");
  if (ranked.length > 5) list.append(element("small", "Top 5 in color · Remaining categories grouped in gray", "muted"));
  for (const [i, [name, count]] of ranked.entries()) {
    const item = element("button");
    item.style.setProperty("--swatch", palette[Math.min(i, 5)]);
    item.append(element("span", name), element("b", number(count)), element("small", percent(rate(count, total))));
    item.onclick = () => inspect({category: name});
    list.append(item);
  }
  byId("error-summary").textContent = number(total) + " execution errors   ·   " + interval(trendData) +
    "   ·   " + (workloadLabel(filters.workload) || "All workloads") + "   ·   " + origins[filters.origin];
  const target = byId("distribution");
  if (total) target.replaceChildren(bars(entries, layers, numbers, true), list);
  else target.replaceChildren(element("p", "No recorded execution errors in this selection.", "empty"));
}

const queueObservers = [];

function renderQueueHistory() {
  if (!trendData) return;
  for (const observer of queueObservers.splice(0)) observer.disconnect();
  const {since, until, queue_bucket_seconds: step, queue_series: rows} = trendData;
  const scope = filters.workload || "all";
  const samples = new Map(rows.filter(row => row.scope === scope).map(row => [row.bucket, row]));
  const suffix = byId("queue-stat").value;
  const bins = [];
  for (let stamp = since; stamp < until; stamp += step) {
    bins.push({stamp, since: stamp, until: Math.min(stamp + step, until), ...samples.get(stamp)});
  }
  byId("queue-resolution").textContent = (step < 3600 ? step / 60 + " min" : step / 3600 + "h") +
    " intervals · Gaps indicate missing samples";
  function queueChart(metric, title, color) {
    const key = metric + suffix;
    const peak = Math.max(...bins.map(bin => bin[metric + "_peak"] ?? 0));
    return resourceChart(bins, {
      key, title, color, observers: queueObservers, connectGaps: false,
      unit: (suffix ? "Latest interval peak" : "Last sample") + " · Window peak " + number(peak),
      formatValue: value => number(value), formatTick: value => number(value),
      scale: high => Math.max(2, Math.ceil(high / 2) * 2),
      describeSample: bin => " jobs · " + bin.samples + " samples",
    });
  }
  byId("queue-history").replaceChildren(queueChart("pending", "Pending jobs", "#db881e"),
    queueChart("running", "Running jobs", palette[0]));
}

function renderTrends() {
  if (!trendData) return;
  const {bucket_seconds: step, since, until, coverage_start, processed_through} = trendData;
  const model = aggregate(trendData);
  const {entries, sum} = model;
  const eligible = sum("eligible"), failed = sum("failed"), evaluated = sum("evaluated");
  const errorRate = rate(failed, eligible);
  const origin = origins[filters.origin];
  const lag = until - processed_through;
  const delayed = coverage_start == null || coverage_start > since || lag > 90 || snapshot.history?.error;
  byId("range").textContent = interval(trendData) + "   UTC+8  ·  " + windowLabel(filters.hours) + " window";
  const status = byId("history-status");
  status.classList.toggle("delayed", Boolean(delayed));
  const resolution = step === 86400 ? "Daily" : (step < 3600 ? step / 60 + "m" : step / 3600 + "h");
  status.textContent = (delayed ? "Incomplete history  ·  " : "") + "Through " + timestamp(processed_through) +
    "  ·  " + resolution + " job buckets  ·  Stripes indicate partial coverage";
  renderResources(trendData);
  for (const bin of entries) {
    const zero = bin.partial ? null : 0;
    bin.finished = bin.eligible || bin.cancelled ? bin.eligible + (bin.cancelled ?? 0) : zero;
    bin.errorCount = bin.failed || (bin.finished == null ? null : 0);
    bin.quality = rate(bin.passed ?? 0, bin.evaluated);
  }
  byId("trend-totals").replaceChildren(
    trendCard("Finished jobs", number(eligible + sum("cancelled")), number(sum("cancelled")) + " cancelled",
      entries, "finished", palette[0]),
    trendCard("Execution errors", number(failed), filters.origin === "all" ?
      number(model.ranked.length) + " error categories" : origin + " of " + number(sum("errors")) + " errors",
      entries, "errorCount", "#e45554"),
    trendCard("Error rate", percent(errorRate), origin + " / " + number(eligible) + " eligible jobs",
      entries, "rate", "#e45554", percent),
    trendCard("Quality pass rate", percent(rate(sum("passed"), evaluated)), number(sum("passed")) + " / " + number(evaluated) + " evaluated",
      entries, "quality", "#087b72", percent),
  );
  renderDistribution(model);
  renderQueueHistory();
  byId("charts").replaceChildren(
    resourceChart(entries, {key: "rate", title: "Execution error rate", unit: origin + " · Excludes cancellations",
      summaryValue: errorRate, color: "#e45554", connectGaps: false,
      scale: high => Math.max(5, Math.ceil(high / 10) * 10),
      describeSample: bin => " · " + number(bin.failed) + " errors / " + number(bin.eligible) + " jobs" +
        (bin.partial ? " · Partial coverage" : "")}),
    chart("Queue outcomes", entries, [["completed", "Completed", palette[0]], ["errors", "All errors", "#e45554"],
      ["cancelled", "Cancelled", palette[5]]], "All sources · Quality failures count as completed"),
  );
  renderUsage(model);
  renderRecentErrors(entries);
  renderOwners();
  renderAccountErrors();
  renderImageHistory();
}

function renderUsage(base = trendData && aggregate(trendData)) {
  if (!base) return;
  const toggle = byId("include-supplier");
  const eligible = !filters.owner && (!filters.workload || filters.workload === "rollout");
  toggle.disabled = !eligible;
  const supplierRows = eligible ? trendData.series.filter(row => row.usage_source === "supplier") : [];
  const include = eligible && supplierEnabled;
  toggle.checked = include;
  const model = include ? aggregate(trendData, true) : base;
  const {entries, sum, usageWorkloads} = model;
  const attempts = [...modelAttempts, "oracle", "nop"];
  for (const bin of entries) {
    const missing = !attempts.some(key => bin[key] > 0);
    const zero = bin.partial || missing ? null : 0;
    for (const key of attempts) {
      if (bin[key] == null) bin[key] = zero;
    }
    bin.attempts = attempts.reduce((total, key) => total + (bin[key] ?? 0), 0) || zero;
    const idle = bin.trials ? null : zero;
    bin.tokens = bin.uncached != null || bin.output != null ?
      (bin.uncached ?? 0) + (bin.cached ?? 0) + (bin.output ?? 0) : idle;
    bin.cacheHits = bin.cached ?? idle;
    bin.spend = bin.priced ? usageWorkloads.reduce((total, [key]) => total + (bin[key + "Cost"] ?? 0), 0) : idle;
  }
  const ownCost = workloads.reduce((total, [key]) => total + base.sum(key + "Cost"), 0);
  const supplierCount = supplierRows.reduce((total, row) => total + row.count, 0);
  const supplierPriced = supplierRows.reduce((total, row) => total + row.priced, 0);
  const supplierCost = supplierRows.reduce((total, row) => total + (row.cost ?? 0), 0);
  byId("supplier-scope-note").textContent = !eligible
    ? "Supplier archives are available for all accounts with All workloads or Rollout selected."
    : !supplierCount ? "No supplier rollouts in this window. Try a longer range."
    : number(supplierCount) + " archived supplier rollouts in this window · " +
      number(supplierPriced) + " priced · " + (include ? "Included in usage below" : "Excluded from usage below");
  const tokens = sum("uncached") + sum("cached") + sum("output");
  const cost = ownCost + (include ? supplierCost : 0);
  const recorded = entries.some(bin => bin.uncached != null || bin.output != null);
  const scopedWorkloads = usageWorkloads.filter(([key]) =>
    !filters.workload || filters.workload === key || key === supplierWorkload[0]);
  byId("usage-totals").replaceChildren(
    trendCard("Harbor attempts", number(attempts.reduce((n, key) => n + sum(key), 0)),
      include ? "Finished queue jobs and supplier archives" : "From finished queue jobs",
      entries, "attempts", palette[0]),
    trendCard("Model tokens", number(recorded ? tokens : null, compact), number(sum("observed")) + " / " + number(sum("trials")) + " complete records",
      entries, "tokens", palette[2]),
    trendCard("Cached input", number(recorded ? sum("cached") : null, compact), percent(rate(sum("cacheHitsKnown"), sum("cacheInput"))) + " of measured input",
      entries, "cacheHits", palette[1]),
    trendCard(include ? "Estimated spend · Combined" : "Estimated spend · CosmosForge",
      number(sum("priced") ? cost : null, currency),
      include ? "CosmosForge " + number(base.sum("priced") ? ownCost : null, currency) +
        " · Supplier " + number(supplierPriced ? supplierCost : null, currency)
        : number(sum("priced")) + " priced trials",
      entries, "spend", "#bf7412", value => number(value, currency)),
  );
  byId("usage").replaceChildren(
    usageBars("Harbor attempts", entries, attempts.map((key, i) => [key, workloadLabel(key), palette[i]]),
      "By trial completion time · Gaps indicate no recorded attempts"),
    usageBars("Token usage", entries, [["uncached", "Other input", palette[0]], ["cached", "Cached input", palette[1]],
      ["output", "Output", palette[2]]], "Observed tokens", compact),
    usageBars("Estimated spend by workload", entries, scopedWorkloads.map(([key, label, , color]) => [key + "Cost", label, color]),
      "CNY list price · By trial completion time", currency),
    usageChart("Estimated spend by model", entries,
      model.models.filter(item => item.priced).map(item => [item.key, item.label, item.color]),
      "CNY list price · Priced attempts only", currency),
    usageChart("Cache hit rate by workload", entries,
      scopedWorkloads.map(([key, label, , color]) => [key + "Rate", label, color]),
      "Share of measured input · Gaps indicate missing data", numbers, true),
    usageChart("Cache hit rate by model", entries,
      model.models.map(item => [item.key + "Rate", item.label, item.color]),
      "Share of measured input · Gaps indicate missing data", numbers, true),
    usageBreakdown(model.byWorkload, "Usage and spend by workload"),
    usageBreakdown(model.models, "Usage and spend by model", "Model"),
  );
  byId("pricing").textContent = "CNY list-price estimates by trial completion time · " + trendData.price_version;
}

function inspect(next) {
  selection = next;
  renderRecentErrors(aggregate(trendData).entries);
  if (next) byId("drilldown").scrollIntoView({block: "start"});
}

async function renderRecentErrors(entries) {
  detailRequest?.abort();
  const request = detailRequest = new AbortController();
  const bin = entries.find(item => item.stamp === selection?.bucket);
  if (selection?.bucket != null && !bin) selection = null;
  const {since, until} = bin ?? trendData;
  const {origin, workload} = filters;
  const category = selection?.category;
  byId("clear-detail").hidden = !selection;
  byId("error-scope").textContent = ["Latest 50", interval({since, until}), workloadLabel(workload) || "All workloads", origins[origin], category].filter(Boolean).join(" · ");
  const target = byId("errors");
  target.replaceChildren(element("p", "Loading matching jobs…", "empty"));
  try {
    let rows = origin === "all" ? trendData.recent_errors : trendData.recent_errors_by_origin[origin];
    if (workload || selection) {
      const params = new URLSearchParams({since, until});
      if (filters.owner) params.set("owner", filters.owner);
      if (workload) params.set("workload", workload);
      if (origin !== "all") params.set("origin", origin);
      if (category) params.set("category", category);
      rows = (await fetchHistory(params, request)).recent_errors;
    }
    if (request !== detailRequest) return;
    target.replaceChildren(table(["Time", "Category", "Origin", "Run", "Owner", "Task", "Type", "Backend"],
      rows.map(row => [timestamp(row.stamp), row.error, origins[row.error_origin], trialLink(row, row.run_id),
        ownerLink(row.owner), row.task_id, workloadLabel(row.workload), row.backend]), "No recorded execution errors.", {
          facets: [["users", 4], ["origins", 2], ["types", 6], ["backends", 7], ["categories", 1]],
          keys: {0: i => rows[i].stamp},
        }));
  } catch {
    if (request === detailRequest) target.replaceChildren(element("p", "Error details unavailable. Refresh to retry.", "empty"));
  }
}

async function fetchHistory(params, request, force = false) {
  const response = await fetch("api/trends?" + params, {cache: force ? "reload" : "default",
    signal: AbortSignal.any([request.signal, AbortSignal.timeout(20_000)])});
  if (!response.ok) throw new Error("History unavailable");
  return response.json();
}

async function refreshTrends(force = false) {
  trendRequest?.abort();
  const request = trendRequest = new AbortController();
  const status = byId("history-status");
  byId("loading").hidden = false;
  if (!trendData) {
    byId("image-history").hidden = true;
    byId("range").textContent = "Loading " + windowLabel(filters.hours) + " window…";
    status.textContent = "";
    navigate();
  }
  try {
    const params = new URLSearchParams({hours: filters.hours});
    if (filters.owner) params.set("owner", filters.owner);
    const data = await fetchHistory(params, request, force);
    if (request !== trendRequest) return;
    if ((data.owner ?? "") !== filters.owner || data.until - data.since !== filters.hours * 3600 || !(data.bucket_seconds > 0)) throw new Error("Incorrect window");
    trendData = data;
    renderTrends();
    navigate();
  } catch {
    if (request !== trendRequest) return;
    trendData = null;
    byId("image-history").hidden = true;
    navigate();
    byId("range").textContent = windowLabel(filters.hours) + " window unavailable";
    status.textContent = "Use Refresh now to retry.";
    status.classList.add("delayed");
  } finally {
    if (request === trendRequest) byId("loading").hidden = true;
  }
}

function selectRange(hours) {
  filters.hours = hours;
  byId("window").value = hours;
  for (const button of document.querySelectorAll("[data-hours]")) {
    button.setAttribute("aria-pressed", String(Number(button.dataset.hours) === hours));
  }
  selection = trendData = null;
  detailRequest?.abort();
  refreshTrends(true);
}

function bindFilters() {
  byId("queue-stat").onchange = renderQueueHistory;
  byId("include-supplier").onchange = event => {
    supplierEnabled = event.target.checked;
    renderUsage();
  };
  byId("owner").onchange = event => chooseOwner(event.target.value, location.hash.slice(1) || "overview");
  byId("reset-owner").onclick = () => chooseOwner("");

  for (const button of document.querySelectorAll("[data-hours]")) {
    button.onclick = () => selectRange(Number(button.dataset.hours));
  }
  byId("range-form").onsubmit = event => {
    event.preventDefault();
    selectRange(byId("window").valueAsNumber);
  };
  byId("workload").onchange = event => {
    filters.workload = event.target.value;
    renderLive();
    selection = null;
    renderTrends();
  };
  byId("clear-detail").onclick = () => inspect(null);
  for (const button of document.querySelectorAll("[data-origin]")) {
    button.onclick = () => {
      setOrigin(button.dataset.origin);
      selection = null;
      renderTrends();
    };
  }
}
