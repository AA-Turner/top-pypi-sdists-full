/* @scry.entry
id: code.voice-turn-log-js~fd09f785
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:turn-taking", "turn-taking", "topic:instrumentation", "instrumentation", "scope:dashboard", "dashboard"]
summary: >
  Page side of the /voice turn-signal log (unit U0 of
  design.voice-turn-queue~dda47cfd). withTurnLog(handlers) wraps the
  engine's handlers for the voice adapter's events (voice-adapter.js)
  and toolsWithTurnLog(tools) the page's tools, so each signal is
  recorded before the page's own handler runs; attachTurnLog(session, {musicPlaying})
  wraps the connection's send_user_text and send_context and polls
  input_level/output_level every 100 ms. vad_score and volume are
  kept as 500 ms min/max windows. Events are batched and posted to
  POST /voice/turns/log every 3 s and on disconnect. Observes only:
  nothing the originator hears or sees changes. Also: voice-turn-log.js,
  withTurnLog, attachTurnLog, turn signal log, vad window, volume
  window, mode change log, injection log, contextual update log, U0.
rationale: >
  The FloorTracker (U1) ships with guessed thresholds; U4 sets them from
  the timings this module records in live sessions.
applies: changing what /voice logs about turns, adding a turn signal, debugging voice-turns.jsonl contents, wiring U1 FloorTracker inputs
seeded_questions:
  - "What does the /voice page log about turn taking?"
  - "voice turn log batching vad volume window"
  - "How are injections and contextual updates logged on /voice?"
@scry.entry.end */

/**
 * Event kinds (every event also has t = Date.now() and conv):
 *   session_start, session_end {reason, details}
 *                                    details (endDetail): why the call
 *                                    ended when the page did not end it:
 *                                    close_code, close_reason, error_text,
 *                                    reconnection_requested, recent ...
 *   provider_error {code, message, fatal}   the adapter's error event
 *   reconnect {phase, attempt, ms, close_code, error_text,
 *              reconnection_requested, planned}   the provider's connection
 *                                    dropped (phase 'drop', one per try)
 *                                    and came back (phase 'back')
 *   mode {mode}                      the mode event, logged on change only
 *   vad {n, min, max}                user_vad scores, one per 500 ms window
 *   vol {in_min, in_max, out_min, out_max, music}   one per 500 ms window
 *   user_transcript {text, injected} final user transcript
 *   agent_response {text}            the reply's final text
 *   agent_partial {id, text}          the first part of a reply that
 *                                    comes in parts (Gemini), once per
 *                                    line: when its row was first drawn
 *   interruption {event}, correction {event}
 *   inject {text, floor}             send_user_text (starts a turn);
 *                                    floor = {state, originator_ms,
 *                                    overseer_ms} at send, when the
 *                                    session passed floorSnapshot
 *   context {text}                   send_context
 *   tool_call {name}, tool_return {name}
 *   skip_turn {reason, event}         the agent took a silent turn
 *                                    (provider_tool for the provider's
 *                                    skip_turn tool, unit H1 of
 *                                    design.voice-overseer-hold); reason is
 *                                    null when the event does not carry it
 *   hold_start {reason, music_paused}, hold_mute {via},
 *   hold_resume {via, text, held_ms}, hold_clear {why, held_ms}
 *                                    the Overseer hold (unit H2)
 *   chip_passed {label, call, to}    a typed line began with a suggestion
 *                                    chip's label and the page ran no
 *                                    command for it (design R11a, C6);
 *                                    a chip that ran is a page_do or
 *                                    go_to_page row with how: 'chip'
 */


const POLL_MS = 100;
const WINDOW_MS = 500;
const FLUSH_MS = 3000;
// Weblab voice-multi-pane (T1): a final spoken row is flushed within
// FAST_FLUSH_MS of landing, so a mirror pane shows it in about 2 s
// instead of waiting for the 3 s timer (design
// overseer-multi-pane-call-sync, section 4.6, unit M7).
const FAST_FLUSH_MS = 500;
const FAST_KINDS = new Set(['user_transcript', 'agent_response']);
const MAX_BUFFER = 2000;
const MAX_BATCH = 500;
// Messages the page sends to start a turn (ask results, progress of a
// running ask, report notices).
const INJECT_RE = /^\[(REFLECT RESULT|REFLECT PROGRESS|REPORT NOTICE)\]: /;

