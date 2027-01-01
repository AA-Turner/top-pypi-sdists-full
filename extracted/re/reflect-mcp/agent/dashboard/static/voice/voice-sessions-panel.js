/* @scry.entry
id: code.voice-sessions-panel~cead859e
kind: code
status: active
weight: 0.7
tags:
  - "topic:voice"
  - "voice"
  - "topic:voice-sessions"
  - "voice-sessions"
  - "live-sessions-control"
  - "scope:dashboard"
  - "dashboard"
summary: >
  The live-sessions control on the /voice page. The list button in the
  voice bar opens a panel that lists every voice session the server
  has on record as not ended (GET /voice/sessions), with who holds
  it, when it started and its state. The list is read-only: it has no
  End buttons since the server guards one session per user as a
  take-over (originator, question 287, 2026-12-19); a start on any page
  ends the user's other call. Calls the provider counts as live that
  the server has no open session for are listed too. The list reloads every
  3 s while the panel is open; a load that takes over 8 s or fails
  shows a Retry button. Close, a tap outside and Escape close the
  panel; Escape does not end the call while the panel is open. Also:
  voice sessions panel, sessions-btn, sessions-panel, end session
  from the dashboard, duplicate voice sessions, unheld call.
rationale: >
  The originator asked for a way to see voice sessions from the
  server's own record (2026-12-15). Ending them by hand was removed when
  a start began taking the user's other call over (question 287).
applies: >
  changing the live-sessions control, porting /voice to React,
  changing what a session row shows
seeded_questions:
  - "Where is the live voice sessions list on the dashboard?"
  - "How do I end a voice session another tab holds?"
  - "voice sessions panel read-only list"
@scry.entry.end */
/**
 * voice-sessions-panel.js — the live-sessions control (a view module).
 *
 *   installSessionsPanel({ getOwnId })
 *     getOwnId()  the registry id of this page's call, or null
 */

const LOAD_TIMEOUT_MS = 8000;
const REFRESH_MS = 3000;

const STATE_LABEL = { connecting: 'Connecting', live: 'Live', ending: 'Ending' };

let _opts = { getOwnId: () => null };
let _panel = null;
let _body = null;
let _timer = null;
let _loadSeq = 0;
let _opener = null;

function _el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

function _clock(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (isNaN(d)) return '';
  return d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
}

function _ago(seconds) {
  if (seconds == null) return '';
  if (seconds < 90) return seconds + ' s';
  return Math.round(seconds / 60) + ' min';
}

function _build() {
  const panel = _el('div');
  panel.id = 'sessions-panel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-modal', 'true');
  panel.setAttribute('aria-labelledby', 'sessions-panel-title');
  const card = _el('div', 'sp-card');
  const head = _el('div', 'sp-head');
  const title = _el('h2', null, 'Voice sessions');
  title.id = 'sessions-panel-title';
  const close = _el('button', 'sp-close', 'Close');
  close.type = 'button';
  close.addEventListener('click', closePanel);
  head.append(title, close);
  _body = _el('div', 'sp-body');
  card.append(head, _body);
  panel.append(card);
  // A tap on the dimmed area outside the card closes the panel.
  panel.addEventListener('click', (e) => { if (e.target === panel) closePanel(); });
  document.body.append(panel);
  return panel;
}

function _message(text, withRetry) {
  _body.replaceChildren(_el('p', 'sp-note', text));
  if (withRetry) {
    const retry = _el('button', 'sp-btn', 'Retry');
    retry.type = 'button';
    retry.addEventListener('click', () => { _message('Loading…', false); _load(); });
    _body.append(retry);
  }
}

function _row(s, ownId) {
  const row = _el('div', 'sp-row');
  row.dataset.id = s.id;
  row.dataset.state = s.state;
  const text = _el('div', 'sp-text');
  const mine = s.id === ownId;
  const who = (s.user || 'Unknown user') + (mine ? ' (this page)' : '');
  text.append(_el('div', 'sp-who', who));
  const bits = [STATE_LABEL[s.state] || s.state];
  if (s.started_at) bits.push('started ' + _clock(s.started_at));
  text.append(_el('div', 'sp-meta', bits.join(' · ')));
  if (s.state === 'ending') {
    text.append(_el('div', 'sp-meta',
      s.provider_live
        ? (s.provider_label || 'The voice service') + ' still counts this call as live.'
        : 'Waiting for the page that holds the call to end it.'));
  } else if (s.quiet && s.heartbeats && s.last_seen_s != null) {
    text.append(_el('div', 'sp-meta',
      'Its page has not reported for ' + _ago(s.last_seen_s) + '.'));
  }
  row.append(text);
  return row;
}

function _render(data) {
  const ownId = _opts.getOwnId();
  const rows = (data.sessions || []).map((s) => _row(s, ownId));
  for (const c of (data.unheld || [])) {
    const row = _el('div', 'sp-row');
    row.dataset.state = 'unheld';
    const text = _el('div', 'sp-text');
    text.append(_el('div', 'sp-who', 'A call this dashboard has no record of'));
    const started = c.started_unix
      ? _clock(new Date(c.started_unix * 1000).toISOString()) : '';
    text.append(_el('div', 'sp-meta',
      ((data.provider && data.provider.listed_label) || 'The voice service')
      + ' counts it as live' + (started ? ', started ' + started : '')
      + '.'));
    row.append(text);
    rows.push(row);
  }
  if (rows.length === 0) {
    _body.replaceChildren(_el('p', 'sp-note', 'No live voice sessions.'));
    return;
  }
  _body.replaceChildren(...rows);
}

async function _load() {
  const seq = ++_loadSeq;
  const ctl = new AbortController();
  const timeout = setTimeout(() => ctl.abort(), LOAD_TIMEOUT_MS);
  try {
    const r = await fetch('/voice/sessions', { signal: ctl.signal });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const data = await r.json();
    if (seq === _loadSeq && _panel && _panel.classList.contains('open')) _render(data);
  } catch (_) {
    if (seq === _loadSeq && _panel && _panel.classList.contains('open')) {
      _stopRefresh();
      _message('Could not load the sessions.', true);
    }
    return;
  } finally {
    clearTimeout(timeout);
  }
  _startRefresh();
}

function _startRefresh() {
  _stopRefresh();
  if (_panel && _panel.classList.contains('open')) {
    _timer = setTimeout(_load, REFRESH_MS);
  }
}

function _stopRefresh() {
  if (_timer) clearTimeout(_timer);
  _timer = null;
}

// Escape closes the panel and nothing else: on the voice page Escape
// otherwise ends the call (voice-main.js), so this listener runs in the
// capture phase and stops the event.
function _onKey(e) {
  if (e.key !== 'Escape') return;
  e.stopImmediatePropagation();
  e.preventDefault();
  closePanel();
}

export function openPanel() {
  if (!_panel) _panel = _build();
  _opener = document.activeElement;
  _panel.classList.add('open');
  document.addEventListener('keydown', _onKey, true);
  _message('Loading…', false);
  _load();
  const close = _panel.querySelector('.sp-close');
  if (close) close.focus();
}

export function closePanel() {
  if (!_panel) return;
  _panel.classList.remove('open');
  _loadSeq++;
  _stopRefresh();
  document.removeEventListener('keydown', _onKey, true);
  if (_opener && typeof _opener.focus === 'function') _opener.focus();
  _opener = null;
}

export function installSessionsPanel(opts) {
  _opts = Object.assign({}, _opts, opts || {});
  const btn = document.getElementById('sessions-btn');
  if (btn) btn.addEventListener('click', openPanel);
}
