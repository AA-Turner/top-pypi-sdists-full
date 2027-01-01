"use strict";

function downloadSize(value, perSecond = false) {
  if (!Number.isFinite(value)) return "—";
  const units = ["B", "KiB", "MiB", "GiB", "TiB"];
  const index = Math.min(units.length - 1, Math.floor(Math.log(Math.max(1, value)) / Math.log(1024)));
  return (value / 1024 ** index).toLocaleString("en-US", {maximumFractionDigits: index ? 1 : 0})
    + " " + units[index] + (perSecond ? "/s" : "");
}

function imageBuildPanel(state) {
  const data = state?.data;
  const rows = (data?.rows ?? []).filter(row => (!filters.owner || row.owner === filters.owner) &&
    (!filters.workload || row.workload === filters.workload));
  const ready = rows.filter(row => row.cache_ready).length;
  const waiting = rows.filter(row => row.phase === "Waiting for build slot").length;
  const builderName = row => row.builder || (row.slot ? "Remote" : "No slot");
  const phaseAge = row => Math.max(0, Math.floor(data.stamp - (row.phase_at ?? row.started_at)));
  const waitingAges = rows.filter(row => row.phase === "Waiting for build slot").map(phaseAge);
  const quiet = row => ["Pulling image", "Building image"].includes(row.phase) &&
    data.stamp - (row.log_updated_at ?? row.phase_at ?? row.started_at) >= 120;
  const quietCount = rows.filter(quiet).length;

  const panel = liveGroup("image-builds", "Live image preparation · " + (filters.owner || "All users"), [
    ["Active preparations", data ? number(rows.length) + (data.truncated ? "+" : "") : "—", workloadLabel(filters.workload) || "Across all workloads"],
    ["Cache ready", data ? number(ready) : "—", "Included in waiting"],
    ["Waiting ≥ 1h", data ? number(waitingAges.filter(seconds => seconds >= 3600).length) : "—", "For a build slot"],
    ["Waiting", data ? number(waiting) : "—", waiting ? "Oldest " + age(Math.max(...waitingAges)) : "For a build slot"],
    ["Quiet ≥ 2 min", data ? number(quietCount) : "—", "Builds or pulls without log output"],
  ]);
  if (quietCount) panel.append(element("p", "Check the highlighted jobs for slow transfers or silent installs.", "operations-notices"));
  panel.append(element("p", sourceText("Builds", state, 45)
    + " · Layer rates use byte changes. Package peaks come from new log output. — means no layer reading.", "metadata"));
  const scroll = element("div", null, "build-table");
  scroll.append(table(["Builder / slot", "Owner / run", "Task / image", "Current step", "Download", "Elapsed"],
    rows.map(row => {
      const owner = element("div");
      owner.append(ownerLink(row.owner));
      if (row.run) owner.append(trialLink({run_id: row.run, job: row.job}, row.run));
      const task = element("div", row.task, "build-task");
      if (row.image) {
        const image = element("span", row.image, "muted");
        image.title = row.image;
        task.append(image);
      }
      const phase = element("div", [row.phase, workloadLabel(row.workload), row.role].filter(Boolean).join(" · "), "build-phase");
      if (row.cache_ready) phase.append(element("span", "Cache ready · awaiting admission", "ready-image"));
      if (row.worker) phase.append(element("span", "Worker " + row.worker, "muted"));
      if (quiet(row)) phase.classList.add("quiet");
      phase.append(element("span", "Phase age " + duration(phaseAge(row)), "muted"));
      const detail = [row.route, row.step, row.action, row.package].filter(Boolean).join(" · ");
      if (detail) phase.append(element("span", detail, "muted"));
      if (row.log_updated_at) {
        const lag = Math.max(0, Math.floor(data.stamp - row.log_updated_at));
        phase.append(element("span", "Last output " + (lag < 60 ? lag + "s" : age(lag)) + " ago", "muted"));
      }
      const transfer = element("div", downloadSize(row.download_bps, true), "build-transfer");
      if (row.rate_source) transfer.append(element("span", row.rate_source, "muted"));
      if (Number.isFinite(row.package_peak_bps)) {
        transfer.append(element("span", "Package peak " + downloadSize(row.package_peak_bps, true), "muted"));
      }
      if (row.total_bytes > 0) {
        const meter = element("progress");
        meter.max = row.total_bytes;
        meter.value = Math.min(row.downloaded_bytes, row.total_bytes);
        meter.setAttribute("aria-label", "Observed layer download progress");
        transfer.append(meter, element("span",
          downloadSize(row.downloaded_bytes) + " / " + downloadSize(row.total_bytes), "muted"));
      }
      const seconds = Math.max(0, Math.floor((data.stamp || 0) - row.started_at));
      return [row.slot ? builderName(row) + " #" + row.slot.index : row.builder || "—", owner, task, phase, transfer,
        seconds < 60 ? seconds + "s" : age(seconds)];
    }), data ? "No active preparations recorded." : "Waiting for the first build sample.", {
      placeholder: "Run, task, image or package",
      shares: [["users", "Preparations by user"], ["phases", "Preparations by phase"]],
      facets: [["users", i => rows[i].owner || "Unknown"], ["phases", i => rows[i].phase || "Unknown"], ["builders", i => builderName(rows[i])],
        ["workers", i => rows[i].worker || "Other"], ["roles", i => rows[i].role], ["runs", i => rows[i].run]],
      quick: [["Quiet ≥ 2 min", i => quiet(rows[i])], ["Waiting", i => rows[i].phase === "Waiting for build slot"],
        ["Cache ready", i => rows[i].cache_ready], ["Waiting ≥ 1h", i => rows[i].phase === "Waiting for build slot" && phaseAge(rows[i]) >= 3600],
        ["Singapore", i => rows[i].builder === "Singapore"], ["In slot", i => rows[i].slot], ["Downloading", i => rows[i].download_bps > 0]],
      keys: {0: i => rows[i].slot && rows[i].slot.pool + " " + rows[i].slot.index,
        1: i => rows[i].owner, 2: i => rows[i].task, 3: i => rows[i].phase,
        4: i => rows[i].download_bps, 5: i => data.stamp - rows[i].started_at},
    }));
  panel.append(scroll);
  return panel;
}

