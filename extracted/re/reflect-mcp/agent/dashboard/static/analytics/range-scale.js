/* @scry.entry
id: code.analytics-range-scale~0e1ba1f1
kind: code
status: active
weight: 0.7
tags: ["scope:dashboard", "topic:analytics", "analytics", "range-scale", "calendar", "dashboard"]
summary: >
  Vanilla JS IIFE widget for the /analytics dashboard range selector.
  Renders a 6-stop horizontal scale (1h, 3h, 24h, 7d, 30d, All) with
  accent fill to the selected stop. Calendar button opens a bottom sheet
  (This month, Last month, Custom). Custom shows a hand-rolled two-tap
  calendar. Chip under scale shows active calendar range with x to clear.
  All CSS via dashboard tokens — no hex. Also: range-scale.js,
  analytics-range-scale, range pills replacement, custom calendar sheet,
  bottom sheet, chip clear, two-tap calendar, IIFE widget.
rationale: >
  Replaces the pill row on /analytics with a scalable widget; serves
  range-scale.js via auth-gated static route so other pages can reuse it.
applies: modifying analytics range selector, adding new range stops, changing calendar UX, debugging range-scale.js
seeded_questions:
  - "Where is the analytics range scale widget?"
  - "How does the two-tap custom calendar work?"
  - "range-scale.js analytics dashboard"
  - "How to add a new range stop to the scale?"
@scry.entry.end */
/**
 * range-scale.js — Analytics range selector: scale + calendar sheet.
 * No dependencies. Uses CSS custom properties from the dashboard token set.
 * Initialises on the element with id="range-scale-wrap", which carries:
 *   data-range  — current range key (e.g. "30d", "this-month", "custom")
 *   data-from   — custom range start YYYY-MM-DD (may be empty)
 *   data-to     — custom range end   YYYY-MM-DD (may be empty)
 */
