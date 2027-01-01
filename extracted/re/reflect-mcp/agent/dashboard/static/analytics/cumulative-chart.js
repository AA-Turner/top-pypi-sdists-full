/**
 * @scry.entry
 * id: code.analytics-cumulative-chart~066f56f8
 * kind: code
 * status: active
 * weight: 0.6
 * tags: ["topic:analytics", "analytics", "topic:dashboard", "dashboard", "cumulative-spend", "subscription"]
 * summary: >
 *   Cumulative tab chart on /analytics (?view=cumulative). Hand-rolled SVG:
 *   a solid running-total line of month-to-date API-price spend and a
 *   dashed trend line: least squares on cumulative spend (sampled hourly)
 *   from month start to an adjustable cutoff date, extended to month end
 *   and labelled with its basis ("trend from Dec 1-7"). The cutoff
 *   (default 2026-12-07, end of day local time, stored in localStorage
 *   reflect.analytics.cumulativeCutoff) is set with the date input
 *   #cc-cutoff or by dragging the handle on the vertical cutoff rule. A
 *   cutoff before the month start fits the whole range. Crosshair popover
 *   shows date-time (local), spend, trend and above/below-trend ratio; the
 *   measured subscription capacity stays as a stat tile and in the note.
 *   Reads ACD from app.py (analytics_cumulative_data). Also:
 *   cumulative-chart.js, initCumulativeChart, cc-svg, cc-popover, cc-cut,
 *   cc-trend, trendline, projection, linear regression, extra usage
 *   credits excluded, overage period, Max $200 capacity.
 * rationale: >
 *   The originator's spend after about Dec 7 includes extra usage credits;
 *   a trend fitted only to the normal period projects the month more
 *   accurately than a straight ramp from month start.
 * applies: changing the Cumulative analytics tab, moving the trend cutoff, debugging the cumulative crosshair or trend projection
 * seeded_questions:
 *   - "How does the cumulative spend chart compute its trend line?"
 *   - "Where is the analytics trend cutoff stored?"
 *   - "cumulative-chart.js trend cutoff drag least squares"
 * @scry.entry.end
 */