function capacityPanel(state, singapore) {
  const data = state?.data;
  const panel = element("section", null, "panel capacity");
  panel.append(element("h2", "Build capacity · Fleet"));
  if (!data) {
    panel.append(element("p", "Waiting for the first build sample…", "metadata"));
    return panel;
  }
  const {local_slots: used, local_allowed: allowed, local_limit: limit, docker_free: free} = data;
  const known = Number.isFinite(allowed);
  const grid = element("div", null, "capacity-grid");
  const metric = (title, value, detail, amount, max, color) => {
    const item = element("div");
    item.append(element("span", title, "metadata"), element("strong", value));
    if (Number.isFinite(amount) && max > 0) {
      const bar = element("progress");
      bar.max = max;
      bar.value = Math.min(amount, max);
      bar.style.accentColor = color;
      bar.setAttribute("aria-label", title);
      item.append(bar);
    }
    item.append(element("span", detail, "metadata"));
    grid.append(item);
  };
  const sg = singapore?.data;
  const sgLimit = data.sg_limit;
  const target = data.full_capacity_gib;
  const short = known && allowed < limit;
  metric("Local slots in use", number(used) + (known ? " / " + limit : ""),
    known ? "Disk permits " + allowed + " concurrent builds" : "Limit unavailable", used, limit, "#456bf2");
  metric("Docker disk free", downloadSize(free), short ?
    "Need " + downloadSize(target * 2 ** 30 - free) + " more for " + limit + " slots" :
    target ? "Full capacity at " + target + " GiB" : "Disk limit unavailable",
    free, target * 2 ** 30, short ? "#d98916" : "#088375");
  metric("Singapore slots in use", number(data.sg_slots) + (sgLimit ? " / " + sgLimit : ""),
    sg ? percent(sg.cpu_percent) + " CPU · " + downloadSize(sg.memory_available_bytes) + " free RAM" : "Host sample unavailable",
    data.sg_slots, sgLimit, "#088375");
  metric("Oldest image wait", data.oldest_wait == null ? "—" : duration(data.oldest_wait),
    number(data.cache_ready) + " cache ready out of " + number(data.waiting) + " waiting",
    data.cache_ready, Math.max(1, data.waiting), "#865cd9");
  panel.append(grid);
  if (short) panel.append(element("p", "Disk throttling · " + (limit - allowed) +
    " fewer local slots available. Running builds keep their slots.", "operations-notices"));
  panel.append(element("p", sourceText("Builds", state, 45) + " · " + sourceText("Singapore", singapore, 90) +
    (data.truncated ? " · Partial scan" : "") + " · Slots include publication on remote builders.", "metadata"));
  return panel;
}

