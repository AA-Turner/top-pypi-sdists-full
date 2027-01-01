/**
 * pie-chart.js — Analytics Pie tab: donut chart of track spend share
 *
 * Reads ATD (global, same as track-chart.js — by-track series data).
 * Draws a hand-rolled SVG donut with top-8 tracks + Other.
 *
 * Public API:
 *   initPieChart(atd)   — call once; wires up the Pie tab container.
 *   renderPieChart()    — idempotent re-render; call after theme changes.
 */
(function (global) {
  'use strict';

  // ── Colors ──────────────────────────────────────────────────────────────
  // Must match track-chart.js so slice colors == line colors for same track.
  var COLORS = [
    '#2563eb', // blue
    '#dc2626', // red
    '#16a34a', // green
    '#d97706', // amber
    '#7c3aed', // violet
    '#0891b2', // cyan
    '#db2777', // pink
    '#65a30d', // lime
    '#6b7280', // gray  → Other
  ];

  function trackColor(t) {
    return COLORS[Math.min(t.color_idx, COLORS.length - 1)] || '#6b7280';
  }

  // ── State ───────────────────────────────────────────────────────────────
  var _hl = null;       // highlighted track name, or null = all visible
  var _tracks = [];     // current track list
  var _total = 0;       // sum of all track totals
  var _ro = null;       // ResizeObserver

  // ── Helpers ──────────────────────────────────────────────────────────────
  function esc(s) {
    var d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
  }

  function fmt$(n) {
    return '$' + (n || 0).toFixed(2);
  }

  function fmtPct(p) {
    return (p || 0).toFixed(1) + '%';
  }

  // ── Init ─────────────────────────────────────────────────────────────────
  function initPieChart(atd) {
    _tracks = (atd && atd.tracks) || [];
    _total = _tracks.reduce(function (s, t) { return s + (t.total || 0); }, 0);
    _hl = null;

    _render();

    // Redraw on container resize
    var el = document.getElementById('pc-donut-wrap');
    if (el && window.ResizeObserver) {
      if (_ro) { try { _ro.disconnect(); } catch (e) {} }
      _ro = new ResizeObserver(function () { _renderDonut(); });
      _ro.observe(el);
    }
  }

  // ── Full render ───────────────────────────────────────────────────────────
  function renderPieChart() {
    _render();
  }

  function _render() {
    _renderDonut();
    _renderLegend();
  }

  // ── Donut ─────────────────────────────────────────────────────────────────
  function _renderDonut() {
    var wrap = document.getElementById('pc-donut-wrap');
    var el = document.getElementById('pc-donut');
    if (!el) return;

    // Empty state
    if (!_tracks.length || _total === 0) {
      el.setAttribute('viewBox', '0 0 240 240');
      el.style.maxWidth = '240px';
      el.innerHTML = '<text x="120" y="120" text-anchor="middle"'
        + ' dominant-baseline="middle" font-size="13"'
        + ' fill="var(--muted)">No spend in range</text>';
      return;
    }

    var wrapW = wrap ? (wrap.getBoundingClientRect().width || 280) : 280;
    var size = Math.min(Math.max(wrapW, 160), 280);
    var cx = size / 2, cy = size / 2;
    var R = size * 0.42;   // outer radius
    var ri = size * 0.26;  // inner radius (donut hole)

    var angle = -Math.PI / 2;  // start at 12 o'clock
    var paths = '';

    _tracks.forEach(function (t) {
      var pct = t.total / _total;
      var sweep = pct * 2 * Math.PI;
      var end = angle + sweep;
      var large = sweep > Math.PI ? 1 : 0;
      var c0 = Math.cos(angle), s0 = Math.sin(angle);
      var c1 = Math.cos(end), s1 = Math.sin(end);

      // Outer arc from (angle) to (end), then inner arc back
      var d = 'M ' + (cx + R * c0).toFixed(2) + ',' + (cy + R * s0).toFixed(2)
        + ' A ' + R.toFixed(2) + ',' + R.toFixed(2) + ' 0 ' + large + ',1 '
        + (cx + R * c1).toFixed(2) + ',' + (cy + R * s1).toFixed(2)
        + ' L ' + (cx + ri * c1).toFixed(2) + ',' + (cy + ri * s1).toFixed(2)
        + ' A ' + ri.toFixed(2) + ',' + ri.toFixed(2) + ' 0 ' + large + ',0 '
        + (cx + ri * c0).toFixed(2) + ',' + (cy + ri * s0).toFixed(2) + ' Z';

      var dimmed = _hl !== null && _hl !== t.name;
      paths += '<path class="pc-slice" data-name="' + esc(t.name) + '" d="' + d + '"'
        + ' fill="' + trackColor(t) + '"'
        + ' opacity="' + (dimmed ? '0.18' : '1') + '"'
        + ' stroke="var(--card)" stroke-width="1.5"'
        + ' style="cursor:pointer;transition:opacity .15s"'
        + '/>';
      angle = end;
    });

    // Center label — total spend
    var fs1 = Math.round(size * 0.075);
    var fs2 = Math.round(size * 0.052);
    var label = _total < 0.01 ? '$0.00'
      : _total < 10 ? '$' + _total.toFixed(3)
      : _total < 100 ? '$' + _total.toFixed(2)
      : '$' + _total.toFixed(2);
    paths += '<text x="' + cx + '" y="' + (cy - fs2 * 0.3).toFixed(1) + '"'
      + ' text-anchor="middle" font-size="' + fs1 + '"'
      + ' font-weight="800" fill="var(--ink)">' + esc(label) + '</text>';
    paths += '<text x="' + cx + '" y="' + (cy + fs1 * 0.85).toFixed(1) + '"'
      + ' text-anchor="middle" font-size="' + fs2 + '"'
      + ' fill="var(--muted)">total</text>';

    el.setAttribute('viewBox', '0 0 ' + size + ' ' + size);
    el.style.maxWidth = size + 'px';
    el.style.display = 'block';
    el.style.margin = '0 auto';
    el.innerHTML = paths;

    // Slice click handlers
    el.querySelectorAll('.pc-slice').forEach(function (slice) {
      slice.addEventListener('click', function () {
        var nm = slice.getAttribute('data-name');
        _hl = (_hl === nm) ? null : nm;
        _render();
      });
    });
  }

  // ── Legend ────────────────────────────────────────────────────────────────
  function _renderLegend() {
    var el = document.getElementById('pc-legend');
    if (!el) return;

    if (!_tracks.length || _total === 0) {
      el.innerHTML = '';
      return;
    }

    el.innerHTML = _tracks.map(function (t) {
      var pct = _total > 0 ? (t.total / _total * 100) : 0;
      var dimmed = _hl !== null && _hl !== t.name;
      var hilite = _hl === t.name;
      return '<div class="pc-row" data-name="' + esc(t.name) + '"'
        + ' style="display:flex;align-items:center;gap:8px;padding:5px 8px;'
        + 'cursor:pointer;border-radius:var(--r-md);transition:opacity .15s;'
        + 'opacity:' + (dimmed ? '0.25' : '1') + ';'
        + (hilite ? 'background:var(--chip);' : '') + '">'
        + '<span style="flex-shrink:0;width:12px;height:12px;border-radius:3px;'
        + 'background:' + trackColor(t) + ';display:inline-block"></span>'
        + '<span style="flex:1;overflow:hidden;text-overflow:ellipsis;'
        + 'white-space:nowrap;font-size:var(--f-sm)">' + esc(t.name) + '</span>'
        + '<span style="font-weight:700;white-space:nowrap;font-size:var(--f-sm)'
        + ';margin-left:8px">' + fmt$(t.total) + '</span>'
        + '<span style="color:var(--muted);min-width:46px;text-align:right;'
        + 'white-space:nowrap;font-size:var(--f-sm)">' + fmtPct(pct) + '</span>'
        + '</div>';
    }).join('');

    el.querySelectorAll('.pc-row').forEach(function (row) {
      row.addEventListener('click', function () {
        var nm = row.getAttribute('data-name');
        _hl = (_hl === nm) ? null : nm;
        _render();
      });
    });
  }

  global.initPieChart = initPieChart;
  global.renderPieChart = renderPieChart;

})(window);
