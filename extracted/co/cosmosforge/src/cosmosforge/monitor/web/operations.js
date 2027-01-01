"use strict";

const gib = 2 ** 30;
const rootDiskThreshold = 100e9;

function renderOperations() {
  const target = byId("operations");
  const sample = snapshot.operations;
  const data = sample?.data;
  const alerts = byId("alerts");
  alerts.hidden = true;
  if (!data) {
    target.replaceChildren(element("p", "Waiting for deployment and health probes.", "empty"));
    return;
  }
  const rows = [];
  const notices = [];
  const versions = new Set();
  for (const [role, label] of [["reader", "Read API"], ["writer", "Write API"]]) {
    const instances = data[role];
    if (!instances.length) {
      rows.push([label, "—", "Upstream unavailable", "—"]);
      notices.push(label + " upstream unavailable");
    }
    for (const instance of instances) {
      const name = label + (instance.backup ? " · Backup" : "");
      rows.push([name, instance.version ?? "—", instance.state,
        "Port " + instance.port + (instance.probe_ms == null ? "" : " · " + instance.probe_ms + " ms")]);
      if (instance.version) versions.add(instance.version);
      if (instance.state !== "Ready") notices.push(name + " · " + instance.state);
    }
  }
  const generation = data.database.active_generation;
  for (const worker of data.workers) {
    const selected = generation && worker.generation === generation;
    rows.push(["Worker", worker.version ?? "—", generation && worker.generation ?
      (selected ? "Selected generation" : "Other generation") : "Dispatch state unavailable",
      (worker.generation ?? "Generation unavailable") + " · PID " + worker.pid]);
    if (selected && worker.version) versions.add(worker.version);
  }
  if (!data.workers.length) rows.push(["Worker", "—", "No local worker observed", generation ?? "—"]);
  if (generation && !data.workers.some(worker => worker.generation === generation)) {
    notices.push("No local worker matches selected generation " + generation);
  }
  if (versions.size > 1) notices.push("Serving APIs and selected local workers report different versions");
  rows.push(["Monitor", data.monitor.release ?? "—", data.monitor.state, "Dashboard"]);
  rows.push(["Queue database", "—", data.database.state, data.database.probe_ms == null ? "—" :
    data.database.probe_ms + " ms · Read-only probe"]);
  if (data.database.state !== "Ready") notices.push("Queue database probe failed");
  if (data.database.expired_leases) notices.push(number(data.database.expired_leases) + " expired job leases");
  const rootFree = snapshot.host?.data?.disks?.["/"]?.available_bytes;
  if (Number.isFinite(rootFree) && rootFree < rootDiskThreshold) notices.push("Disk / below 100 GB available");
  if (snapshot.host_history?.error) notices.push("Writing host history failed");
  for (const key of ["queue", "host", "operations", "builds", "k8s", "singapore", "history"]) {
    if (snapshot[key]?.error) notices.push(key + " collection failed");
  }
  alerts.hidden = !notices.length;
  alerts.textContent = notices.join("  ·  ") + "   →";
  const health = element("div", null, "operations-health");
  const waits = data.database.capacity_waits;
  health.append(
    liveMetric("Dispatch generation", generation ?? "—"),
    liveMetric("Expired job leases", number(data.database.expired_leases)),
    liveMetric("Running jobs with cancellation requested", number(data.database.cancelling)),
    liveMetric("Queued after capacity deferral", waits ? number(waits.reduce((n, row) => n + row.jobs, 0)) : "—",
      waits?.map(row => row.reason + " " + number(row.jobs)).join(" · ")),
  );
  const status = element("p", sourceText("Deployment probes", sample, 90), "metadata");
  const list = element("ul", null, "operations-notices");
  for (const notice of notices) list.append(element("li", notice));
  const readings = element("div", null, "table-wrap");
  readings.append(table(["Component", "Version / release", "Status", "Instance"], rows, "", {
    facets: [["components", 0], ["statuses", 2], ["versions", 1]],
    quick: [["Needs attention", i => !["Ready", "Selected generation", "Other generation"].includes(rows[i][2])]],
  }));
  target.replaceChildren(health, ...(notices.length ? [list] : []), readings, status);
}

const resourceObservers = [];

function trendCard(title, value, detail, bins, key, color, formatValue = number, options = {}) {
  return resourceChart(bins, {
    title, key, color, formatValue, connectGaps: false, scale: peak => peak || 1,
    summaryCard: card(title, value, detail),
    describeSample: bin => bin.partial ? " · Partial" : "",
    ...options,
  });
}

