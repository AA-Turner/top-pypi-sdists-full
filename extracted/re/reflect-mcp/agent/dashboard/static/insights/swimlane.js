/* swimlane.js — Swimlane chart renderer for /insights
 *
 * Expects window.__insightsData (injected by the server) with shape:
 *   { ts, cpu_pct, load1, load5, load15,
 *     mem_used_pct, mem_cache_pct, swap_used_pct,
 *     disk_root_pct, disk_mnt_pct,
 *     disk_reads_kb, disk_writes_kb,
 *     net_rx_kb, net_tx_kb, latest, wakes, range_key, error }
 *
 * All charts are hand-rolled SVG — no chart library.
 * Crosshair: hover/touch shows one vertical line across all lanes,
 * a dot on each line, and a popover with per-metric values + timestamp.
 * Uses the same overlay + crosshair-group pattern as track-chart.js.
 */
(function () {
  'use strict';

  var data = window.__insightsData || {};
  if (data.error) {
    var el = document.getElementById('sl-error');
    if (el) el.style.display = '';
    return;
  }

  var N = (data.ts || []).length;
  if (N === 0) {
    var nodata = document.getElementById('sl-nodata');
    if (nodata) nodata.style.display = '';
    return;
  }

  // ── Band metadata (cached for crosshair y-calculations) ────────────────────
  // svgId → { minVal, maxVal, H, color }
  var _bandMeta = {};

  // ── Wake color palette ──────────────────────────────────────────────────────
  var WAKE_COLORS = [
    '#1f5fb8','#2d9d8f','#8b6bbf','#b86a1a','#1a8a4a',
    '#a63030','#20639b','#5d4037','#4a148c','#1b5e20',
  ];
  var _trackColorMap = {};
  var _colorIdx = 0;
  function trackColor(track) {
    if (!_trackColorMap[track]) {
      _trackColorMap[track] = WAKE_COLORS[_colorIdx % WAKE_COLORS.length];
      _colorIdx++;
    }
    return _trackColorMap[track];
  }

  // ── Month names ─────────────────────────────────────────────────────────────
  var _MON = ['Jan','Feb','Mar','Apr','May','Jun',
              'Jul','Aug','Sep','Oct','Nov','Dec'];

  // ── Date/time formatting ────────────────────────────────────────────────────
  /**
   * Format a unix timestamp for the popover.
   * The browser's local time. To the second for 10s data
   * (range_key: 1h/6h/24h), to the minute for averaged data (7d/30d).
   * Exported via window.__slCrosshair for testability.
   */
  function formatTs(ts, rangeKey) {
    var d = new Date(ts * 1000);
    var mon = _MON[d.getMonth()];
    var day = d.getDate();
    var hh = d.getHours().toString().padStart(2, '0');
    var mm = d.getMinutes().toString().padStart(2, '0');
    var ss = d.getSeconds().toString().padStart(2, '0');
    var rk = rangeKey || (data.range_key || '6h');
    if (rk === '1h' || rk === '6h' || rk === '24h') {
      return mon + ' ' + day + ', ' + hh + ':' + mm + ':' + ss;
    }
    return mon + ' ' + day + ', ' + hh + ':' + mm;
  }

  // ── Nearest-index picker ────────────────────────────────────────────────────
  /**
   * Given a fraction [0,1] along the chart x-axis and the number of samples,
   * return the nearest sample index. Exported for testability.
   */
  function findNearestIdx(xFraction, n) {
    if (n <= 1) return 0;
    var idx = Math.round(xFraction * (n - 1));
    return Math.max(0, Math.min(n - 1, idx));
  }

  // ── Active wakes at timestamp ────────────────────────────────────────────────
  // Returns up to 5 {track, ts} objects: for each distinct track, the most
  // recent wake that started at or before `ts`. Sorted most-recent first.
  // Exported via window.__slCrosshair for testability.
  function wakesAtTs(ts) {
    var wakes = data.wakes || [];
    var byTrack = {};
    for (var i = 0; i < wakes.length; i++) {
      var wk = wakes[i];
      if (wk.ts <= ts) {
        if (!byTrack[wk.track] || wk.ts > byTrack[wk.track].ts) {
          byTrack[wk.track] = { track: wk.track, ts: wk.ts };
        }
      }
    }
    var result = [];
    for (var t in byTrack) result.push(byTrack[t]);
    result.sort(function (a, b) { return b.ts - a.ts; });
    return result.slice(0, 5);
  }

  // ── HTML escaping ───────────────────────────────────────────────────────────
  function escHtml(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  // ── x-axis labels ───────────────────────────────────────────────────────────
  function renderXAxis() {
    var el = document.getElementById('sl-xaxis-labels');
    if (!el || N === 0) return;
    var ts = data.ts;
    var count = Math.min(7, N);
    var labels = [];
    for (var i = 0; i < count; i++) {
      var idx = Math.round(i * (N - 1) / (count - 1));
      var d = new Date(ts[idx] * 1000);
      var hh = d.getHours().toString().padStart(2, '0');
      var mm = d.getMinutes().toString().padStart(2, '0');
      labels.push(i === count - 1 ? 'now' : hh + ':' + mm);
    }
    el.innerHTML = labels.map(function (l) {
      return '<span>' + l + '</span>';
    }).join('');
  }

  // ── wake row ────────────────────────────────────────────────────────────────
  function renderWakeRow() {
    var el = document.getElementById('wake-band');
    if (!el) return;
    var W = el.parentElement.clientWidth || 300;
    var H = 20;
    el.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    el.setAttribute('preserveAspectRatio', 'none');
    var wakes = data.wakes || [];
    var tsArr = data.ts;
    if (!tsArr || tsArr.length === 0) { el.innerHTML = ''; return; }
    var t0 = tsArr[0], t1 = tsArr[tsArr.length - 1];
    var span = t1 - t0 || 1;
    var markerContent = wakes.map(function (wk) {
      var x = ((wk.ts - t0) / span * W).toFixed(1);
      var col = trackColor(wk.track);
      // No inline text — track names live in the legend and crosshair popover
      return (
        '<rect x="' + (x - 1) + '" y="2" width="2" height="16"' +
        ' fill="' + col + '" rx="1"' +
        ' data-track="' + escHtml(wk.track) + '"' +
        ' data-ts="' + wk.ts + '"/>'
      );
    }).join('');
    // Crosshair group: vertical line only (no data dot on wake row)
    el.innerHTML = markerContent +
      '<g id="wake-band-xhair" class="sl-xhair-g" style="display:none">' +
      '<line id="wake-band-xl" x1="0" y1="0" x2="0" y2="' + H + '"' +
      ' stroke="var(--muted)" stroke-width="1"' +
      ' stroke-dasharray="3,2" opacity=".5"/>' +
      '</g>';
  }

  // ── wake legend ──────────────────────────────────────────────────────────────
  // Renders a flex-wrap legend row above the wake-band: one color swatch + name
  // + count per unique track in the visible range, sorted by count descending.
  function renderWakeLegend() {
    var el = document.getElementById('wake-legend');
    if (!el) return;
    var wakes = data.wakes || [];
    var tsArr = data.ts;
    if (wakes.length === 0 || !tsArr || tsArr.length === 0) {
      el.innerHTML = '';
      return;
    }
    var t0 = tsArr[0], t1 = tsArr[tsArr.length - 1];

    // Count wakes per track within the visible range
    var counts = {};
    for (var i = 0; i < wakes.length; i++) {
      var wk = wakes[i];
      if (wk.ts >= t0 && wk.ts <= t1) {
        counts[wk.track] = (counts[wk.track] || 0) + 1;
      }
    }

    var tracks = Object.keys(counts).sort(function (a, b) {
      return counts[b] - counts[a];
    });

    if (tracks.length === 0) { el.innerHTML = ''; return; }

    el.innerHTML = tracks.map(function (track) {
      var col = trackColor(track);
      var n   = counts[track];
      return (
        '<span class="wake-legend-item">' +
        '<span class="wake-legend-swatch" style="background:' + col + '"></span>' +
        '<span class="wake-legend-name">' + escHtml(track) + '</span>' +
        '<span class="wake-legend-count">' + n + '</span>' +
        '</span>'
      );
    }).join('');
  }

  // ── area band ───────────────────────────────────────────────────────────────
  function renderBand(svgId, series, minVal, maxVal, color) {
    var el = document.getElementById(svgId);
    if (!el) return;
    var W = el.parentElement.clientWidth || 300;
    var H = 44;
    el.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    el.setAttribute('preserveAspectRatio', 'none');
    var range = maxVal - minVal || 1;

    // Cache metadata for crosshair use
    _bandMeta[svgId] = { minVal: minVal, maxVal: maxVal, H: H, color: color };

    var pts = series.map(function (v, i) {
      var x = (i / (N - 1)) * W;
      var y = H - ((v - minVal) / range) * H;
      return x.toFixed(1) + ',' + y.toFixed(1);
    }).join(' ');
    var gid = 'g' + svgId;

    // Wake markers
    var wakes = data.wakes || [];
    var tsArr = data.ts;
    var t0 = tsArr[0], t1 = tsArr[N - 1];
    var span = t1 - t0 || 1;
    var wakeLines = wakes.map(function (wk) {
      var x = ((wk.ts - t0) / span * W).toFixed(1);
      return '<line x1="' + x + '" y1="0" x2="' + x + '" y2="' + H + '"' +
             ' stroke="var(--warn)" stroke-width="1"' +
             ' stroke-dasharray="3,2" opacity=".7"/>';
    }).join('');

    el.innerHTML =
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + color + '" stop-opacity=".3"/>' +
      '<stop offset="100%" stop-color="' + color + '" stop-opacity=".02"/>' +
      '</linearGradient></defs>' +
      '<path d="M0,' + H + ' L' + pts + ' L' + W + ',' + H + ' Z"' +
      ' fill="url(#' + gid + ')"/>' +
      '<polyline points="' + pts + '" fill="none"' +
      ' stroke="' + color + '" stroke-width="1.5"/>' +
      wakeLines +
      // Crosshair group: dashed vertical line + filled dot
      '<g id="' + svgId + '-xhair" class="sl-xhair-g" style="display:none">' +
      '<line id="' + svgId + '-xl" x1="0" y1="0" x2="0" y2="' + H + '"' +
      ' stroke="var(--muted)" stroke-width="1"' +
      ' stroke-dasharray="3,2" opacity=".5"/>' +
      '<circle id="' + svgId + '-dot" r="3" cx="0" cy="' + (H / 2) + '"' +
      ' fill="' + color + '"/>' +
      '</g>';
  }

  // ── KPI tiles ───────────────────────────────────────────────────────────────
  function updateKpis() {
    var lat = data.latest || {};
    function set(id, val, unit) {
      var el = document.getElementById(id);
      if (!el) return;
      el.innerHTML = (val == null ? '—' : Number(val).toFixed(1)) +
                     (unit ? '<span class="kpi-unit">' + unit + '</span>' : '');
    }
    set('kpi-cpu', lat.cpu_pct, '%');
    set('kpi-load', lat.load1, '');
    set('kpi-mem', lat.mem_used_pct, '%');
    var net = (lat.net_rx_kb || 0) + (lat.net_tx_kb || 0);
    set('kpi-net', (net / 1024).toFixed(2), 'M');
  }

  // ── render all ──────────────────────────────────────────────────────────────
  function renderAll() {
    updateKpis();
    renderWakeRow();
    renderWakeLegend();
    renderXAxis();

    var cpu   = data.cpu_pct  || [];
    var mem   = data.mem_used_pct || [];
    var load  = data.load1    || [];
    var netRx = data.net_rx_kb  || [];
    var netTx = data.net_tx_kb  || [];
    var net   = netRx.map(function (v, i) { return (v || 0) + (netTx[i]  || 0); });
    var diskR = data.disk_reads_kb  || [];
    var diskW = data.disk_writes_kb || [];
    var disk  = diskR.map(function (v, i) { return (v || 0) + (diskW[i]  || 0); });

    // p99 for dynamic maxes (avoid outlier scaling)
    function p99(arr) {
      if (arr.length === 0) return 1;
      var sorted = arr.slice().sort(function (a, b) { return a - b; });
      var i = Math.floor(sorted.length * 0.99);
      return Math.max(sorted[i] || 1, 1);
    }

    renderBand('cpu-band',  cpu,  0, 100,                    '#1f5fb8');
    renderBand('mem-band',  mem,  0, 100,                    '#2d9d8f');
    renderBand('load-band', load, 0, Math.max(p99(load), 1), '#8b6bbf');
    renderBand('net-band',  net,  0, Math.max(p99(net),  1), '#1a8a4a');
    renderBand('disk-band', disk, 0, Math.max(p99(disk), 1), '#b86a1a');
  }

  // ── Band series accessor ────────────────────────────────────────────────────
  var BAND_IDS = ['cpu-band', 'mem-band', 'load-band', 'net-band', 'disk-band'];

  function getSeries(bandId) {
    var netRx = data.net_rx_kb  || [];
    var netTx = data.net_tx_kb  || [];
    var diskR = data.disk_reads_kb  || [];
    var diskW = data.disk_writes_kb || [];
    if (bandId === 'cpu-band')  return data.cpu_pct      || [];
    if (bandId === 'mem-band')  return data.mem_used_pct || [];
    if (bandId === 'load-band') return data.load1        || [];
    if (bandId === 'net-band')  return netRx.map(function (v, i) {
      return (v || 0) + (netTx[i] || 0);
    });
    if (bandId === 'disk-band') return diskR.map(function (v, i) {
      return (v || 0) + (diskW[i] || 0);
    });
    return [];
  }

  // ── Popover HTML ────────────────────────────────────────────────────────────
  function fmtVal(v, decimals, suffix) {
    if (v == null) return '—';
    return Number(v).toFixed(decimals) + (suffix || '');
  }

  function fmtKb(v) {
    if (v == null) return '—';
    return v >= 1024
      ? (v / 1024).toFixed(1) + ' M/s'
      : v.toFixed(0) + ' KB/s';
  }

  function buildPopoverHtml(idx) {
    var ts    = (data.ts || [])[idx];
    var tsStr = ts != null ? formatTs(ts, data.range_key) : '—';

    var cpu     = (data.cpu_pct        || [])[idx];
    var load1   = (data.load1          || [])[idx];
    var load5   = (data.load5          || [])[idx];
    var load15  = (data.load15         || [])[idx];
    var memUsed = (data.mem_used_pct   || [])[idx];
    var memCach = (data.mem_cache_pct  || [])[idx];
    var swapUsd = (data.swap_used_pct  || [])[idx];
    var diskR   = (data.disk_reads_kb  || [])[idx];
    var diskWr  = (data.disk_writes_kb || [])[idx];
    var dskRoot = (data.disk_root_pct  || [])[idx];
    var dskMnt  = (data.disk_mnt_pct   || [])[idx];
    var netRx   = (data.net_rx_kb  || [])[idx];
    var netTx   = (data.net_tx_kb  || [])[idx];

    var activeTracks = ts != null ? wakesAtTs(ts) : [];

    function row(color, label, valHtml) {
      return (
        '<div class="sl-pop-row">' +
        '<span class="sl-pop-swatch" style="background:' + color + '"></span>' +
        '<span class="sl-pop-label">' + escHtml(label) + '</span>' +
        '<span class="sl-pop-val">' + valHtml + '</span>' +
        '</div>'
      );
    }

    var html = '<div class="sl-pop-ts">' + escHtml(tsStr) + '</div>';

    if (activeTracks.length > 0) {
      html += '<div class="sl-pop-wakes">';
      for (var wi = 0; wi < activeTracks.length; wi++) {
        var wk = activeTracks[wi];
        var wkCol   = trackColor(wk.track);
        var wkStart = formatTs(wk.ts, data.range_key);
        html += (
          '<div class="sl-pop-wake-item">' +
          '<span class="sl-pop-swatch" style="background:' + wkCol + '"></span>' +
          '<span class="sl-pop-wake-track">' + escHtml(wk.track) + '</span>' +
          '<span class="sl-pop-wake-time">' + escHtml(wkStart) + '</span>' +
          '</div>'
        );
      }
      html += '</div>';
    }

    html +=
      row('#1f5fb8', 'CPU',
          fmtVal(cpu, 1, '%')) +
      row('#8b6bbf', 'Load',
          fmtVal(load1, 2, '') + ' / ' +
          fmtVal(load5, 2, '') + ' / ' +
          fmtVal(load15, 2, '')) +
      row('#2d9d8f', 'Mem',
          'used ' + fmtVal(memUsed, 1, '%') +
          ' &middot; cache ' + fmtVal(memCach, 1, '%') +
          ' &middot; swap ' + fmtVal(swapUsd, 1, '%')) +
      row('#1a8a4a', 'Net',
          'in ' + fmtKb(netRx) + ' &middot; out ' + fmtKb(netTx)) +
      row('#b86a1a', 'Disk',
          'r ' + fmtKb(diskR) + ' &middot; w ' + fmtKb(diskWr) +
          ' &middot; / ' + fmtVal(dskRoot, 1, '%') +
          ' &middot; mnt ' + fmtVal(dskMnt, 1, '%'));

    return html;
  }

  // ── Crosshair show/hide ─────────────────────────────────────────────────────
  function showCrosshair(clientX) {
    var overlay  = document.getElementById('sl-overlay');
    var wrap     = document.getElementById('sl-chart-wrap');
    var xhairDiv = document.getElementById('sl-crosshair');
    var popover  = document.getElementById('sl-popover');
    if (!overlay || !wrap || !xhairDiv || !popover) return;

    var overlayRect = overlay.getBoundingClientRect();
    var wrapRect    = wrap.getBoundingClientRect();

    // x fraction within chart area [0, 1]
    var xInOverlay = clientX - overlayRect.left;
    var xFraction  = Math.max(0, Math.min(1, xInOverlay / overlayRect.width));
    var idx        = findNearestIdx(xFraction, N);

    // Position the absolute crosshair line in wrap coordinates
    var xInWrap = clientX - wrapRect.left;
    xhairDiv.style.left    = xInWrap.toFixed(1) + 'px';
    xhairDiv.style.display = '';

    // Update crosshair groups in each band SVG
    BAND_IDS.forEach(function (bandId) {
      var svgEl = document.getElementById(bandId);
      if (!svgEl) return;
      var vbParts = (svgEl.getAttribute('viewBox') || '0 0 300 44').split(' ');
      var vbW = parseFloat(vbParts[2]) || 300;
      var vbH = parseFloat(vbParts[3]) || 44;
      var svgPx = xFraction * vbW;

      var xhGroup = document.getElementById(bandId + '-xhair');
      var xlLine  = document.getElementById(bandId + '-xl');
      var dot     = document.getElementById(bandId + '-dot');

      if (xhGroup) xhGroup.style.display = '';
      if (xlLine) {
        xlLine.setAttribute('x1', svgPx.toFixed(1));
        xlLine.setAttribute('x2', svgPx.toFixed(1));
      }
      // Position dot on the data line
      var meta = _bandMeta[bandId];
      if (dot && meta) {
        var seriesArr = getSeries(bandId);
        var v     = seriesArr[idx] || 0;
        var range = meta.maxVal - meta.minVal || 1;
        var dotY  = vbH - ((v - meta.minVal) / range) * vbH;
        dotY      = Math.max(2, Math.min(vbH - 2, dotY)); // clamp
        dot.setAttribute('cx', svgPx.toFixed(1));
        dot.setAttribute('cy', dotY.toFixed(1));
      }
    });

    // Update wake-band crosshair
    var wakeSvg = document.getElementById('wake-band');
    if (wakeSvg) {
      var wvb  = (wakeSvg.getAttribute('viewBox') || '0 0 300 20').split(' ');
      var wvbW = parseFloat(wvb[2]) || 300;
      var wxh  = document.getElementById('wake-band-xhair');
      var wl   = document.getElementById('wake-band-xl');
      if (wxh) wxh.style.display = '';
      if (wl) {
        var wpx = (xFraction * wvbW).toFixed(1);
        wl.setAttribute('x1', wpx);
        wl.setAttribute('x2', wpx);
      }
    }

    // Build and show popover
    popover.innerHTML = buildPopoverHtml(idx);
    popover.style.display = 'block';

    // Flip left/right to stay inside wrapper
    var POPW   = 210;
    var margin = 8;
    if (xInWrap + POPW + margin > wrapRect.width) {
      popover.style.right = (wrapRect.width - xInWrap + margin) + 'px';
      popover.style.left  = 'auto';
    } else {
      popover.style.left  = (xInWrap + margin) + 'px';
      popover.style.right = 'auto';
    }
  }

  function hideCrosshair() {
    var xhairDiv = document.getElementById('sl-crosshair');
    var popover  = document.getElementById('sl-popover');
    if (xhairDiv) xhairDiv.style.display = 'none';
    if (popover)  popover.style.display  = 'none';
    var groups = document.querySelectorAll('.sl-xhair-g');
    for (var i = 0; i < groups.length; i++) {
      groups[i].style.display = 'none';
    }
  }

  // ── Wire events ─────────────────────────────────────────────────────────────
  function wireEvents() {
    var overlay = document.getElementById('sl-overlay');
    if (!overlay) return;

    overlay.addEventListener('mousemove', function (e) {
      showCrosshair(e.clientX);
    });
    overlay.addEventListener('mouseleave', function () {
      hideCrosshair();
    });

    overlay.addEventListener('touchstart', function (e) {
      e.preventDefault();
      showCrosshair(e.touches[0].clientX);
    }, { passive: false });
    overlay.addEventListener('touchmove', function (e) {
      e.preventDefault();
      showCrosshair(e.touches[0].clientX);
    }, { passive: false });
    overlay.addEventListener('touchend', function () {
      // keep crosshair visible on touch until tap elsewhere
    });

    document.addEventListener('touchstart', function (e) {
      var ov = document.getElementById('sl-overlay');
      if (ov && !ov.contains(e.target)) hideCrosshair();
    }, { passive: true });
  }

  // ── Init ────────────────────────────────────────────────────────────────────
  window.addEventListener('load', function () {
    renderAll();
    wireEvents();
  });
  window.addEventListener('resize', renderAll);

  // Expose pure functions for unit testing
  window.__slCrosshair = {
    findNearestIdx: findNearestIdx,
    formatTs:       formatTs,
    wakesAtTs:      wakesAtTs,
  };

})();