const downloadObservers = [];
const downloadInterval = 15;
const downloadWindow = 3600;

function downloadBins(data) {
  if (!Number.isFinite(data?.stamp)) return [];
  const until = data.stamp;
  const since = until - downloadWindow;
  const count = downloadWindow / downloadInterval;
  const bins = Array.from({length: count}, (_, index) => ({
    stamp: since + (index + 1) * downloadInterval, since, until,
  }));
  for (const row of data.series ?? []) {
    const index = count - 1 - Math.round((until - row.stamp) / downloadInterval);
    if (bins[index]) Object.assign(bins[index], row);
  }
  return bins;
}

const secondsClock = new Intl.DateTimeFormat("en-GB", {timeZone: "Asia/Shanghai", timeStyle: "medium"});
const clockTime = stamp => secondsClock.format(stamp * 1000);
const duration = seconds => seconds < 60 ? seconds + "s" : age(seconds);

function imageReading(bin) {
  if (bin.eligible === 0 && !bin.truncated) return "Idle";
  if (bin.eligible == null && bin.download_bps === 0) return "Legacy zero · coverage unknown";
  if (bin.download_bps == null) return bin.stamp && "download_bps" in bin ? "Rate unavailable" : "No sample";
  return downloadSize(bin.download_bps, true);
}