function resourceChart(bins, {
  summaryCard,
  title, unit, key, color, threshold, formatValue, formatTick, scale,
  summaryValue, describeSample, observers = resourceObservers, connectGaps = true,
  current = false, timeLabel = timestamp, readingLabel, summaryLabel,
}) {
  const panel = summaryCard ?? element("article", null, "panel resource-card");
  const values = bins.map(bin => bin[key]);
  const observed = values.flatMap((value, index) => Number.isFinite(value) ? [{value, index}] : []);
  if (!summaryCard) panel.append(element("h3", title));
  if (!observed.length && summaryValue === undefined) {
    panel.append(element("p", "No samples in this time range.", "empty"));
    return panel;
  }
  const disk = key.endsWith("_free");
  const format = formatValue ?? (value => disk ? number(Math.round(value / gib)) + " GiB" : percent(value));
  const summary = element("div", null, "resource-summary");
  summary.append(element("strong", summaryLabel ?? format(summaryValue === undefined ? observed.at(-1)?.value : summaryValue)),
    element("span", unit, "metadata"));
  if (!summaryCard) panel.append(summary);
  if (!observed.length) {
    panel.append(element("p", "No samples in this time range.", "empty"));
    return panel;
  }
  const latest = observed.at(-1);
  const defaultIndex = current ? bins.length - 1 : latest.index;
  const stride = 50 * gib;
  const maximum = Math.max(...observed.map(point => point.value), threshold ?? 0);
  const high = scale ? scale(maximum) : disk ? stride * Math.ceil(maximum / stride + .15) : 100;

  const frame = element("div", null, "resource-frame");
  const ticks = element("div", null, "resource-ticks");
  ticks.setAttribute("aria-hidden", "true");
  for (const value of [high, high / 2, 0]) {
    ticks.append(element("span", formatTick ? formatTick(value) : disk ? number(Math.round(value / gib)) : value + "%"));
  }
  const plot = element("div", null, "resource-plot");
  const canvas = element("canvas");
  canvas.setAttribute("aria-hidden", "true");
  const control = element("div", null, "resource-inspector");
  control.tabIndex = 0;
  control.setAttribute("role", "slider");
  control.setAttribute("aria-label", title + " time bucket");
  control.setAttribute("aria-valuemin", "0");
  control.setAttribute("aria-valuemax", String(bins.length - 1));
  const thresholdLabel = threshold && element("span", "100 GB threshold", "resource-threshold");
  if (thresholdLabel) thresholdLabel.style.top = (100 * (1 - threshold / high)) + "%";
  const times = element("div", null, "resource-times");
  times.append(element("span", timeLabel(bins[0].since)), element("span", timeLabel(bins.at(-1).until)));
  const detail = element("p", "", "resource-detail");
  plot.append(canvas, control);
  if (thresholdLabel) plot.append(thresholdLabel);
  if (summaryCard) frame.append(plot);
  else frame.append(ticks, plot, times);
  panel.append(frame, detail);

  let selected = defaultIndex;
  let inspecting = false;
  const paint = () => {
    const {width, height} = plot.getBoundingClientRect();
    if (!width || !height) return;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    const x = index => (index + .5) * width / bins.length;
    const inset = summaryCard ? 4 : 2;
    const y = value => inset + (1 - value / high) * (height - 2 * inset);
    function line(x0, y0, x1, y1, stroke, size, dash = []) {
      ctx.beginPath();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = size;
      ctx.setLineDash(dash);
      ctx.moveTo(x0, y0);
      ctx.lineTo(x1, y1);
      ctx.stroke();
    }
    for (const value of summaryCard ? [0] : [0, high / 2, high]) line(0, y(value), width, y(value), "#e1e8f0", 1);
    if (threshold) line(0, y(threshold), width, y(threshold), "#b34d32", 1, [4, 3]);
    for (let i = 1; i < observed.length; i++) {
      const a = observed[i - 1], b = observed[i];
      const gap = b.index - a.index > 1;
      if (gap && !connectGaps) continue;
      line(x(a.index), y(a.value), x(b.index), y(b.value), gap ? color + "99" : color,
        gap ? 1.5 : summaryCard ? 2 : 2.5, gap ? [5, 4] : []);
    }
    const mark = (point, radius) => {
      ctx.beginPath();
      ctx.fillStyle = color;
      ctx.arc(x(point.index), y(point.value), radius, 0, 2 * Math.PI);
      ctx.fill();
    };
    for (const point of observed) {
      if (point === latest || !Number.isFinite(values[point.index - 1]) ||
          !Number.isFinite(values[point.index + 1])) mark(point, point === latest ? 3.5 : 2.5);
    }
    if (inspecting) {
      line(x(selected), 0, x(selected), height, "#8093ac", 1, [3, 3]);
      if (Number.isFinite(values[selected])) mark({index: selected, value: values[selected]}, 4);
    }
  };
  const show = index => {
    selected = Math.max(0, Math.min(bins.length - 1, index));
    const bin = bins[selected];
    const value = values[selected];
    const reading = Number.isFinite(value) ? format(value) +
      (describeSample ? describeSample(bin) : " · " + bin[key + "_samples"] + " samples" +
        (disk && bin.maintenance_samples ? " · Maintenance log" : "")) : "No sample";
    const text = timeLabel(Math.max(bin.stamp, bin.since)) + " · " + (readingLabel ? readingLabel(bin) : reading);
    detail.textContent = text;
    control.setAttribute("aria-valuenow", String(selected));
    control.setAttribute("aria-valuetext", text);
    paint();
  };
  const inspectPointer = event => {
    const {left, width} = plot.getBoundingClientRect();
    inspecting = true;
    show(Math.floor((event.clientX - left) / width * bins.length));
  };
  control.addEventListener("pointermove", inspectPointer);
  control.addEventListener("pointerdown", inspectPointer);
  control.addEventListener("pointerleave", () => {
    if (document.activeElement === control) return;
    inspecting = false;
    show(defaultIndex);
  });
  control.addEventListener("focus", () => { inspecting = true; paint(); });
  control.addEventListener("blur", () => { inspecting = false; show(defaultIndex); });
  control.addEventListener("keydown", event => {
    const keys = {ArrowLeft: selected - 1, ArrowDown: selected - 1, ArrowRight: selected + 1,
      ArrowUp: selected + 1, Home: 0, End: bins.length - 1};
    if (!Object.hasOwn(keys, event.key)) return;
    event.preventDefault();
    show(keys[event.key]);
  });
  show(defaultIndex);
  const observer = new ResizeObserver(paint);
  observer.observe(plot);
  observers.push(observer);
  return panel;
}

