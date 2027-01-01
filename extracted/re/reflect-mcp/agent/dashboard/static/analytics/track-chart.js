/**
 * track-chart.js — By-track cumulative cost line chart
 *
 * Reads ATD (global, set by inline <script> from app.py).
 * Draws a hand-rolled SVG multi-line chart of cumulative cost per track.
 *
 * Public API:
 *   initTrackChart()   — call once; wires up the By-track tab container.
 *   renderTrackChart() — idempotent re-render; call after data/theme changes.
 */
(function (global) {
  'use strict';

  // ── Colors ──────────────────────────────────────────────────────────────
  // 9 distinct colors: 8 named tracks + gray for Other.
  // These read on both light (#f5f7fa) and dark (#1a2535) backgrounds.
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
  var _highlighted = null;  // name of highlighted track, or null = all visible
  var _plotMax = 1;         // cached by renderSVG for crosshair dot positioning

  // ── Y-axis nice step ─────────────────────────────────────────────────────
  /**
   * Return a "nice" tick step for a range, targeting ~numTicks ticks.
   * Steps land on 1×, 2×, or 5× powers of 10.
   */
  function niceStep(range, numTicks) {
    if (range <= 0) return 1;
    var rough = range / numTicks;
    var mag = Math.pow(10, Math.floor(Math.log10(rough)));
    var n = rough / mag;
    if (n <= 1) return mag;
    if (n <= 2) return 2 * mag;
    if (n <= 5) return 5 * mag;
    return 10 * mag;
  }

  // ── Formatting ──────────────────────────────────────────────────────────
  /**
   * Format a bucket label for display.
   * Bucket types: minute5 → "HH:MM–HH:MM", minute15 → same,
   * hour → "MMM D, HH:00", day → "MMM D", week → "Week N".
   * Uses Phoenix local time (UTC-7) where the data was bucketed there.
   */
  function formatBucket(label, btype) {
    if (!label) return '';
    try {
      if (btype === 'minute5' || btype === 'minute15') {
        // label: "2026-12-14 10:05"
        var parts = label.split(' ');
        var d = new Date(parts[0] + 'T' + parts[1] + ':00');
        var end = new Date(d.getTime() + (btype === 'minute5' ? 5 : 15) * 60000);
        var fmt = function (dt) {
          var h = dt.getHours(), m = dt.getMinutes();
          return (h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m;
        };
        var mon = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
        return mon[d.getMonth()] + ' ' + d.getDate() + ', ' + fmt(d) + '–' + fmt(end);
      }
      if (btype === 'hour') {
        // label: "2026-12-14T10"
        var d = new Date(label + ':00:00');
        var mon = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
        return mon[d.getMonth()] + ' ' + d.getDate() + ', ' +
               (d.getHours() < 10 ? '0' : '') + d.getHours() + ':00';
      }
      if (btype === 'day') {
        // label: "2026-12-14"
        var parts = label.split('-');
        var mon = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
        return mon[parseInt(parts[1], 10) - 1] + ' ' + parseInt(parts[2], 10);
      }
      if (btype === 'week') {
        // label: "2026-W50"
        return 'Week ' + label.split('W')[1];
      }
    } catch (e) {}
    return label;
  }

  // ── Escape ───────────────────────────────────────────────────────────────
  function esc(s) {
    var d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
  }

  // ── Build cumulative series ───────────────────────────────────────────────
  /**
   * Given ATD, return { buckets: [...], series: [{name, color, cumulative: [...], total}] }
   * cumulative[i] = cumulative cost up through buckets[i].
   */
  function buildSeries(atd) {
    var buckets = atd.buckets || [];
    var tracks = atd.tracks || [];
    if (!buckets.length || !tracks.length) {
      return { buckets: buckets, series: [] };
    }

    var series = tracks.map(function (t) {
      var cum = 0;
      var pts = buckets.map(function (b) {
        cum += (t.bucket_cost && t.bucket_cost[b]) ? t.bucket_cost[b] : 0;
        return cum;
      });
      return {
        name: t.name,
        color: trackColor(t),
        total: t.total,
        cumulative: pts,
      };
    });

    return { buckets: buckets, series: series };
  }

  // ── SVG rendering ────────────────────────────────────────────────────────

  var PAD = { l: 54, r: 12, t: 12, b: 34 };

  function renderSVG(container, atd) {
    var wrap = container.querySelector('#tc-plot-wrap');
    if (!wrap) return;
    var W = wrap.clientWidth || 400;
    var maxH = Math.round((typeof window !== 'undefined' ? window.innerHeight : 1000) * 0.55);
    var H = Math.max(180, Math.min(Math.round(W * 0.42), maxH));
    wrap.style.height = H + 'px';

    var built = buildSeries(atd);
    var buckets = built.buckets;
    var series = built.series;
    var btype = atd.bucket_type || 'day';

    var svg = container.querySelector('#tc-svg');
    if (!svg) return;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('width', W);
    svg.setAttribute('height', H);

    if (!buckets.length || !series.length) {
      svg.innerHTML = '<text x="' + (W / 2) + '" y="' + (H / 2) + '"' +
        ' text-anchor="middle" font-size="13" fill="var(--muted)">No cost data in this range.</text>';
      return;
    }

    var st = getComputedStyle(document.documentElement);
    var muColor = (st.getPropertyValue('--muted') || '').trim() || '#5b7085';
    var lnColor = (st.getPropertyValue('--line') || '').trim() || '#d6e0e8';
    var bgColor = (st.getPropertyValue('--chip') || '').trim() || '#f1f4f8';

    // Max Y = highest cumulative across all series
    var maxY = 0;
    series.forEach(function (s) {
      s.cumulative.forEach(function (v) { if (v > maxY) maxY = v; });
    });
    if (maxY === 0) {
      svg.innerHTML = '<text x="' + (W / 2) + '" y="' + (H / 2) + '"' +
        ' text-anchor="middle" font-size="13" fill="var(--muted)">No cost data in this range.</text>';
      return;
    }

    var iW = W - PAD.l - PAD.r;
    var iH = H - PAD.t - PAD.b;
    var n = buckets.length;

    function xPx(i) { return PAD.l + (i / Math.max(n - 1, 1)) * iW; }
    // Use nice plotMax so Y axis top lands on a round number
    var step = niceStep(maxY, 4);
    var plotMax = Math.ceil(maxY / step) * step;
    _plotMax = plotMax;
    function yPx(v) { return PAD.t + (1 - v / plotMax) * iH; }

    // ── Y grid + labels ──────────────────────────────────────────────────
    var svgStr = '';
    var yTickCount = Math.round(plotMax / step);
    for (var yi = 0; yi <= yTickCount; yi++) {
      var yv = yi * step;
      var yp = yPx(yv);
      svgStr += '<line x1="' + PAD.l + '" y1="' + yp.toFixed(1) + '"' +
        ' x2="' + (W - PAD.r) + '" y2="' + yp.toFixed(1) + '"' +
        ' stroke="' + lnColor + '" stroke-width="0.5"/>';
      var label;
      if (yv === 0) label = '$0';
      else if (yv >= 10) label = '$' + Math.round(yv);
      else if (yv >= 1) label = '$' + yv.toFixed(1);
      else if (yv >= 0.01) label = '$' + yv.toFixed(2);
      else label = '$0';
      svgStr += '<text x="' + (PAD.l - 4) + '" y="' + (yp + 4).toFixed(1) + '"' +
        ' text-anchor="end" font-size="12" fill="' + muColor + '">' + esc(label) + '</text>';
    }

    // ── X axis labels (sparse) ───────────────────────────────────────────
    var xLabelCount = Math.min(n, Math.floor(iW / 80));
    if (xLabelCount < 2) xLabelCount = 2;
    var xStep = Math.max(1, Math.round(n / xLabelCount));
    for (var xi = 0; xi < n; xi += xStep) {
      var xp = xPx(xi);
      var xLabel = formatBucket(buckets[xi], btype);
      // Shorten: keep only time for minute types, day name for day
      var shortLabel = xLabel;
      if (btype === 'minute5' || btype === 'minute15') {
        // "Dec 14, 10:05–10:10" → "10:05"
        var m = xLabel.match(/(\d+:\d+)–/);
        shortLabel = m ? m[1] : xLabel;
      } else if (btype === 'hour') {
        // "Dec 14, 10:00" → "10:00"
        var m = xLabel.match(/,\s*(.+)$/);
        shortLabel = m ? m[1] : xLabel;
      } else if (btype === 'day') {
        shortLabel = xLabel; // "Dec 14"
      }
      svgStr += '<text x="' + xp.toFixed(1) + '" y="' + (H - PAD.b + 15) + '"' +
        ' text-anchor="middle" font-size="12" fill="' + muColor + '">' + esc(shortLabel) + '</text>';
    }

    // ── Lines ────────────────────────────────────────────────────────────
    series.forEach(function (s) {
      var dimmed = _highlighted !== null && _highlighted !== s.name;
      var pts = s.cumulative.map(function (v, i) {
        return xPx(i).toFixed(1) + ',' + yPx(v).toFixed(1);
      }).join(' ');
      svgStr += '<polyline points="' + pts + '" fill="none"' +
        ' stroke="' + s.color + '"' +
        ' stroke-width="' + (dimmed ? '1' : '2') + '"' +
        ' opacity="' + (dimmed ? '0.18' : '0.9') + '"' +
        ' stroke-linejoin="round" stroke-linecap="round"' +
        ' data-track="' + esc(s.name) + '"/>';
    });

    // ── Crosshair group (initially hidden) ───────────────────────────────
    svgStr += '<g id="tc-crosshair" style="display:none">';
    svgStr += '<line id="tc-xhair-line" x1="0" y1="' + PAD.t + '"' +
      ' x2="0" y2="' + (H - PAD.b) + '"' +
      ' stroke="' + muColor + '" stroke-width="1" stroke-dasharray="3,3"/>';
    // Dots for each visible series at crosshair position
    series.forEach(function (s) {
      var dimmed = _highlighted !== null && _highlighted !== s.name;
      svgStr += '<circle class="tc-xhair-dot" data-track="' + esc(s.name) + '"' +
        ' r="4" fill="' + s.color + '"' +
        ' opacity="' + (dimmed ? '0.2' : '1') + '"' +
        ' cx="0" cy="0"/>';
    });
    svgStr += '</g>';

    svg.innerHTML = svgStr;

    // ── Overlay rect for mouse / touch capture ────────────────────────────
    var overlay = container.querySelector('#tc-overlay');
    if (overlay) {
      overlay.setAttribute('x', PAD.l);
      overlay.setAttribute('y', PAD.t);
      overlay.setAttribute('width', iW);
      overlay.setAttribute('height', iH);
    }
  }

  // ── Crosshair logic ──────────────────────────────────────────────────────

  var _activeBucketIdx = -1;

  function showCrosshair(container, atd, clientX) {
    var svg = container.querySelector('#tc-svg');
    if (!svg) return;
    var rect = svg.getBoundingClientRect();
    var W = rect.width;
    var H = rect.height;

    var built = buildSeries(atd);
    var buckets = built.buckets;
    var series = built.series;
    if (!buckets.length) return;

    var iW = W - PAD.l - PAD.r;
    var iH = H - PAD.t - PAD.b;
    var n = buckets.length;

    // X position relative to SVG
    var svgX = (clientX - rect.left) * (parseInt(svg.getAttribute('width'), 10) / W);
    // Clamp to plot area
    svgX = Math.max(PAD.l, Math.min(W - PAD.r, svgX));

    // Find nearest bucket
    var idx = Math.round((svgX - PAD.l) / iW * Math.max(n - 1, 1));
    idx = Math.max(0, Math.min(n - 1, idx));
    _activeBucketIdx = idx;

    var xPx = PAD.l + (idx / Math.max(n - 1, 1)) * iW;

    // Move crosshair line
    var xhairLine = container.querySelector('#tc-xhair-line');
    var xhairGroup = container.querySelector('#tc-crosshair');
    if (!xhairLine || !xhairGroup) return;
    xhairLine.setAttribute('x1', xPx.toFixed(1));
    xhairLine.setAttribute('x2', xPx.toFixed(1));
    xhairGroup.style.display = '';

    // Move dots
    series.forEach(function (s) {
      var dot = container.querySelector('.tc-xhair-dot[data-track="' + s.name.replace(/"/g, '\\"') + '"]');
      if (!dot) return;
      var v = s.cumulative[idx] || 0;
      var yPxVal = _plotMax > 0 ? PAD.t + (1 - v / _plotMax) * iH : PAD.t + iH / 2;
      dot.setAttribute('cx', xPx.toFixed(1));
      dot.setAttribute('cy', yPxVal.toFixed(1));
      var dimmed = _highlighted !== null && _highlighted !== s.name;
      dot.setAttribute('opacity', dimmed ? '0.2' : '1');
    });

    updatePopover(container, atd, idx, xPx, W);
  }

  function hideCrosshair(container) {
    var xhairGroup = container.querySelector('#tc-crosshair');
    if (xhairGroup) xhairGroup.style.display = 'none';
    var popover = container.querySelector('#tc-popover');
    if (popover) popover.style.display = 'none';
    var dateLabel = container.querySelector('#tc-date-label');
    if (dateLabel) dateLabel.textContent = '';
    _activeBucketIdx = -1;
  }

  function updatePopover(container, atd, idx, xPxVal, svgW) {
    var built = buildSeries(atd);
    var buckets = built.buckets;
    var series = built.series;
    var btype = atd.bucket_type || 'day';

    var popover = container.querySelector('#tc-popover');
    var dateLabel = container.querySelector('#tc-date-label');
    if (!popover) return;

    var bucket = buckets[idx];
    var dateStr = formatBucket(bucket, btype);
    if (dateLabel) dateLabel.textContent = dateStr;

    // Sort visible series by their value at this bucket (descending)
    var active = series.filter(function (s) {
      return _highlighted === null || _highlighted === s.name;
    });
    var withVal = series.map(function (s) {
      return { s: s, v: s.cumulative[idx] || 0 };
    }).sort(function (a, b) { return b.v - a.v; });

    var html = withVal.map(function (item) {
      var s = item.s, v = item.v;
      var dimmed = _highlighted !== null && _highlighted !== s.name;
      var alpha = dimmed ? '0.3' : '1';
      return '<div style="display:flex;align-items:center;gap:6px;opacity:' + alpha + '">' +
        '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;' +
        'flex-shrink:0;background:' + s.color + '"></span>' +
        '<span style="flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;' +
        'max-width:120px">' + esc(s.name) + '</span>' +
        '<span style="font-weight:600">$' + v.toFixed(v >= 1 ? 2 : 3) + '</span>' +
        '</div>';
    }).join('');

    popover.innerHTML = html;
    popover.style.display = 'block';

    // Position: left of crosshair if near right edge, else right
    var plotW = container.querySelector('#tc-plot-wrap');
    var containerW = plotW ? plotW.clientWidth : 400;
    var pW = 170;
    var left, right;
    if (xPxVal + pW + 8 > svgW - PAD.r) {
      right = (containerW - xPxVal + 8) + 'px';
      left = 'auto';
    } else {
      left = (xPxVal + 8) + 'px';
      right = 'auto';
    }
    popover.style.left = left;
    popover.style.right = right;
  }

  // ── Legend ───────────────────────────────────────────────────────────────

  function renderLegend(container, atd) {
    var legend = container.querySelector('#tc-legend');
    if (!legend) return;
    var tracks = atd.tracks || [];
    if (!tracks.length) { legend.innerHTML = ''; return; }

    legend.innerHTML = tracks.map(function (t) {
      var active = _highlighted === null || _highlighted === t.name;
      return '<span class="tc-legend-item" data-track="' + esc(t.name) + '"' +
        ' style="display:inline-flex;align-items:center;gap:5px;' +
        'cursor:pointer;padding:3px 8px;border-radius:var(--r-sm,4px);' +
        'opacity:' + (active ? '1' : '0.35') + ';' +
        'white-space:nowrap">' +
        '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;' +
        'flex-shrink:0;background:' + trackColor(t) + '"></span>' +
        '<span style="font-size:var(--f-xs,11px);max-width:110px;overflow:hidden;' +
        'text-overflow:ellipsis">' + esc(t.name) + '</span>' +
        '<span style="font-size:var(--f-xs,11px);font-weight:600;' +
        'color:var(--muted)">$' + t.total.toFixed(2) + '</span>' +
        '</span>';
    }).join('');

    legend.querySelectorAll('.tc-legend-item').forEach(function (el) {
      el.addEventListener('click', function () {
        var trk = el.dataset.track;
        if (_highlighted === trk) {
          _highlighted = null;
        } else {
          _highlighted = trk;
        }
        // Re-render SVG for dimming + legend
        renderFull(container, atd);
      });
    });
  }

  // ── Full render ──────────────────────────────────────────────────────────

  function renderFull(container, atd) {
    if (!container || !atd) return;
    if (atd.error) {
      var svg = container.querySelector('#tc-svg');
      if (svg) svg.innerHTML = '<text x="50%" y="50%" text-anchor="middle" font-size="13"' +
        ' fill="var(--bad)">Error loading chart data.</text>';
      return;
    }
    renderSVG(container, atd);
    renderLegend(container, atd);
    // Restore crosshair if active
    if (_activeBucketIdx >= 0) {
      var built = buildSeries(atd);
      if (built.buckets.length) {
        var svg = container.querySelector('#tc-svg');
        var rect = svg ? svg.getBoundingClientRect() : null;
        if (rect) {
          var n = built.buckets.length;
          var iW = rect.width - PAD.l - PAD.r;
          var xPxV = PAD.l + (_activeBucketIdx / Math.max(n - 1, 1)) * iW;
          updatePopover(container, atd, _activeBucketIdx, xPxV, rect.width);
        }
      }
    }
  }

  // ── Wire up events ───────────────────────────────────────────────────────

  function wireEvents(container, atd) {
    var svg = container.querySelector('#tc-svg');
    if (!svg) return;

    // Desktop: mousemove / mouseleave
    svg.addEventListener('mousemove', function (e) {
      showCrosshair(container, atd, e.clientX);
    });
    svg.addEventListener('mouseleave', function () {
      hideCrosshair(container);
    });

    // Touch: tap / drag
    svg.addEventListener('touchstart', function (e) {
      e.preventDefault();
      var t = e.touches[0];
      showCrosshair(container, atd, t.clientX);
    }, { passive: false });
    svg.addEventListener('touchmove', function (e) {
      e.preventDefault();
      var t = e.touches[0];
      showCrosshair(container, atd, t.clientX);
    }, { passive: false });
    svg.addEventListener('touchend', function () {
      // Keep crosshair visible until next tap elsewhere on touch
    });

    // Tap elsewhere closes popover on touch
    document.addEventListener('touchstart', function (e) {
      if (!container.contains(e.target)) {
        hideCrosshair(container);
      }
    }, { passive: true });
  }

  // ── ResizeObserver ────────────────────────────────────────────────────────

  function watchResize(container, atd) {
    if (typeof ResizeObserver === 'undefined') return;
    var ro = new ResizeObserver(function () {
      renderFull(container, atd);
    });
    var wrap = container.querySelector('#tc-plot-wrap');
    if (wrap) ro.observe(wrap);
  }

  // ── Public init ──────────────────────────────────────────────────────────

  /**
   * initTrackChart(atd)
   * Call once after the DOM is ready. The container is #tc-container.
   */
  function initTrackChart(atd) {
    var container = document.getElementById('tc-container');
    if (!container) return;
    if (!atd || atd.error) {
      var svg = container.querySelector('#tc-svg');
      if (svg) {
        svg.innerHTML = '<text x="50%" y="50%" text-anchor="middle" font-size="13"' +
          ' fill="var(--muted)">No data.</text>';
      }
      return;
    }
    renderFull(container, atd);
    wireEvents(container, atd);
    watchResize(container, atd);
  }

  global.initTrackChart = initTrackChart;

})(window);