let _buf = [];
let _conv = null;
let _session = null;
let _musicPlaying = () => false;  // from the session, not voice-music.js
let _floorSnapshot = null;        // from the session, not voice-turns.js
let _pollTimer = null;
let _flushTimer = null;
let _lastMode = null;
let _fastFlush = false;
let _fastTimer = null;
const _partialSeen = new Set();   // line ids whose first part is logged
let _vad = null;   // {n, min, max} for the current window
let _vol = null;   // {in_min, in_max, out_min, out_max}
let _winStart = 0;

function _push(kind, data = {}) {
  try {
    _buf.push({ kind, t: Date.now(), conv: _conv, ...data });
    if (_buf.length > MAX_BUFFER) _buf.splice(0, _buf.length - MAX_BUFFER);
    if (_fastFlush && FAST_KINDS.has(kind)) _scheduleFastFlush();
  } catch (_) { /* logging never breaks the session */ }
}

// Debounce: one flush FAST_FLUSH_MS after the first final row waiting;
// rows that land meanwhile ride the same post. The 3 s timer still runs.
function _scheduleFastFlush() {
  if (_fastTimer) return;
  _fastTimer = setTimeout(() => {
    _fastTimer = null;
    _flush(false);
  }, FAST_FLUSH_MS);
}

/**
 * Weblab voice-multi-pane: on (T1) flushes final user_transcript and
 * agent_response rows within 0.5 s; off (C) leaves the 3 s timer alone.
 */
export function setFastFlush(on) {
  _fastFlush = !!on;
  if (!_fastFlush && _fastTimer) {
    clearTimeout(_fastTimer);
    _fastTimer = null;
  }
}

function _flush(final = false) {
  while (_buf.length > 0) {
    const events = _buf.splice(0, MAX_BATCH);
    try {
      fetch('/voice/turns/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ events }),
        keepalive: final,
      }).catch(() => {});
    } catch (_) { /* ignore */ }
  }
}

function _num(fn) {
  try {
    const v = typeof fn === 'function' ? fn() : null;
    return typeof v === 'number' && isFinite(v) ? v : null;
  } catch (_) { return null; }
}

function _mm(acc, key, v) {
  if (v === null) return;
  const lo = key + '_min', hi = key + '_max';
  acc[lo] = acc[lo] === undefined ? v : Math.min(acc[lo], v);
  acc[hi] = acc[hi] === undefined ? v : Math.max(acc[hi], v);
}

function _closeWindow() {
  if (_vad && _vad.n > 0) _push('vad', { ..._vad });
  if (_vol && Object.keys(_vol).length > 0) {
    let music = false;
    try { music = !!_musicPlaying(); } catch (_) { /* ignore */ }
    _push('vol', { ..._vol, music });
  }
  _vad = null;
  _vol = null;
  _winStart = Date.now();
}

function _poll() {
  if (_session) {
    _vol = _vol || {};
    _mm(_vol, 'in', _num(() => _session.input_level()));
    _mm(_vol, 'out', _num(() => _session.output_level()));
  }
  if (Date.now() - _winStart >= WINDOW_MS) _closeWindow();
}

// Keys of a disconnect's details kept in the logs, and their caps.
const DETAIL_KEYS = ['close_code', 'close_reason', 'http_status', 'error_name',
  'error_text', 'reconnection_requested', 'terminal_event', 'connection_state',
  'connected_ms', 'reconnects', 'gave_up', 'planned', 'message'];

/**
 * Why a call ended, for session_end and POST /voice/session/ended:
 * {reason, close_code, close_reason, error_text, ...} from the adapter's
 * disconnected payload. Reads both the Gemini adapter's details and the
 * ElevenLabs client's ({reason, message, context: CloseEvent}).
 */