function downloadPanel(state) {
  for (const observer of downloadObservers.splice(0)) observer.disconnect();
  const data = state?.data;
  const panel = element("section", null, "fleet-images");
  panel.append(element("h2", "Fleet · Last hour"));
  if (!data) {
    panel.append(element("p", "Waiting for the first image sample.", "metadata"));
    return panel;
  }
  const bins = downloadBins(data);
  // Older collectors mixed package reports with layer traffic.
  const layers = bins.filter(bin => bin.package_builds != null);
  const measured = layers.filter(bin => bin.measured > 0);
  const busy = layers.filter(bin => bin.eligible > 0);
  const values = key => bins.map(bin => bin[key]).filter(Number.isFinite);
  const peak = key => values(key).length ? Math.max(...values(key)) : null;
  const coverage = bin => bin.package_builds == null ? "Coverage unknown" :
    bin.measured + " / " + bin.eligible + " builds or pulls with layer data" + (bin.truncated ? " · Partial scan" : "");
  panel.append(element("p", "Sampled every 15s · " + clockTime(data.stamp) +
    " UTC+8 · Gaps indicate missing readings. All users and workloads.", "metadata"));
  const totals = element("div", null, "totals");
  const phases = [["building", "Building"], ["pulling", "Pulling"], ["publishing", "Publishing"], ["waiting", "Waiting"]];
  for (const [index, [key, label]] of phases.entries()) {
    totals.append(trendCard(label, number(data[key]), "Peak " + number(peak(key)) + " in the last hour",
      bins, key, palette[index], number, {timeLabel: clockTime, current: true, observers: downloadObservers}));
  }
  panel.append(totals);
  const grid = element("div", null, "charts download-charts");
  const format = value => downloadSize(value, true);
  const options = {timeLabel: clockTime, current: true, connectGaps: false, observers: downloadObservers,
    scale: peak => 2 ** Math.ceil(Math.log2(Math.max(2, peak))), describeSample: () => ""};
  const imageBins = bins.map(bin => ({...bin, reported: bin.package_builds != null && bin.measured ? bin.download_bps : null}));
  const image = resourceChart(imageBins, {...options, key: "reported", title: "Image layer downloads",
    unit: coverage(data), color: "#087b72", summaryValue: data.download_bps ?? null,
    formatTick: format, formatValue: format, summaryLabel: imageReading(data),
    readingLabel: bin => bin.package_builds == null ? "No layer sample" : imageReading(bin) + " · " + coverage(bin)});
  const rates = imageBins.map(bin => bin.reported).filter(Number.isFinite);
  image.append(element("p", "Peak " + (rates.length ? format(Math.max(...rates)) : "—") +
    " · " + measured.length + " / " + busy.length + " active samples with a rate · " +
    "Sum of observed layer byte changes per second", "metadata"));
  const host = resourceChart(bins, {...options, key: "ingress_bps", title: "Local host inbound traffic",
    formatValue: format, formatTick: format, unit: (data.interfaces?.join(", ") || "Default route") + " · All traffic",
    color: "#456bf2", summaryValue: data.ingress_bps ?? null});
  host.append(element("p", "Peak " + format(peak("ingress_bps")) +
    " · Includes unrelated traffic. Remote builder downloads can bypass this host.", "metadata"));
  const reports = bins.filter(bin => Number.isFinite(bin.package_peak_bps));
  const recent = reports.at(-1);
  const packages = resourceChart(bins, {...options, key: "package_peak_bps", title: "Package download peaks",
    unit: number(data.package_builds ?? 0) + " builds reporting this sample", color: "#8150ba",
    formatValue: format, formatTick: format, summaryValue: data.package_peak_bps ?? null,
    summaryLabel: data.package_peak_bps == null ? "No new report" : format(data.package_peak_bps),
    readingLabel: bin => bin.package_peak_bps == null ? "No report" : format(bin.package_peak_bps)});
  packages.append(element("p", (recent ? "Last seen " + clockTime(recent.stamp) + " · " +
    format(recent.package_peak_bps) + " · " : "") +
    "Fastest single rate in new build logs per sample. Short transfers can be missed.", "metadata"));

  for (const [key, title, color] of [["waiting", "Waiting for a slot", "#c67412"], ["cache_ready", "Cache ready while waiting", "#865cd9"],
    ["local_slots", "Local slots in use", "#456bf2"], ["sg_slots", "Singapore slots in use", "#088375"],
    ["local_allowed", "Local slots allowed by disk", "#c67412"], ["active", "Active preparations", "#456bf2"]]) {
    grid.append(resourceChart(bins, {...options, key, title, color, unit: "Current · Peak " + number(peak(key)),
      formatTick: value => number(value), formatValue: value => number(value), summaryValue: data[key] ?? null,
      readingLabel: bin => number(bin[key]) + (bin.truncated ? " · Partial scan" : "")}));
  }
  grid.append(image, host, packages);
  panel.append(grid);
  return panel;
}

function renderImageHistory() {
  const grouped = new Map();
  for (const row of trendData.error_origin_series) {
    if (filters.workload && row.workload !== filters.workload) continue;
    if (!/^(Build \/|Image |Registry |Docker )/.test(row.error)) continue;
    if (!grouped.has(row.error)) grouped.set(row.error, {count: 0, user: 0, cosmosforge: 0, unresolved: 0});
    const group = grouped.get(row.error);
    group.count += row.count;
    group[row.error_origin] += row.count;
  }
  const target = byId("image-history");
  target.hidden = false;
  const ordered = [...grouped].sort((a, b) => b[1].count - a[1].count);
  const count = ordered.reduce((n, [, group]) => n + group.count, 0);
  const open = category => {
    byId("origins").querySelector('[data-origin="all"]').click();
    window.addEventListener("hashchange", () => inspect({category}), {once: true});
    location.hash = "overview";
  };
  target.replaceChildren(element("h2", "Image-related job errors · " + number(count)),
    element("p", [interval(trendData), filters.owner || "All users", workloadLabel(filters.workload) || "All workloads",
      "Build, image, registry and Docker categories · Select a category to inspect jobs"].join(" · "), "metadata"),
    table(["Category", "Errors", "Platform", "User", "Needs review"], ordered.map(([name, group]) => [
      trialButton(name, () => open(name), "table-link"), ...["count", "cosmosforge", "user", "unresolved"].map(key => number(group[key])),
    ]), "No image-related job errors recorded in this selection."));
}