function renderResources(history) {
  for (const observer of resourceObservers.splice(0)) observer.disconnect();
  renderAckHistory(history);
  const {since, until} = history;
  const step = history.host_bucket_seconds ?? history.bucket_seconds;
  const samples = new Map((history.host_series ?? []).map(row => [row.bucket, row]));
  const bins = [];
  for (let stamp = Math.floor((since + 28800) / step) * step - 28800; stamp < until; stamp += step) {
    bins.push({stamp, since, until, ...samples.get(stamp)});
  }
  const notes = [];
  if ((history.host_series ?? []).some(bin => bin.maintenance_samples)) notes.push("Maintenance log readings are rounded.");
  notes.push("Dotted lines connect readings across sampling gaps.");
  byId("resource-note").textContent = notes.join(" ");
  byId("resource-charts").replaceChildren(
    resourceChart(bins, {title: "Disk /", unit: "Minimum free space", key: "root_free",
      color: "#2462bd", threshold: rootDiskThreshold}),
    resourceChart(bins, {title: "Disk /data", unit: "Minimum free space", key: "data_free", color: "#2462bd"}),
    resourceChart(bins, {title: "Host CPU", unit: "Average utilization", key: "cpu", color: "#087b72"}),
    resourceChart(bins, {title: "Host memory", unit: "Average utilization", key: "memory", color: "#087b72"}),
  );
}


function renderAckHistory({ack_series: rows, since, until}) {
  const grid = byId("ack-charts");
  const note = byId("ack-note");
  grid.replaceChildren();
  if (!rows?.length) {
    note.textContent = rows === null ? "ACK history unavailable." : "No ACK samples in this window.";
    return;
  }
  const start = Math.max(since, until - 86400);
  const samples = new Map(rows.map(row => [row.stamp, row]));
  const bins = [];
  for (let stamp = start; stamp < until; stamp += 60) {
    const row = samples.get(stamp);
    const usage = row?.actual ?? row?.observed;
    const bin = {stamp, since: start, until, row, cores: usage?.cpu, gib: usage?.memory,
      running: row?.running, pending: row?.pending};
    for (const key of ["cpu", "memory", "storage", "pods"]) {
      const quota = row?.[key];
      if (quota?.total) bin[key] = rate(quota.used, quota.total);
    }
    bins.push(bin);
  }
  note.textContent = (start > since ? "Last 24h only · " : "") + "All users · " + rows.length + "/" +
    bins.length + " minutes sampled · Gaps indicate missing data. Partial readings include measured Pods only.";
  const common = {connectGaps: false, formatTick: value => number(value, compact),
    scale: high => Math.max(2, Math.ceil(high / 2) * 2)};
  const measured = (key, title, unit) => resourceChart(bins, {
    ...common, key, title, unit: "Last reading · " + unit, color: "#087b72", formatValue: number,
    describeSample: ({row}) => " · " + row.measured + "/" + row.running + " Pods" +
      (row.actual ? "" : " · Partial subtotal"),
    summaryLabel: (() => {
      const last = bins.findLast(bin => Number.isFinite(bin[key]));
      return last ? number(last[key]) + (last.row.actual ? "" : " (partial)") : undefined;
    })(),
  });
  const quota = (key, title, unit) => resourceChart(bins, {
    key, title, unit: "Last reading · quota used", color: palette[0], connectGaps: false,
    describeSample: ({row}) => " · " + number(row[key].used) + " / " + number(row[key].total) + " " + unit,
  });
  const pods = (key, title, color) => resourceChart(bins, {
    ...common, key, title, color, unit: "Last reading · Pods", formatValue: number, describeSample: () => "",
  });
  grid.replaceChildren(
    measured("cores", "Measured CPU", "cores"), measured("gib", "Measured memory", "GiB"),
    quota("cpu", "CPU requests", "cores"), quota("memory", "Memory requests", "GiB"),
    quota("storage", "Ephemeral storage requests", "GiB"), quota("pods", "Pod quota", "Pods"),
    pods("running", "Running Pods", palette[1]), pods("pending", "Pending Pods", "#db881e"),
  );
}