export function endDetail(reason, details) {
  const d = details && typeof details === 'object' ? details : {};
  const out = { reason: reason || null };
  for (const k of DETAIL_KEYS) {
    const v = d[k];
    if (v === undefined || v === null) continue;
    out[k] = typeof v === 'number' || typeof v === 'boolean' ? v : String(v).slice(0, 300);
  }
  const ctx = d.context && typeof d.context === 'object' ? d.context : null;
  if (ctx) {
    if (out.close_code === undefined && typeof ctx.code === 'number') out.close_code = ctx.code;
    if (out.close_reason === undefined && ctx.reason) out.close_reason = String(ctx.reason).slice(0, 300);
  }
  if (out.error_text === undefined && d.message) out.error_text = String(d.message).slice(0, 300);
  if (out.error_text === undefined && d.error) out.error_text = String(d.error).slice(0, 300);
  if (Array.isArray(d.recent)) out.recent = d.recent.slice(-12);
  if (Array.isArray(d.reconnect_failures)) {
    out.reconnect_failures = d.reconnect_failures.slice(-6).map((f) => endDetail(null, f));
  }
  return out;
}

function _stop(reason, details) {
  if (_pollTimer) clearInterval(_pollTimer);
  if (_flushTimer) clearInterval(_flushTimer);
  _pollTimer = null;
  _flushTimer = null;
  _closeWindow();
  const data = { reason: reason || null };
  if (details) data.details = endDetail(reason, details);
  _push('session_end', data);
  _session = null;
  _lastMode = null;
  _flush(true);
}

function _evt(e) {
  if (e === undefined || e === null) return null;
  try { return JSON.parse(JSON.stringify(e)); } catch (_) { return String(e); }
}

/** Call wrapped(...) after logging; a logging error never blocks orig. */
function _wrap(orig, log) {
  return (...args) => {
    try { log(...args); } catch (_) { /* ignore */ }
    return orig ? orig(...args) : undefined;
  };
}

function _wrapTool(name, fn) {
  return (params) => {
    // The arguments go in the row so a bad call (a music query that was
    // the whole spoken phrase) can be read from the log alone.
    _push('tool_call', { name, arguments: _evt(params) });
    const done = () => _push('tool_return', { name });
    let res;
    try {
      res = fn(params);
    } catch (err) {
      done();
      throw err;
    }
    if (res && typeof res.then === 'function') {
      return res.then((v) => { done(); return v; }, (err) => { done(); throw err; });
    }
    done();
    return res;
  };
}

/**
 * Record a page event in the turn log, e.g. the Overseer hold's
 * hold_start / hold_mute / hold_resume / hold_clear (unit H2).
 */
export function turnLogEvent(kind, data = {}) { _push(kind, data); }

/** The reason the LLM gave for a skip_turn, if the event carries one. */
export function skipReason(e) {
  if (!e || typeof e !== 'object') return null;
  for (const src of [e.parameters, e.params, e.arguments, e.tool_parameters, e]) {
    let v = src;
    if (typeof v === 'string') {
      try { v = JSON.parse(v); } catch (_) { continue; }
    }
    if (v && typeof v === 'object' && typeof v.reason === 'string' && v.reason) {
      return v.reason;
    }
  }
  return null;
}

/**
 * Wrap the engine's handlers for the adapter's events (voice-adapter.js)
 * so every turn signal is recorded before the handler runs.
 */