(function () {
  'use strict';

  const STOPS = [
    { key: '1h',  label: '1h',   title: 'Last hour' },
    { key: '3h',  label: '3h',   title: 'Last 3 hours' },
    { key: '24h', label: '24h',  title: 'Last 24 hours' },
    { key: '7d',  label: '7d',   title: 'Last 7 days' },
    { key: '30d', label: '30d',  title: 'Last 30 days' },
    { key: 'all-time', label: 'All', title: 'All time' },
  ];
  const CAL_ITEMS = [
    { key: 'this-month', label: 'This month' },
    { key: 'last-month', label: 'Last month' },
    { key: 'custom',     label: 'Custom' },
  ];
  const SCALE_KEYS = STOPS.map(s => s.key);

  // ── SVG icons ────────────────────────────────────────────────────────────
  const SVG_CAL = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>';
  const SVG_X   = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
  const SVG_CHK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>';
  const SVG_L   = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><polyline points="15 18 9 12 15 6"/></svg>';
  const SVG_R   = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>';

  // ── State ────────────────────────────────────────────────────────────────
  let _wrap, _range, _from, _to;
  let _sheetOpen = false;
  let _yielded = false; // last shell-dock-yield state posted (voice shell D2)
  let _calStart = null;    // first tap YYYY-MM-DD
  let _calHover = null;    // hover day while picking end
  let _calYear, _calMonth; // currently displayed month

  function _navigate(params) {
    const url = new URL(window.location.href);
    for (const [k, v] of Object.entries(params)) {
      if (v == null) url.searchParams.delete(k);
      else url.searchParams.set(k, v);
    }
    window.location.href = url.toString();
  }

  function _pickStop(key) {
    _navigate({ range: key, from: null, to: null });
  }

  function _pickCal(key) {
    if (key === 'custom') {
      // open inline calendar — stay in sheet
      _calStart = null; _calHover = null;
      const today = new Date();
      _calYear = today.getFullYear(); _calMonth = today.getMonth();
      _sheetOpen = true;
      _render();
    } else {
      _navigate({ range: key, from: null, to: null });
    }
  }

  function _clearCal() { _navigate({ range: '24h', from: null, to: null }); }

  // ── Calendar helpers ─────────────────────────────────────────────────────
  function _pad(n) { return String(n).padStart(2, '0'); }
  function _fmt(y, m, d) { return y + '-' + _pad(m + 1) + '-' + _pad(d); }
  function _todayStr() {
    const t = new Date();
    return _fmt(t.getFullYear(), t.getMonth(), t.getDate());
  }

  function _buildCalGrid(year, month) {
    // days in month, first weekday (0=Sun)
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const today = _todayStr();
    const cells = [];
    for (let i = 0; i < firstDay; i++) cells.push(null);
    for (let d = 1; d <= daysInMonth; d++) cells.push(d);
    return { cells, firstDay, daysInMonth, today };
  }

  function _inRange(day, start, end) {
    if (!start || !end) return false;
    const [a, b] = start <= end ? [start, end] : [end, start];
    return day >= a && day <= b;
  }

  // ── Rendering ────────────────────────────────────────────────────────────
  function _render() {
    if (!_wrap) return;
    const isScale = SCALE_KEYS.includes(_range);
    const idx = SCALE_KEYS.indexOf(_range);
    const isCal = !isScale;
    const calTitle = isCal ? (CAL_ITEMS.find(c => c.key === _range) || {}).label || '' : '';

    // --- Scale row ---
    let stops = '';
    const n = STOPS.length;
    for (let i = 0; i < n; i++) {
      const s = STOPS[i];
      const isOn = i === idx;
      const before = !isCal && i < idx;
      const dotStyle = isOn
        ? 'width:16px;height:16px;border-radius:50%;background:var(--card);border:3.5px solid var(--accent);box-sizing:border-box;flex-shrink:0'
        : before
          ? 'width:8px;height:8px;border-radius:50%;background:var(--accent);flex-shrink:0'
          : 'width:8px;height:8px;border-radius:50%;background:var(--line);flex-shrink:0';
      const textStyle = isOn ? 'font-weight:700;color:var(--ink)' : 'color:var(--muted)';
      stops += `<button aria-pressed="${isOn}" data-stop="${s.key}"
        style="position:relative;flex:1;min-height:52px;border:0;background:none;padding:0;
               display:flex;flex-direction:column;align-items:center;gap:5px;cursor:pointer;
               font-size:var(--f-ui);font-family:inherit">
        <span style="margin-top:8px;${dotStyle}"></span>
        <span style="font-size:13px;${textStyle}">${s.label}</span>
      </button>`;
    }

    // Fill track width fraction
    const fillPct = isCal ? 0 : (idx / (n - 1) * 100);
    const calBtnStyle = isCal
      ? 'background:var(--accent);color:var(--on-accent);border:0'
      : 'background:var(--chip);color:var(--ink);border:1.5px solid var(--line)';

    // --- Sheet content ---
    let sheetInner = '';
    const inCustomPick = _sheetOpen && (_range === 'custom' || _calStart !== null);
    if (_sheetOpen && inCustomPick) {
      sheetInner = _renderCalendar();
    } else if (_sheetOpen) {
      let items = '';
      for (const c of CAL_ITEMS) {
        const chk = c.key === _range ? SVG_CHK : '<span style="width:18px;display:inline-block"></span>';
        items += `<button data-cal="${c.key}"
          style="display:flex;width:100%;align-items:center;justify-content:space-between;
                 min-height:48px;padding:0 4px;border:0;border-bottom:1px solid var(--line);
                 background:none;font-size:var(--f-ui);color:var(--ink);text-align:left;cursor:pointer">
          <span>${c.label}</span>${chk}
        </button>`;
      }
      sheetInner = items;
    }

    const rangeTitle = isScale ? STOPS[idx].title
      : (calTitle + (_from && _to ? ': ' + _from + ' – ' + _to : ''));
    const chipHtml = isCal
      ? `<button id="rs-chip" aria-label="Clear range"
           style="display:flex;align-items:center;gap:4px;min-height:32px;padding:0 10px;
                  border:0;border-radius:var(--r-pill);background:var(--chip);
                  color:var(--ink);font-size:14px;font-weight:600;cursor:pointer">
           ${calTitle || 'Custom'} ${SVG_X}
         </button>`
      : '';

    // Voice shell D2: the dock yields while the sheet is open (framed only).
    if (_sheetOpen !== _yielded) {
      _yielded = _sheetOpen;
      try {
        if (window.parent !== window) {
          window.parent.postMessage({ type: 'shell-dock-yield', open: _sheetOpen }, location.origin);
        }
      } catch (e) { /* cross-origin parent */ }
    }

    const sheet = _sheetOpen
      ? `<div id="rs-scrim" style="position:fixed;inset:0;background:var(--scrim);z-index:var(--z-modal)"></div>
         <div role="dialog" aria-label="Calendar ranges"
           style="position:fixed;left:0;right:0;bottom:0;max-width:600px;margin:0 auto;
                  background:var(--card);border-radius:16px 16px 0 0;
                  padding:8px 16px 24px;box-shadow:var(--shadow-up);z-index:calc(var(--z-modal) + 1)">
           <div style="width:40px;height:4px;border-radius:2px;background:var(--line);margin:4px auto 12px"></div>
           ${sheetInner}
         </div>`
      : '';

    _wrap.innerHTML = `
      <div style="display:flex;align-items:center;gap:8px;background:var(--card);
                  border:1px solid var(--line);border-radius:var(--r-xl);padding:6px 6px 6px 2px">
        <div role="group" aria-label="Time range" style="flex:1;position:relative;display:flex">
          <div style="position:absolute;top:16px;left:calc(100%/${n}/2);right:calc(100%/${n}/2);
                      height:3px;border-radius:2px;background:var(--line)"></div>
          <div style="position:absolute;top:16px;left:calc(100%/${n}/2);
                      height:3px;border-radius:2px;background:var(--accent);
                      width:calc(${fillPct}% * (1 - 1/${n}))"></div>
          ${stops}
        </div>
        <button id="rs-cal-btn" aria-label="Calendar ranges"
          style="flex:none;width:46px;height:46px;display:flex;align-items:center;
                 justify-content:center;border-radius:var(--r-lg);cursor:pointer;${calBtnStyle}">
          ${SVG_CAL}
        </button>
      </div>
      <div style="display:flex;align-items:center;gap:8px;margin:8px 0 12px;min-height:28px">
        <span style="font-size:14px;color:var(--muted)">${rangeTitle}</span>
        ${chipHtml}
      </div>
      ${sheet}`;

    // Event listeners
    _wrap.querySelectorAll('[data-stop]').forEach(btn => {
      btn.addEventListener('click', () => _pickStop(btn.dataset.stop));
    });
    _wrap.querySelectorAll('[data-cal]').forEach(btn => {
      btn.addEventListener('click', () => _pickCal(btn.dataset.cal));
    });
    const calBtn = _wrap.querySelector('#rs-cal-btn');
    if (calBtn) calBtn.addEventListener('click', () => { _sheetOpen = !_sheetOpen; _calStart = null; _render(); });
    const scrim = _wrap.querySelector('#rs-scrim');
    if (scrim) scrim.addEventListener('click', () => { _sheetOpen = false; _calStart = null; _render(); });
    const chip = _wrap.querySelector('#rs-chip');
    if (chip) chip.addEventListener('click', _clearCal);
    _wrap.querySelectorAll('[data-day]').forEach(btn => {
      btn.addEventListener('click', () => _tapDay(btn.dataset.day));
      btn.addEventListener('mouseenter', () => { if (_calStart) { _calHover = btn.dataset.day; _render(); } });
      btn.addEventListener('mouseleave', () => { if (_calStart) { _calHover = null; _render(); } });
    });
    _wrap.querySelectorAll('[data-month-nav]').forEach(btn => {
      btn.addEventListener('click', () => {
        const dir = parseInt(btn.dataset.monthNav, 10);
        _calMonth += dir;
        if (_calMonth > 11) { _calMonth = 0; _calYear++; }
        if (_calMonth < 0)  { _calMonth = 11; _calYear--; }
        _render();
      });
    });
    // Keyboard: Escape closes sheet
    if (_sheetOpen && !_wrap._escBound) {
      _wrap._escBound = true;
      document.addEventListener('keydown', function _esc(e) {
        if (e.key === 'Escape') { _sheetOpen = false; _calStart = null; _render(); document.removeEventListener('keydown', _esc); }
      }, { once: true });
    }
  }

  function _tapDay(day) {
    const today = _todayStr();
    if (day > today) return; // disabled
    if (!_calStart) {
      _calStart = day; _calHover = null; _render(); return;
    }
    // second tap
    let start = _calStart, end = day;
    if (end < start) { start = day; end = _calStart; }
    if (end > today) end = today;
    _navigate({ range: 'custom', from: start, to: end });
  }

  function _renderCalendar() {
    const { cells, today } = _buildCalGrid(_calYear, _calMonth);
    const DAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
    const monthName = new Date(_calYear, _calMonth, 1)
      .toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
    const hoverEnd = _calStart && _calHover ? _calHover : null;

    let header = `<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
      <button data-month-nav="-1" aria-label="Previous month"
        style="border:0;background:none;cursor:pointer;color:var(--ink);min-height:44px;min-width:44px;display:flex;align-items:center;justify-content:center">${SVG_L}</button>
      <span style="font-weight:700;font-size:var(--f-ui)">${monthName}</span>
      <button data-month-nav="1" aria-label="Next month"
        style="border:0;background:none;cursor:pointer;color:var(--ink);min-height:44px;min-width:44px;display:flex;align-items:center;justify-content:center">${SVG_R}</button>
    </div>`;

    let grid = '<div style="display:grid;grid-template-columns:repeat(7,1fr);gap:2px">';
    for (const d of DAYS) {
      grid += `<div style="text-align:center;font-size:12px;color:var(--muted);padding:4px 0">${d}</div>`;
    }
    for (const cell of cells) {
      if (!cell) { grid += '<div></div>'; continue; }
      const dayStr = _fmt(_calYear, _calMonth, cell);
      const isFuture = dayStr > _todayStr();
      const isStart = dayStr === _calStart;
      const rangeEnd = hoverEnd || null;
      const inR = _calStart && rangeEnd && _inRange(dayStr, _calStart, rangeEnd);
      let bg = 'transparent', color = 'var(--ink)';
      if (isStart) { bg = 'var(--accent)'; color = 'var(--on-accent)'; }
      else if (inR) { bg = 'var(--chip)'; }
      if (isFuture) color = 'var(--line)';
      grid += `<button data-day="${dayStr}" aria-label="${dayStr}"
        ${isFuture ? 'disabled' : ''}
        style="border:0;border-radius:var(--r-md);background:${bg};color:${color};
               min-height:36px;font-size:14px;cursor:${isFuture ? 'default' : 'pointer'};
               font-family:inherit">${cell}</button>`;
    }
    grid += '</div>';

    const hint = _calStart
      ? '<p style="margin:8px 0 0;font-size:14px;color:var(--muted)">Pick an end date</p>'
      : '<p style="margin:8px 0 0;font-size:14px;color:var(--muted)">Pick a start date</p>';

    return header + grid + hint;
  }

  // ── Boot ─────────────────────────────────────────────────────────────────
  function init() {
    _wrap = document.getElementById('range-scale-wrap');
    if (!_wrap) return;
    _range = _wrap.dataset.range || '30d';
    _from  = _wrap.dataset.from  || '';
    _to    = _wrap.dataset.to    || '';
    // If range is custom and we have from/to, pre-open to custom mode
    if (_range === 'custom' && _from && _to) {
      _sheetOpen = false; // chip shows; no sheet needed
    }
    const today = new Date();
    _calYear = today.getFullYear(); _calMonth = today.getMonth();
    _render();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
