"use strict";

function resultCard(title, body, controls) {
  const card = element("article", null, "panel result-report");
  const head = element("div", null, "result-card-head");
  head.append(element("h2", title));
  if (controls) head.append(controls);
  card.append(head, body);
  return card;
}

function resultSelect(label, key, options, params, fallback) {
  const node = element("label", label + " ");
  const select = element("select");
  select.setAttribute("aria-label", label);
  for (const [value, name] of Object.entries(options)) select.add(new Option(name, value));
  select.value = params.get(key) || fallback;
  select.onchange = () => resultUpdate({[key]: select.value, offset: null, band: null, outcome: null});
  node.append(select);
  return node;
}

function resultTabs(options, current, action) {
  const nav = element("div", null, "result-topics");
  for (const [key, name] of Object.entries(options)) {
    const b = trialButton(name, () => action(key));
    b.setAttribute("aria-pressed", String(current === key));
    nav.append(b);
  }
  return nav;
}

function resultCSV(name, rows) {
  const safe = value => {
    let text = String(value ?? "");
    if (typeof value === "string" && /^\s*[=+@-]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const url = URL.createObjectURL(new Blob([rows.map(row => row.map(safe).join(",")).join("\r\n")], {type: "text/csv"}));
  const a = element("a");
  a.href = url;
  a.download = name + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function resultTable(title, bands, columns, rows, pinned = null) {
  const wrap = element("div", null, "result-table-scroll");
  const grid = element("table", null, "result-grid");
  const head = grid.createTHead();
  if (bands.length) {
    const tr = head.insertRow();
    bands.forEach(([label, count], i) => {
      const th = element("th", label, "result-band band-" + i);
      th.colSpan = count;
      th.scope = "colgroup";
      tr.append(th);
    });
  }
  const headings = head.insertRow();
  const body = grid.createTBody();
  let order = {index: -1, direction: 1};
  const from = (row, col) => Array.isArray(row[col]) ? row[col][0] : row[col];
  function sorted() {
    if (order.index < 0) return rows;
    const pick = row => from(row, order.index);
    return [...rows].sort((a, b) => {
      const av = pick(a), bv = pick(b);
      if (av == null || bv == null) return +(av == null) - +(bv == null);
      return order.direction * (typeof av === "number" && typeof bv === "number" ?
        av - bv : String(av).localeCompare(bv, undefined, {numeric: true}));
    });
  }
  function paint() {
    body.replaceChildren();
    for (const row of pinned ? [pinned, ...sorted()] : sorted()) {
      const tr = body.insertRow();
      if (row === pinned) tr.className = "result-baseline";
      row.forEach((cell, i) => {
        const td = tr.insertCell();
        td.append((Array.isArray(cell) ? cell[1] : cell) ?? "—");
        if (i === 0) td.classList.add("result-first");
      });
    }
  }
  columns.forEach((label, index) => {
    const th = element("th");
    th.scope = "col";
    th.append(trialButton(label + " ⇅", () => {
      order = {index, direction: order.index === index ? -order.direction : index ? -1 : 1};
      for (const h of headings.cells) h.removeAttribute("aria-sort");
      th.setAttribute("aria-sort", order.direction === 1 ? "ascending" : "descending");
      paint();
    }, "sort-column"));
    headings.append(th);
  });
  paint();
  wrap.append(grid);
  if (!rows.length && !pinned) wrap.append(element("p", "No matching data.", "empty"));
  return resultCard(title, wrap, trialButton("↓ Export table", () => {
    const exportRows = pinned ? [pinned, ...sorted()] : sorted();
    resultCSV(title.toLowerCase().replace(/[^a-z0-9]+/g, "-"), [columns, ...exportRows.map(row => row.map((_, i) => from(row, i)))]);
  }, "result-ghost"));
}

function resultMeter(a, b) {
  const rate = b ? a / b : null;
  const box = element("div", null, "result-meter");
  box.append(element("span", rate == null ? "—" : percent(100 * rate)));
  if (rate != null) {
    const progress = element("progress");
    progress.max = 1;
    progress.value = rate;
    progress.title = number(a) + " / " + number(b);
    box.append(progress);
  }
  return [rate, box];
}

function resultCountLink(value, action) {
  return [value, value ? trialButton(number(value), action, "table-link") : "0"];
}

function resultAccounts(data, qualityOnly = false) {
  const scope = row => row.owner
    ? {owner: row.owner, folder: row.value, source: "supplier"}
    : {owner: row.value || null, source: row.value ? "account" : null};
  const count = (row, n, cohort) => resultCountLink(n, () =>
    resultUpdate({...scope(row), tab: "browse", cohort, offset: null, band: null, outcome: null}));
  const asRow = row => {
    const label = row.value || "Overall";
    const button = row.value ? trialButton(label, () => row.owner
      ? resultDrill({...scope(row), cohort: "all"})
      : resultUpdate({owner: row.value, source: null, tab: "accounts", band: null, outcome: null, offset: null}), "table-link") : label;
    const name = [label, button];
    const ladder = [row.ladder_pass, number(row.ladder_pass) + " / " + number(row.ladder_assessed)];
    const tiers = ["P0", "P1", "P2"].map(k => resultMeter(...row.tiers[k]));
    const mixed = [row.rollout_pass, number(row.rollout_pass) + " / " + number(row.rollout_assessed)];
    const gate = [count(row, row.evaluated, "evaluated"), count(row, row.dual, "dual"), resultMeter(row.dual, row.evaluated)];
    if (qualityOnly) return [name, count(row, row.versions, "all"), ladder, ...tiers, mixed, ...gate];
    return [name, count(row, row.versions, "all"), [row.trials, number(row.trials)], resultMeter(row.full, row.trials),
      ...["steps", "tokens", "job_seconds"].map(k => [row.usage[k], resultValue(k, row.usage[k])]),
      ladder, ...tiers, mixed, ...gate];
  };
  const quality = ["Ladder PASS", "P0 clean", "P1 clean", "P2 clean", "Mixed / assessed", "Both assessed", "Dual pass", "Dual-pass rate"];
  const bands = [[qualityOnly ? "Population" : "Tasks and rollouts", qualityOnly ? 2 : 7],
    ["Ladder review", 4], ["Acceptance", 4]];
  const columns = qualityOnly ? ["Account", "Versions", ...quality] :
    ["Account", "Versions", "Graded", "Full reward", "Avg. steps", "Avg. tokens", "Avg. time", ...quality];
  const result = element("div", null, "result-stack");
  result.append(resultTable(qualityOnly ? "Review and acceptance by account" : "Account breakdown",
    bands, columns, data.accounts.map(asRow), asRow(data.overall)));
  if (data.supplier_batches?.length) {
    const table = resultTable("Data supplier batches", bands, ["Batch / owner", ...columns.slice(1)],
      data.supplier_batches.map(row => {
        const cells = asRow(row);
        const name = element("div", null, "result-supplier-name");
        name.append(cells[0][1], element("small", row.owner, "metadata"));
        cells[0] = [row.value + " / " + row.owner, name];
        return cells;
      }));
    result.append(element("p", "Supplier batches are included in Overall and listed separately from account rows.", "metadata"), table);
  }
  return result;

}

function resultCategories(data, params) {
  const isMethod = params.get("category") === "method";
  const chosen = isMethod ? "method" : "domain";
  const charts = element("div", null, "result-charts");
  for (const [key, rows] of isMethod ? [["method", data.methods], ["domain", data.domains]] :
    [["domain", data.domains], ["field", data.fields]]) {
    const holder = element("div", null, "result-chart-body");
    holder.append(resultPie(key, rows, () => {
      const dialog = byId("result-other");
      const items = rows.slice(8);
      byId("result-other-title").textContent = "Other " + resultGroup[key].toLowerCase() + " groups";
      byId("result-other-rows").replaceChildren(...items.map(row => trialButton(
        (row.name || "Unrecorded") + " · " + number(row.n), () => {
          dialog.close();
          resultDrill(row.name ? {[key]: row.name} : {missing: key});
        }, "table-link")));
      dialog.showModal();
    }));
    charts.append(resultCard(resultGroup[key] + " distribution", holder,
      trialButton("↓ CSV", () => resultCSV(key, [[resultGroup[key], "Versions"], ...rows.map(r => [r.name, r.n])]), "result-ghost")));
  }
  return [resultTabs({domain: "Domains and fields", method: "Task methods"}, chosen, category =>
    resultUpdate({category: category === "domain" ? null : category})), charts];
}

function resultBandLabel(bin, measure) {
  return resultValue(measure, bin.low) + (bin.high == null ? "+" : "–" + resultValue(measure, bin.high));
}

function resultTraceReport(data, params) {
  const m = params.get("measure") || "steps";
  const unit = params.get("unit") || "trial";
  const group = params.get("group") || "owner";
  const tools = element("div", null, "result-report-tools");
  tools.append(resultTabs(resultMeasure, m, measure => resultUpdate({measure, band: null, outcome: null})),
    resultTabs({trial: "Per trial", task: "Per task"}, unit, value => resultUpdate({unit: value, band: null, outcome: null})),
    resultSelect("Group by", "group", resultGroup, params, "owner"));
  const bins = data.bins;
  const labels = bins.map(bin => resultValue(m, bin.low));
  const go = (index, outcome = null) => resultDrill({band: index, outcome, measure: m, unit});
  const charts = element("div", null, "result-charts");
  const stacked = m !== "mean" && unit === "trial";
  const values = bins.map(b => stacked ? [b.wins, b.n - b.wins] : [b.n]);
  const max = Math.max(4, ...bins.map(b => 4 * Math.ceil(b.n / 4)));
  const countChart = resultPlot({title: resultMeasure[m] + " distribution", labels, maximum: max, bars: values, action: index => go(index)});
  const rates = resultPlot({title: "Full-reward rate by interval", labels, maximum: 1, points: bins.map(b => b.graded ? b.wins / b.graded : null),
    action: index => go(index), format: v => percent(v * 100)});
  const chartBody = (caption, svg) => {
    const el = element("div", null, "result-chart-body");
    el.append(element("p", caption, "metadata"), svg);
    return el;
  };
  charts.append(resultCard(resultMeasure[m] + " distribution",
    chartBody(stacked ? "Blue · Full reward    Orange · Other or unscored" : "Count of task versions", countChart)),
    resultCard("Full-reward rate by interval", chartBody("Full rewards / scored trials in each interval", rates)));
  const statRow = item => {
    const label = item.name || "Unrecorded";
    return item.n == null ? [label, "0", "—", "—", "—", "—", "—", "—"] :
      [label, [item.n, number(item.n)], ...["mean", "median"].map(k => [item[k], resultValue(m, item[k])]),
        [item.p75-item.p25, resultValue(m, item.p25) + " – " + resultValue(m, item.p75)],
        ...["p90", "max"].map(k => [item[k], resultValue(m, item[k])]), resultMeter(item.wins, item.graded)];
  };
  const [overall, ...groups] = data.breakdown;
  const total = bins.reduce((sum, b) => sum + b.n, 0);
  const intervals = resultTable("Interval details", [], ["Interval", "Samples", "Share", "Full rewards", "Other scored", "Full-reward rate"],
    bins.map((b, i) => [resultBandLabel(b, m), resultCountLink(b.n, () => go(i)), resultMeter(b.n, total),
      resultCountLink(b.wins, () => go(i, "full")), resultCountLink(b.graded - b.wins, () => go(i, "other")), resultMeter(b.wins, b.graded)]));
  return [tools, charts, resultTable(resultMeasure[m] + " by " + resultGroup[group].toLowerCase(), [],
    ["Group", "Samples", "Mean", "Median", "Middle 50%", "P90", "Maximum", "Full-reward rate"],
    groups.map(statRow), statRow({...overall, name: "Overall"})), intervals];
}

function resultRelationship(data, params) {
  const x = params.get("x") || "steps", y = params.get("y") || "tokens";
  const mode = params.get("mode") || "pair";
  const unit = params.get("unit") || "trial";
  const group = params.get("group") || "domain", rowBy = params.get("row_by") || "owner";
  const tools = element("div", null, "result-report-tools");
  tools.append(resultTabs({pair: "Metric relationships", cross: "Cross analysis"}, mode, value => resultUpdate({mode: value})));
  if (mode === "cross") {
    tools.append(resultSelect("Rows", "row_by", resultGroup, params, "owner"),
      resultSelect("Columns", "group", resultGroup, params, "domain"));
    const rows = data.rows.map(row => [row.name || "Unrecorded", ...row.cells.map((c, i) => {
      if (!c.versions) return [null, "—"];
      const value = c.evaluated ? c.dual / c.evaluated : null;
      const column = data.columns[i];
      const btn = trialButton(value == null ? "—" : percent(value * 100), () => resultDrill({
        cohort: "evaluated", [rowBy]: row.name || null, [group]: column || null,
        missing: !row.name ? rowBy : !column ? group : null,
      }), "result-heat");
      if (value != null) btn.style.backgroundColor = "rgb(56 94 218 / " + (.08 + value * .25) + ")";
      btn.title = number(c.dual) + " / " + number(c.evaluated) + " dual pass";
      btn.append(element("small", number(c.dual) + " / " + number(c.evaluated)));
      // A cell with two missing dimensions cannot be expressed by one missing filter.
      if ((!row.name && !column && rowBy !== group) || !c.evaluated) btn.disabled = true;
      return [value, btn];
    })]);
    return [tools, resultTable("Dual-pass rate · " + resultGroup[rowBy] + " × " + resultGroup[group], [],
      [resultGroup[rowBy], ...data.columns.map(v => v || "Unrecorded")], rows)];
  }
  const usage = {steps: "Agent steps", tokens: "Total tokens", job_seconds: "Execution time"};
  tools.append(resultSelect("X", "x", usage, params, "steps"), trialButton("⇄", () =>
    resultUpdate({x: y, y: x}), "result-ghost"), resultSelect("Y", "y", usage, params, "tokens"),
    resultTabs({trial: "Per trial", task: "Per task"}, unit, value => resultUpdate({unit: value})));
  const plots = element("div", null, "result-charts");
  const panel = (caption, plot) => {
    const el = element("div", null, "result-chart-body");
    el.append(element("p", caption, "metadata"), plot);
    return el;
  };
  plots.append(resultCard("X  " + usage[x] + "    Y  " + usage[y],
    panel(number(data.points.length) + " plotted / " + number(data.n) + " paired samples",
      resultPlot({title: usage[x] + " versus " + usage[y], scatter: data.points, xMax: data.x.max || 1,
        maximum: data.y.max || 1, xFormat: v => resultValue(x, v), format: v => resultValue(y, v)}))),
    resultCard("Mean " + usage[y].toLowerCase() + " by X interval", panel("All paired samples contribute to the interval means",
      resultPlot({title: "Binned means", labels: data.trend.map(b => resultValue(x, b.low)),
        points: data.trend.map(b => b.mean), maximum: Math.max(1, ...data.trend.map(b => b.mean || 0)),
        format: v => resultValue(y, v)}))));
  const fit = data.fit, desc = element("div", null, "result-charts");
  for (const [name, stat] of [[x, data.x], [y, data.y]]) {
    const el = element("dl", null, "result-describe");
    for (const [key, label] of Object.entries({mean: "Mean", sd: "Sample SD", min: "Minimum", p25: "P25",
      median: "Median", p75: "P75", p95: "P95", max: "Maximum"})) {
      const div = element("div");
      div.append(element("dt", label), element("dd", resultValue(name, stat[key])));
      el.append(div);
    }
    desc.append(resultCard(usage[name], el));
  }
  return [tools, plots, resultTable("Correlation and linear regression", [["Sample", 2], ["Correlation", 3], ["Linear fit", 5]],
    ["Scope", "Paired samples", "Pearson r", "Spearman ρ", "Kendall τ-b", "R²", "Slope (Y/X)", "Intercept (Y)", "MAE (Y)", "RMSE (Y)"],
    [["Overall", [data.n, number(data.n)], ...["r", "spearman", "kendall", "r2", "slope", "intercept", "mae", "rmse"].map(k => [fit[k], number(fit[k], resultDecimal)])]]), desc];
}

function resultQuality(data) {
  const overall = data.overall, cards = element("div", null, "totals");
  for (const key of ["P0", "P1", "P2"]) {
    const [clean, assessed] = overall.tiers[key];
    cards.append(card(key + " · zero failures", resultRate(clean, assessed), number(clean) + " / " + number(assessed) + " Ladder versions"));
  }
  cards.append(card("Ladder PASS", resultRate(overall.ladder_pass, overall.ladder_assessed),
    number(overall.ladder_pass) + " / " + number(overall.ladder_assessed) + " assessed"));
  return [cards, element("p", "Tier coverage counts versions with recorded failure totals. Ladder PASS allows up to two P1 failures and requires zero P0 failures.", "metadata"), resultAccounts(data, true)];
}