(function (global) {
  'use strict';

  var PAD = { l: 62, r: 14, t: 14, b: 34 };
  var LINE = '#2563eb';
  var MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  var _acd = null;

  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

  function money(v) {
    if (v >= 1000) return '$' + Math.round(v).toLocaleString('en-US');
    return '$' + v.toFixed(2);
  }

  function axisMoney(v) {
    if (v >= 1000) return '$' + (v / 1000).toFixed(v % 1000 === 0 ? 0 : 1) + 'k';
    return '$' + Math.round(v);
  }

  // Days and clock times are in the browser's zone, the zone the server
  // cuts the month in (the rtz cookie).
  function local(ms) { return new Date(ms); }
  function two(n) { return (n < 10 ? '0' : '') + n; }

  function fmtDate(ms) {
    var d = local(ms);
    return MON[d.getMonth()] + ' ' + d.getDate();
  }

  function fmtDateTime(ms) {
    var d = local(ms);
    return fmtDate(ms) + ', ' + two(d.getHours()) + ':' + two(d.getMinutes());
  }

  function niceStep(range, n) {
    if (range <= 0) return 1;
    var rough = range / n, mag = Math.pow(10, Math.floor(Math.log10(rough))), x = rough / mag;
    return (x <= 1 ? 1 : x <= 2 ? 2 : x <= 5 ? 5 : 10) * mag;
  }

  /** 'YYYY-MM-DD' -> epoch ms of the end of that day, local time. */
  function cutoffMs(dateStr) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateStr || '');
    if (!m) return null;
    return new Date(+m[1], +m[2] - 1, +m[3] + 1).getTime();
  }

  /** epoch ms -> 'YYYY-MM-DD' of the local day whose end is nearest. */
  function nearestDayEnd(ms) {
    var d = local(ms - 43200000);
    return d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate());
  }

  /**
   * Least-squares line through cumulative spend, sampled hourly from the
   * month start to min(cutoff, now). When the cutoff falls at or before
   * the month start, the whole visible range is fitted instead.
   * Returns {a, b, from, to, fallback} with value(ms) = a + b*(ms - from),
   * or null when there is under an hour of data.
   */
  function fitTrend(acd, cutMs) {
    var t0 = acd.month_start_ms, end = acd.now_ms, fallback = false;
    if (cutMs === null || cutMs === undefined || cutMs <= t0) fallback = true;
    else end = Math.min(cutMs, acd.now_ms);
    if (end - t0 < 3600000) return null;
    var n = 0, sx = 0, sy = 0, sxx = 0, sxy = 0;
    for (var t = t0; t <= end + 1; t += 3600000) {
      var xh = (t - t0) / 3600000, v = spendAt(acd, t);
      n++; sx += xh; sy += v; sxx += xh * xh; sxy += xh * v;
    }
    var den = n * sxx - sx * sx;
    if (n < 2 || den === 0) return null;
    var bh = (n * sxy - sx * sy) / den, a = (sy - bh * sx) / n;
    return { a: a, b: bh / 3600000, from: t0, to: end, fallback: fallback };
  }

  function trendAt(fit, ms) {
    if (!fit) return null;
    return Math.max(0, fit.a + fit.b * (ms - fit.from));
  }

  function trendLabel(fit) {
    var last = local(fit.to - 1);
    return 'trend from ' + fmtDate(fit.from) + '-' + last.getDate() +
      (fit.fallback ? ' (whole range)' : '');
  }

  var CUT_KEY = 'reflect.analytics.cumulativeCutoff';
  var CUT_DEFAULT = '2026-12-07';
  function loadCutoff() {
    try { var v = localStorage.getItem(CUT_KEY); if (cutoffMs(v) !== null) return v; } catch (e) {}
    return CUT_DEFAULT;
  }
  function saveCutoff(v) { try { localStorage.setItem(CUT_KEY, v); } catch (e) {} }
  var _cut = CUT_DEFAULT;
  var _fitMemo = { acd: null, cut: null, fit: null };
  function fitNow(acd) {
    if (_fitMemo.acd !== acd || _fitMemo.cut !== _cut) {
      _fitMemo = { acd: acd, cut: _cut, fit: fitTrend(acd, cutoffMs(_cut)) };
    }
    return _fitMemo.fit;
  }

  /** Spend at time ms: linear between the hourly cumulative points. */
  function spendAt(acd, ms) {
    var p = acd.points || [];
    if (!p.length) return 0;
    if (ms <= p[0][0]) return p[0][1];
    for (var i = 1; i < p.length; i++) {
      if (ms <= p[i][0]) {
        var a = p[i - 1], b = p[i], f = (ms - a[0]) / Math.max(b[0] - a[0], 1);
        return a[1] + f * (b[1] - a[1]);
      }
    }
    return p[p.length - 1][1];
  }

  function tokens() {
    var st = getComputedStyle(document.documentElement);
    function g(n, d) { return (st.getPropertyValue(n) || '').trim() || d; }
    return { mu: g('--muted', '#5b7085'), ln: g('--line', '#d6e0e8'), ink: g('--ink', '#1a2535'),
      bg: g('--card', '#ffffff') };
  }

  function geom(container) {
    var wrap = container.querySelector('#cc-plot-wrap');
    var W = wrap.clientWidth || 400;
    var maxH = Math.round(window.innerHeight * 0.55);
    var H = Math.max(200, Math.min(Math.round(W * 0.45), maxH));
    return { wrap: wrap, W: W, H: H, iW: W - PAD.l - PAD.r, iH: H - PAD.t - PAD.b };
  }

  function render(container, acd) {
    var g = geom(container), svg = container.querySelector('#cc-svg');
    g.wrap.style.height = g.H + 'px';
    svg.setAttribute('viewBox', '0 0 ' + g.W + ' ' + g.H);
    svg.setAttribute('width', g.W);
    svg.setAttribute('height', g.H);
    var tk = tokens();
    var t0 = acd.month_start_ms, t1 = acd.month_end_ms;
    var fit = fitNow(acd), proj = trendAt(fit, t1);
    var maxY = Math.max(acd.total || 0, proj || 0);
    if (maxY <= 0) {
      svg.innerHTML = '<text x="' + g.W / 2 + '" y="' + g.H / 2 + '" text-anchor="middle"' +
        ' font-size="13" fill="' + tk.mu + '">No spend recorded this month.</text>';
      return;
    }
    var step = niceStep(maxY, 4), plotMax = Math.ceil(maxY / step) * step;
    function x(ms) { return PAD.l + (ms - t0) / (t1 - t0) * g.iW; }
    function y(v) { return PAD.t + (1 - v / plotMax) * g.iH; }
    container._cc = { x: x, y: y, g: g };

    var s = '';
    for (var v = 0; v <= plotMax + 1e-9; v += step) {
      s += '<line x1="' + PAD.l + '" x2="' + (g.W - PAD.r) + '" y1="' + y(v).toFixed(1) +
        '" y2="' + y(v).toFixed(1) + '" stroke="' + tk.ln + '" stroke-width="0.5"/>' +
        '<text x="' + (PAD.l - 6) + '" y="' + (y(v) + 4).toFixed(1) + '" text-anchor="end"' +
        ' font-size="12" fill="' + tk.mu + '">' + axisMoney(v) + '</text>';
    }
    var days = Math.round((t1 - t0) / 86400000);
    var every = Math.max(1, Math.ceil(days / Math.max(2, Math.floor(g.iW / 70))));
    for (var dI = 0; dI < days; dI += every) {
      var ms = t0 + dI * 86400000;
      s += '<text x="' + x(ms).toFixed(1) + '" y="' + (g.H - PAD.b + 16) + '" text-anchor="middle"' +
        ' font-size="12" fill="' + tk.mu + '">' + fmtDate(ms) + '</text>';
    }
    var cm = cutoffMs(_cut), cutIn = !fit || fit.fallback ? false : cm > t0 && cm < t1;
    if (cutIn) {
      var cx = x(cm).toFixed(1);
      s += '<line id="cc-cut" x1="' + cx + '" x2="' + cx + '" y1="' + PAD.t + '" y2="' + (g.H - PAD.b) +
        '" stroke="' + tk.mu + '" stroke-opacity="0.8" stroke-width="1"/>';
    }
    if (fit) {
      var ya = trendAt(fit, t0), yb = proj;
      s += '<line id="cc-trend" x1="' + x(t0).toFixed(1) + '" y1="' + y(ya).toFixed(1) +
        '" x2="' + x(t1).toFixed(1) + '" y2="' + y(yb).toFixed(1) +
        '" stroke="' + tk.ink + '" stroke-opacity="0.7" stroke-width="1.5" stroke-dasharray="6,5"/>';
      s += '<circle cx="' + x(t1).toFixed(1) + '" cy="' + y(yb).toFixed(1) + '" r="3.5" fill="' + tk.ink + '"/>';
    }
    var pts = (acd.points || []).map(function (p) {
      return x(p[0]).toFixed(1) + ',' + y(p[1]).toFixed(1);
    }).join(' ');
    s += '<polyline id="cc-line" points="' + pts + '" fill="none" stroke="' + LINE +
      '" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>';
    if (fit) {
      // Drawn after the spend line, with a halo in the card colour, so it stays legible where they cross.
      s += '<text id="cc-trend-label" x="' + (x(t1) - 6).toFixed(1) + '" y="' + Math.max(PAD.t + 12, y(proj) - 10).toFixed(1) +
        '" text-anchor="end" font-size="12" fill="' + tk.mu + '" stroke="' + tk.bg +
        '" stroke-width="4" stroke-linejoin="round" paint-order="stroke">' + esc(trendLabel(fit)) + ': ' +
        money(proj) + '</text>';
    }
    s += '<g id="cc-xhair" style="display:none">' +
      '<line id="cc-xline" y1="' + PAD.t + '" y2="' + (g.H - PAD.b) + '" stroke="' + tk.mu +
      '" stroke-width="1" stroke-dasharray="3,3"/>' +
      '<circle id="cc-dot" r="4" fill="' + LINE + '"/>' +
      (fit ? '<circle id="cc-rdot" r="3.5" fill="' + tk.ink + '"/>' : '') + '</g>';
    s += '<rect id="cc-overlay" fill="transparent" x="' + PAD.l + '" y="' + PAD.t +
      '" width="' + g.iW + '" height="' + g.iH + '"/>';
    if (cutIn) {
      var hx = x(cm).toFixed(1), hy = PAD.t + 8;
      s += '<g id="cc-cut-handle" style="cursor:ew-resize;touch-action:none">' +
        '<rect x="' + (x(cm) - 16).toFixed(1) + '" y="' + PAD.t + '" width="32" height="' + g.iH +
        '" fill="transparent"/>' +
        '<rect x="' + (x(cm) - 5).toFixed(1) + '" y="' + (hy - 8) + '" width="10" height="16" rx="2"' +
        ' fill="' + tk.mu + '"/>' +
        '<line x1="' + (+hx - 1.5) + '" x2="' + (+hx - 1.5) + '" y1="' + (hy - 4) + '" y2="' + (hy + 4) +
        '" stroke="' + tk.ln + '" stroke-width="1"/>' +
        '<line x1="' + (+hx + 1.5) + '" x2="' + (+hx + 1.5) + '" y1="' + (hy - 4) + '" y2="' + (hy + 4) +
        '" stroke="' + tk.ln + '" stroke-width="1"/>' +
        '<title>Drag to move the trend cutoff</title></g>';
    }
    svg.innerHTML = s;
  }

  function show(container, acd, clientX) {
    var cc = container._cc; if (!cc) return;
    var svg = container.querySelector('#cc-svg'), rect = svg.getBoundingClientRect();
    var px = (clientX - rect.left) * (cc.g.W / rect.width);
    px = Math.max(PAD.l, Math.min(cc.g.W - PAD.r, px));
    var ms = acd.month_start_ms + (px - PAD.l) / cc.g.iW * (acd.month_end_ms - acd.month_start_ms);
    var future = ms > acd.now_ms;
    var spend = spendAt(acd, Math.min(ms, acd.now_ms)), ramp = trendAt(fitNow(acd), ms);
    container.querySelector('#cc-xhair').style.display = '';
    var xl = container.querySelector('#cc-xline');
    xl.setAttribute('x1', px.toFixed(1)); xl.setAttribute('x2', px.toFixed(1));
    var dot = container.querySelector('#cc-dot');
    dot.style.display = future ? 'none' : '';
    dot.setAttribute('cx', px.toFixed(1)); dot.setAttribute('cy', cc.y(spend).toFixed(1));
    var rdot = container.querySelector('#cc-rdot');
    if (rdot && ramp !== null) { rdot.setAttribute('cx', px.toFixed(1)); rdot.setAttribute('cy', cc.y(ramp).toFixed(1)); }
    var row = function (label, val, color, dashed) {
      return '<div style="display:flex;align-items:center;gap:6px">' +
        '<span style="display:inline-block;width:14px;border-top:2px ' + (dashed ? 'dashed' : 'solid') +
        ' ' + color + ';flex-shrink:0"></span><span style="flex:1">' + label + '</span>' +
        '<span style="font-weight:600">' + val + '</span></div>';
    };
    var html = '<div style="color:var(--muted);margin-bottom:2px">' + esc(fmtDateTime(ms)) + '</div>';
    if (!future) html += row('Spend', money(spend), LINE, false);
    if (ramp !== null) {
      html += row('Trend', money(ramp), 'var(--ink)', true);
      if (!future && ramp > 0) {
        var diff = spend - ramp;
        html += '<div style="margin-top:2px;font-weight:600">' + (diff >= 0 ? 'Above trend by ' : 'Below trend by ') +
          money(Math.abs(diff)) + ' (' + (spend / ramp).toFixed(1) + 'x)</div>';
      }
    }
    var pop = container.querySelector('#cc-popover');
    pop.innerHTML = html; pop.style.display = 'block';
    var wrapW = cc.g.wrap.clientWidth;
    var screenPx = px * (rect.width / cc.g.W);
    if (screenPx + 200 > wrapW) { pop.style.left = 'auto'; pop.style.right = (wrapW - screenPx + 8) + 'px'; }
    else { pop.style.right = 'auto'; pop.style.left = (screenPx + 8) + 'px'; }
  }

  function hide(container) {
    var g = container.querySelector('#cc-xhair'); if (g) g.style.display = 'none';
    var p = container.querySelector('#cc-popover'); if (p) p.style.display = 'none';
  }

  function stats(container, acd) {
    var el = container.querySelector('#cc-stats'); if (!el) return;
    var tile = function (label, val) {
      return '<div class="card" style="margin:0;padding:8px 10px"><div style="font-size:var(--f-xs);' +
        'color:var(--muted);text-transform:uppercase;letter-spacing:.05em">' + label + '</div>' +
        '<div style="font-size:18px;font-weight:700">' + val + '</div></div>';
    };
    var h = tile(esc(acd.month_label) + ' spend', money(acd.total || 0));
    var fit = fitNow(acd);
    if (fit) {
      var r = trendAt(fit, acd.now_ms);
      h += tile('Trend now', money(r));
      h += tile('Spend vs trend', r > 0 ? (acd.total / r).toFixed(1) + 'x' : '-');
      h += tile('Trend by month end', money(trendAt(fit, acd.month_end_ms)));
    }
    if (acd.capacity) h += tile('Subscription / month', money(acd.capacity.monthly_usd));
    el.innerHTML = h;
  }

  function note(container, acd) {
    var el = container.querySelector('#cc-note'); if (!el) return;
    var c = acd.capacity, h = '', fit = fitNow(acd);
    if (fit) {
      h = 'Dashed line: least-squares ' + esc(trendLabel(fit)) + ' (cumulative spend, sampled hourly, ' +
        (fit.fallback ? 'to ' + esc(fmtDateTime(fit.to)) : 'through the end of ' + esc(fmtDate(fit.to - 1))) +
        '), extended to month end. ' +
        (fit.fallback ? 'The cutoff is before this range, so the whole range is fitted. ' :
          'Spend after the cutoff is left out of the fit. ');
    }
    if (c) {
      h += 'Subscription capacity, measured week of ' + esc(fmtDate(Date.parse(c.week_start))) +
        ', ' + money(c.monthly_usd) + '/mo. ' + money(c.capacity_usd) + ' of claude-* wake spend from the weekly reset (' +
        esc(fmtDateTime(Date.parse(c.week_start))) + ') to the weekly-limit hit (' +
        esc(fmtDateTime(Date.parse(c.hit_at))) + '), x 30/7. Source: ' + esc(c.source) + '.';
    } else {
      h += 'No subscription capacity measured yet: no weekly-limit hit has been recorded. The proxy records ' +
        'rate-limit headers; the figure appears once a week reaches its limit.';
    }
    if (acd.pending && acd.pending.length) {
      var p = acd.pending[acd.pending.length - 1];
      h += ' Weekly limit hit at ' + esc(fmtDateTime(Date.parse(p.hit_at))) +
        '; it is measured 6 hours later, once in-flight wakes have recorded their cost.';
    }
    el.innerHTML = h;
  }

  function redraw(container) {
    stats(container, _acd); note(container, _acd); render(container, _acd);
  }

  function initCumulativeChart(acd) {
    var container = document.getElementById('cc-container');
    if (!container) return;
    _acd = acd;
    if (!acd || acd.error) {
      container.querySelector('#cc-svg').innerHTML = '<text x="50%" y="50%" text-anchor="middle"' +
        ' font-size="13" fill="var(--muted)">No data.</text>';
      return;
    }
    _cut = loadCutoff();
    var input = container.querySelector('#cc-cutoff');
    if (input) input.value = _cut;
    redraw(container);
    if (container._ccWired) return;
    container._ccWired = true;
    var svg = container.querySelector('#cc-svg');
    var dragging = false;
    function onHandle(t) { return t && t.closest && t.closest('#cc-cut-handle'); }
    function setCut(v) {
      if (cutoffMs(v) === null || v === _cut) return;
      _cut = v; saveCutoff(v);
      if (input && input.value !== v) input.value = v;
      redraw(container);
    }
    function dragTo(clientX) {
      var cc = container._cc; if (!cc) return;
      var rect = svg.getBoundingClientRect(), px = (clientX - rect.left) * (cc.g.W / rect.width);
      px = Math.max(PAD.l, Math.min(cc.g.W - PAD.r, px));
      var ms = _acd.month_start_ms + (px - PAD.l) / cc.g.iW * (_acd.month_end_ms - _acd.month_start_ms);
      var v = nearestDayEnd(ms);
      if (cutoffMs(v) <= _acd.month_start_ms) v = nearestDayEnd(_acd.month_start_ms + 86400000);
      if (cutoffMs(v) >= _acd.month_end_ms) v = nearestDayEnd(_acd.month_end_ms - 86400000);
      setCut(v);
    }
    if (input) input.addEventListener('change', function () { setCut(input.value || CUT_DEFAULT); });
    svg.addEventListener('pointerdown', function (e) {
      if (!onHandle(e.target)) return;
      dragging = true; hide(container); e.preventDefault();
    });
    window.addEventListener('pointermove', function (e) { if (dragging) { e.preventDefault(); dragTo(e.clientX); } });
    window.addEventListener('pointerup', function () { dragging = false; });
    window.addEventListener('pointercancel', function () { dragging = false; });
    svg.addEventListener('mousemove', function (e) { if (!dragging) show(container, _acd, e.clientX); });
    svg.addEventListener('mouseleave', function () { hide(container); });
    svg.addEventListener('touchstart', function (e) {
      e.preventDefault(); if (onHandle(e.target) || dragging) return;
      show(container, _acd, e.touches[0].clientX);
    }, { passive: false });
    svg.addEventListener('touchmove', function (e) {
      e.preventDefault(); if (dragging) return;
      show(container, _acd, e.touches[0].clientX);
    }, { passive: false });
    document.addEventListener('touchstart', function (e) { if (!container.contains(e.target)) hide(container); }, { passive: true });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') hide(container); });
    if (typeof ResizeObserver !== 'undefined') {
      new ResizeObserver(function () { render(container, _acd); }).observe(container.querySelector('#cc-plot-wrap'));
    }
  }

  global.initCumulativeChart = initCumulativeChart;
  global._ccSpendAt = spendAt;
  global._ccFitTrend = fitTrend;
  global._ccTrendAt = trendAt;
  global._ccCutoffMs = cutoffMs;
  global._ccNearestDayEnd = nearestDayEnd;
  global._ccTrendLabel = trendLabel;
})(window);