export function withTurnLog(handlers) {
  const o = { ...handlers };
  o.connected = _wrap(handlers.connected, ({ provider_session_id } = {}) => {
    _conv = provider_session_id || null;
    _lastMode = 'listening';
    _push('session_start');
  });
  o.disconnected = _wrap(handlers.disconnected, ({ reason, details } = {}) => {
    _stop(reason, details);
  });
  o.error = _wrap(handlers.error, ({ code, message, fatal } = {}) => {
    _push('provider_error', { code: code === undefined ? null : code,
      message: String(message || '').slice(0, 300), fatal: !!fatal });
  });
  for (const [name, phase] of [['reconnecting', 'drop'], ['reconnected', 'back']]) {
    o[name] = _wrap(handlers[name], (p = {}) => {
      _push('reconnect', { phase, attempt: p.attempt || null,
        ms: typeof p.ms === 'number' ? p.ms : null,
        close_code: p.close_code === undefined ? null : p.close_code,
        error_text: p.error_text ? String(p.error_text).slice(0, 300) : null,
        reconnection_requested: !!p.reconnection_requested,
        connected_ms: typeof p.connected_ms === 'number' ? p.connected_ms : null,
        planned: p.planned || null, resumed: p.resumed || null });
    });
  }
  o.mode = _wrap(handlers.mode, ({ mode } = {}) => {
    if (mode === _lastMode) return;
    _lastMode = mode;
    _push('mode', { mode });
  });
  o.user_text = _wrap(handlers.user_text, ({ text: message } = {}) => {
    const text = typeof message === 'string' ? message : String(message);
    _push('user_transcript', { text, injected: INJECT_RE.test(text) });
  });
  o.agent_text = _wrap(handlers.agent_text, ({ text: message, final, id } = {}) => {
    const text = typeof message === 'string' ? message : String(message);
    if (final === false) {
      if (_partialSeen.has(id)) return;
      if (_partialSeen.size > 200) _partialSeen.clear();
      _partialSeen.add(id);
      _push('agent_partial', { id: id === undefined ? null : id, text });
      return;
    }
    _push('agent_response', { text });
  });
  o.user_vad = _wrap(handlers.user_vad, ({ score } = {}) => {
    if (typeof score !== 'number') return;
    _vad = _vad || { n: 0 };
    _vad.n += 1;
    _vad.min = _vad.min === undefined ? score : Math.min(_vad.min, score);
    _vad.max = _vad.max === undefined ? score : Math.max(_vad.max, score);
  });
  o.interrupted = _wrap(handlers.interrupted, ({ event } = {}) => {
    _push('interruption', { event: _evt(event) });
  });
  o.agent_correction = _wrap(handlers.agent_correction, ({ event } = {}) => {
    _push('correction', { event: _evt(event) });
  });
  o.provider_tool = _wrap(handlers.provider_tool, ({ name, event } = {}) => {
    if (name !== 'skip_turn') return;
    _push('skip_turn', { reason: skipReason(event), event: _evt(event) });
  });
  return o;
}

/** Wrap the page's tools so each call and each return is recorded. */
export function toolsWithTurnLog(tools) {
  const o = {};
  for (const [name, fn] of Object.entries(tools || {})) {
    o[name] = _wrapTool(name, fn);
  }
  return o;
}

/** Log injections and context notes, start level polling. */
export function attachTurnLog(session, { musicPlaying, floorSnapshot } = {}) {
  if (!session) return session;
  _session = session;
  // The music flag comes from the caller, as the FloorTracker's does, so
  // the turn modules never import voice-music.js (spec boundary note).
  if (musicPlaying) _musicPlaying = musicPlaying;
  if (floorSnapshot) _floorSnapshot = floorSnapshot;
  for (const [method, kind] of [['send_user_text', 'inject'],
                                ['send_context', 'context']]) {
    const orig = session[method];
    if (typeof orig !== 'function' || orig.__turnLogged) continue;
    const wrapped = function (text, ...rest) {
      const data = { text: typeof text === 'string' ? text : String(text) };
      if (kind === 'inject' && _floorSnapshot) {
        try { data.floor = _floorSnapshot(); } catch (_) { /* never break */ }
      }
      _push(kind, data);
      return orig.call(this, text, ...rest);
    };
    wrapped.__turnLogged = true;
    session[method] = wrapped;
  }
  _winStart = Date.now();
  if (!_pollTimer) _pollTimer = setInterval(_poll, POLL_MS);
  if (!_flushTimer) _flushTimer = setInterval(() => _flush(false), FLUSH_MS);
  return session;
}
