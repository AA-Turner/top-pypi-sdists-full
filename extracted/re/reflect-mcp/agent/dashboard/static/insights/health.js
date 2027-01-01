/* health.js — Health gauge renderer for /insights
 *
 * Expects window.__healthData (injected by the server) with shape:
 *   { score, formula, status_label, cpu_pct, mem_used_pct, load1,
 *     swap_used_pct, disk_root_pct, disk_mnt_pct,
 *     ts_history, score_history, incidents, wakes, error }
 */
(function () {
  'use strict';

  var data = window.__healthData || {};
  if (data.error) {
    var el = document.getElementById('h-error');
    if (el) el.style.display = '';
    return;
  }

  var score = data.score || 0;

  // ── hero gauge (semicircle arc) ────────────────────────────────────────────
  function renderHeroGauge() {
    var arc = document.getElementById('h-arc');
    var num = document.getElementById('h-score-num');
    var statusEl = document.getElementById('h-status');
    if (!arc) return;

    // Semicircle: total arc length ~251.3 (π × r = π × 80)
    var totalLen = 251.3;
    var filled = totalLen * (score / 100);
    var offset = totalLen - filled;
    arc.setAttribute('stroke-dashoffset', offset.toFixed(1));

    // Color: green ≥85, yellow ≥65, orange ≥40, red <40
    var color;
    if (score >= 85) color = 'var(--ok)';
    else if (score >= 65) color = 'var(--warn)';
    else if (score >= 40) color = '#e65c00';
    else color = 'var(--bad)';
    arc.setAttribute('stroke', color);

    if (num) num.textContent = score;
    if (statusEl) {
      statusEl.textContent = data.status_label || 'Good';
      statusEl.style.color = color;
    }
  }

  // ── sub-gauge (donut) ──────────────────────────────────────────────────────
  // circumference = 2π×26 ≈ 163.4
  var CIRC = 163.4;

  function renderSubGauge(svgId, valPct, maxPct, labelId, valLabel) {
    var svg = document.getElementById(svgId);
    if (!svg) return;
    var pct = Math.max(0, Math.min(100, valPct / maxPct * 100));
    var filled = CIRC * pct / 100;
    var offset = CIRC - filled;
    var circle = svg.querySelector('circle.sg-fill');
    if (circle) {
      circle.setAttribute('stroke-dashoffset', offset.toFixed(1));
      var color = pct > 85 ? 'var(--bad)' : pct > 65 ? 'var(--warn)' : 'var(--ok)';
      circle.setAttribute('stroke', color);
    }
    var textEl = svg.querySelector('text');
    if (textEl) {
      textEl.textContent = formatVal(valPct, maxPct);
    }
    var lbl = document.getElementById(labelId);
    if (lbl) {
      lbl.textContent = valLabel;
      var pctN = pct;
      lbl.style.color = pctN > 85 ? 'var(--bad)' : pctN > 65 ? 'var(--warn)' : 'var(--ok)';
    }
  }

  function formatVal(v, max) {
    if (max === 100) return (v || 0).toFixed(0) + '%';
    return (v || 0).toFixed(1);
  }

  function loadLabel(load1) {
    var ncpu = data._ncpu || 1;
    if (load1 > 2 * ncpu) return 'High';
    if (load1 > ncpu) return 'Elevated';
    return 'Low';
  }

  function memLabel(pct) {
    return pct > 85 ? 'High' : pct > 70 ? 'Elevated' : 'Good';
  }

  // ── health score history chart ─────────────────────────────────────────────
  function renderHistory() {
    var svg = document.getElementById('h-hist');
    if (!svg) return;
    var ts = data.ts_history || [];
    var scores = data.score_history || [];
    var N = ts.length;
    if (N < 2) { svg.innerHTML = ''; return; }
    var W = 400, H = 60;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('preserveAspectRatio', 'none');

    var pts = scores.map(function (v, i) {
      var x = (i / (N - 1)) * W;
      var y = H - ((v - 40) / 60) * H;
      return x.toFixed(1) + ',' + Math.max(0, y).toFixed(1);
    }).join(' ');

    var wakes = data.wakes || [];
    var t0 = ts[0], t1 = ts[N - 1];
    var span = t1 - t0 || 1;
    var wakeLines = wakes.map(function (wk) {
      var x = ((wk.ts - t0) / span * W).toFixed(1);
      return '<line x1="' + x + '" y1="0" x2="' + x + '" y2="' + H +
             '" stroke="var(--warn)" stroke-width="1" stroke-dasharray="3,2" opacity=".7"/>';
    }).join('');

    svg.innerHTML =
      '<defs><linearGradient id="hg" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="var(--ok)" stop-opacity=".3"/>' +
      '<stop offset="100%" stop-color="var(--ok)" stop-opacity=".02"/>' +
      '</linearGradient></defs>' +
      '<path d="M0,' + H + ' L' + pts + ' L' + W + ',' + H + ' Z" fill="url(#hg)"/>' +
      '<polyline points="' + pts + '" fill="none" stroke="var(--ok)" stroke-width="2"/>' +
      wakeLines;

    // x-axis labels
    var xAxis = document.getElementById('h-time-row');
    if (xAxis && N > 0) {
      var count = 4;
      var labels = [];
      for (var i = 0; i < count; i++) {
        var idx = Math.round(i * (N - 1) / (count - 1));
        var d = new Date(ts[idx] * 1000);
        var hh = d.getHours().toString().padStart(2, '0');
        var mm = d.getMinutes().toString().padStart(2, '0');
        labels.push(i === count - 1 ? 'now' : hh + ':' + mm);
      }
      xAxis.innerHTML = labels.map(function (l) { return '<span>' + l + '</span>'; }).join('');
    }
  }

  // ── incidents ──────────────────────────────────────────────────────────────
  function renderIncidents() {
    var container = document.getElementById('h-incidents');
    if (!container) return;
    var incidents = data.incidents || [];
    if (incidents.length === 0) {
      container.innerHTML =
        '<div class="incident" style="display:none"></div>';
      return;
    }
    container.innerHTML = incidents.map(function (inc) {
      var d = new Date(inc.ts * 1000);
      var timeStr = d.getHours().toString().padStart(2, '0') + ':' +
                    d.getMinutes().toString().padStart(2, '0');
      return (
        '<div class="incident">' +
        '<div class="incident-icon">' +
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none"' +
        ' stroke="var(--warn)" stroke-width="2" stroke-linecap="round">' +
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0' +
        ' 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>' +
        '<line x1="12" y1="9" x2="12" y2="13"/>' +
        '<line x1="12" y1="17" x2="12.01" y2="17"/>' +
        '</svg>' +
        '</div>' +
        '<div class="incident-body">' +
        '<div class="incident-title">' + escHtml(inc.title) + ' at ' + timeStr + '</div>' +
        '<div class="incident-sub">' + escHtml(inc.sub) + '</div>' +
        '</div>' +
        '</div>'
      );
    }).join('');
  }

  function escHtml(s) {
    return String(s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function renderAll() {
    renderHeroGauge();
    renderSubGauge('sg-cpu',  data.cpu_pct || 0,       100, 'sg-cpu-lbl',  (data.cpu_pct || 0).toFixed(0) + '%');
    renderSubGauge('sg-mem',  data.mem_used_pct || 0,  100, 'sg-mem-lbl',  memLabel(data.mem_used_pct || 0));
    // Load: map to 0-100 using ncpu as the "full" point (2×ncpu = 100%)
    var ncpu = data._ncpu || 1;
    var loadPct = Math.min(100, (data.load1 || 0) / (ncpu * 2) * 100);
    renderSubGauge('sg-load', loadPct, 100, 'sg-load-lbl', loadLabel(data.load1 || 0));
    renderSubGauge('sg-net',  0, 100, 'sg-net-lbl', 'OK');  // placeholder
    renderHistory();
    renderIncidents();
  }

  window.addEventListener('load', renderAll);

})();
