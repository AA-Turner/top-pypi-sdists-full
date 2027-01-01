"use strict";

const resultPalette = ["#405ed2", "#10988c", "#f4aa40", "#8461d4", "#4598c7", "#df7c6e", "#456692", "#a863a5"];
const resultMeasure = {mean: "Mean reward", steps: "Agent steps", tokens: "Total tokens", job_seconds: "Execution time"};
const resultGroup = {owner: "Account", folder: "Folder", domain: "Domain", field: "Field", method: "Method",
  model: "Model", harness: "Harness", backend: "Backend"};
const resultDecimal = new Intl.NumberFormat("en-US", {maximumFractionDigits: 2});

function resultSvg(tag, attrs = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text != null) node.textContent = text;
  return node;
}

function resultValue(measure, value) {
  if (!Number.isFinite(value)) return "—";
  if (measure === "mean") return percent(value * 100);
  if (measure === "job_seconds") return number(value / 60, resultDecimal) + " min";
  if (measure === "tokens" && value >= 1e6) return number(value / 1e6, resultDecimal) + "M";
  if (measure === "tokens" && value >= 1000) return number(value / 1000, resultDecimal) + "k";
  return number(value, resultDecimal);
}

function resultChartAction(node, label, action) {
  node.append(resultSvg("title", {}, label));
  if (!action) return;
  node.setAttribute("tabindex", "0");
  node.setAttribute("role", "button");
  node.setAttribute("aria-label", label);
  node.classList.add("result-mark");
  node.onclick = action;
  node.onkeydown = event => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      action();
    }
  };
}

function resultPie(key, rows, expanded) {
  if (!rows.length) return element("p", "No tasks in this scope.", "empty");
  const total = rows.reduce((n, row) => n + row.n, 0);
  const visible = rows.slice(0, 8);
  const remainder = rows.slice(8);
  if (remainder.length) visible.push({name: "Others (" + remainder.length + ")", n: remainder.reduce((n, row) => n + row.n, 0), other: true});
  const layout = element("div", null, "result-pie-layout");
  const svg = resultSvg("svg", {viewBox: "0 0 224 224", "aria-label": resultGroup[key] + " distribution"});
  const legend = element("div", null, "result-pie-legend");
  let start = 0;
  visible.forEach((row, i) => {
    const color = row.other ? "#a5b3cb" : resultPalette[i % resultPalette.length];
    const part = row.n / total;
    const coord = t => [112 + 105 * Math.sin(t), 112 - 105 * Math.cos(t)];
    const end = start + part * Math.PI * 2;
    const shape = part === 1 ? resultSvg("circle", {cx: 112, cy: 112, r: 105, fill: color}) :
      resultSvg("path", {d: "M112,112 L" + coord(start) + " A105,105 0 " + +(part > .5) + " 1 " + coord(end) + " Z",
        fill: color, stroke: "white", "stroke-width": 1.5});
    const action = () => row.other ? expanded() : resultDrill(row.name ? {[key]: row.name} : {missing: key});
    const label = row.name || "Unrecorded";
    resultChartAction(shape, label + " · " + number(row.n) + " · " + percent(100 * part), action);
    svg.append(shape);
    const button = trialButton("", action, "result-pie-entry");
    const dot = element("i");
    dot.style.backgroundColor = color;
    button.append(dot, element("span", label), element("b", number(row.n)), element("small", percent(100 * part)));
    legend.append(button);
    start = end;
  });
  layout.append(svg, legend);
  return layout;
}

function resultPlot({title, labels = [], maximum = 1, format = v => number(v), bars, points, scatter, xMax = 1, xFormat = format, action}) {
  const [left, right, top, bottom] = [57, 538, 16, 191];
  const svg = resultSvg("svg", {viewBox: "0 0 554 232", "aria-label": title});
  maximum = Math.max(maximum, Number.EPSILON);
  const y = v => bottom - (bottom - top) * v / maximum;
  const width = (right - left) / (labels.length || 1);
  const cx = i => left + width * (i + .5);
  for (let i = 0; i <= 4; i++) {
    const val = maximum * i / 4;
    const yy = y(val);
    svg.append(resultSvg("line", {x1: left, x2: right, y1: yy, y2: yy, class: "result-gridline"}),
      resultSvg("text", {x: left - 8, y: yy + 3, "text-anchor": "end"}, format(val)));
  }
  if (scatter) {
    for (let i = 0; i <= 4; i++) {
      const px = left + (right - left) * i / 4;
      svg.append(resultSvg("line", {x1: px, x2: px, y1: top, y2: bottom, class: "result-gridline"}),
        resultSvg("text", {x: px, y: bottom + 20, "text-anchor": "middle"}, xFormat(xMax * i / 4)));
    }
    for (const [a,b] of scatter) svg.append(resultSvg("circle",
      {cx: left + a / xMax * (right - left), cy: y(b), r: 2.7, fill: resultPalette[0], opacity: .43}));
  }
  labels.forEach((label, i) => {
    if (i % Math.ceil(labels.length / 9) === 0)
      svg.append(resultSvg("text", {x: cx(i), y: bottom + 19, "text-anchor": "middle"}, label));
    if (!bars) return;
    const values = bars[i];
    let sum = 0;
    const group = resultSvg("g");
    values.forEach((value, j) => {
      if (value > 0) group.append(resultSvg("rect", {x: cx(i) - width * .33,
        y: y(sum + value), width: width * .66, height: y(sum) - y(sum + value),
        rx: 1.6, fill: j ? "#ed8969" : resultPalette[0]}));
      sum += value;
    });
    if (sum) resultChartAction(group, label + " · " + number(sum) + " samples", action && (() => action(i)));
    svg.append(group);
  });
  let previous = null;
  points?.forEach((value, i) => {
    if (!Number.isFinite(value)) { previous = null; return; }
    const pos = [cx(i), y(value)];
    if (previous) svg.append(resultSvg("line", {x1: previous[0], y1: previous[1], x2: pos[0], y2: pos[1],
      stroke: resultPalette[0], "stroke-width": 2.1}));
    const dot = resultSvg("circle", {cx: pos[0], cy: pos[1], r: 4, fill: resultPalette[0]});
    resultChartAction(dot, labels[i] + " · " + format(value), action && (() => action(i)));
    svg.append(dot);
    previous = pos;
  });
  return svg;
}
