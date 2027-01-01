/* @scry.entry
id: code.voice-adapter-gemini-live~7114eda8
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:voice-provider", "voice-provider", "topic:adapter", "adapter", "scope:dashboard", "dashboard", "gemini-live", "webrtc", "repeat-filter"]
summary: >
  The Gemini Live adapter of /voice in the browser, on Google's Live
  Interactions API over WebRTC (@google/genai 3.11.1, the self-hosted
  bundle genai-web-3.11.1.js beside it). connect({kind:
  'gemini_interaction_token', interaction_id, token, opening}, {emit,
  tools}) opens the microphone, connects with
  InteractionWebRTCTransport using the token only, sends the opening
  cue and returns a connection with the actions and level reads of
  voice-adapter.js. Transcript lines become user_text and agent_text
  at their stop event; each part of an Overseer line also becomes an
  agent_text with final false and the line's id, so its row is drawn
  while it speaks, output.audio start and stop become mode, a
  function_call becomes tool_call, skip_turn is answered here and
  reported as provider_tool. The repeat filter answers a second call
  of the same tool with the same target within REPEAT_WINDOW_MS with
  the first call's result and does not run it again (V3: 5 of 39
  steps repeated a call 0.4 to 2 s after the result). end() calls
  cancel(): only the page can end a Gemini call. user_vad and the
  levels come from analysers on the mic and on the remote track.
  The client gets the adapter's own fetch (makeSignalFetch): it records
  every signaling try and sends the :webrtc POST once more after a
  network failure; a failed start's error carries stage, code and the
  tries as detail, for the voice_connect report. Google drains each
  connection (interaction.requires_reconnection, then a close the client
  reports as 1006 over WebRTC): any end the page did not ask for, unless
  Google completed the interaction, is a drop, and the adapter
  reconnects to the same interaction on the same transport and mic
  (three tries; a fresh token from refreshToken when the old one is 100
  minutes old or refused), holds sends made in the gap, sends a [CALL
  RESUMED] cue when the drop cut a reply or an unanswered turn, emits
  reconnecting and reconnected, and puts close code, error text and the
  recent event types in the details of a disconnect. From 15 minutes
  on one connection it reconnects on purpose at a quiet moment, and a
  moment is not quiet while the model owes a reply to a tool's answer
  or a typed line (replyOwed, REPLY_WAIT_MS).
  Also: planned reconnect, quiet moment, reply owed, lost reply after
  tool answer, gemini-live-adapter.js, reconnect, requires_reconnection,
  drained connection, call dropped after 17 minutes, close code 1006,
  resume cue, token refresh, Gemini browser adapter, Live
  Interactions signaling, SDP signaling request failed, signaling
  retry, httpOptions fetch, connect error stage, Live
  Interactions WebRTC, function_result, input mode silent, repeat
  filter, sameTarget, duplicate tool call, cancel hang-up, local VAD.
rationale: >
  Build directive ffa47a6e (2026-12-18): the Gemini adapter with a
  repeat filter for tool calls, hang-up from the page, so the
  originator can pick Gemini Live and run V4 on a locked iPhone.
applies: >
  changing how /voice talks to Gemini Live in the browser, debugging a
  Gemini call, changing the repeat filter, upgrading @google/genai
seeded_questions:
  - "Where does /voice connect to Gemini Live in the browser?"
  - "How are repeated Gemini tool calls dropped?"
  - "How does the page end a Gemini Live call?"
  - "gemini live adapter repeat filter sameTarget"
implements: ["design.voice-provider-adapter-layer~0d5ac8c5"]
depends_on: ["report.gemini-live-interactions-v1-v3~19108ac6", "lesson.gemini-live-interactions-connections-drain-reconnect~b2ad87cf"]
@scry.entry.end */

/**
 * gemini-live-adapter.js — /voice on Gemini Live (Live Interactions,
 * WebRTC), behind the contract of voice-adapter.js. The engine loads
 * this module only when the server's connect info is of kind
 * 'gemini_interaction_token', so a user on the default provider never
 * fetches it.
 */

// esbuild bundle of @google/genai/web 3.11.1 (GoogleGenAI,
// InteractionWebRTCTransport only), minified, no further imports.

export const CAPABILITIES = Object.freeze({
  transport: 'webrtc',
  reach: 'direct_token',
  provider_vad: false,
  owns_playback: false,
  hold_mode: 'skip_turn_tool',
  silent_context: true,
  server_end: false,
  resumable: true,
});

export const HOLD_ON_NOTE =
  'HOLD ON: The originator is talking to someone else. Keep listening: ' +
  'what they say stays in your memory. Until they come back to you, ' +
  'call skip_turn for every turn, say nothing, ask nothing and call no ' +
  'other tool. They come back to you only by ' +
  'saying "Overseer", and the page then ends the hold itself. ' +
  'Any other words ("I\'m back", "I\'m done", "wake up") do not end it: ' +
  'stay silent. Never call resume().';

export const HOLD_OFF_NOTE =
  'HOLD OFF: The hold is over. The originator is back and talking to ' +
  'you again. Do NOT call skip_turn for this turn or the ones after it: ' +
  'answer them normally. What was said during the hold is in your ' +
  'memory: you may refer to it if asked, but do not answer or summarise ' +
  'it unprompted.';

// A second call of the same tool with the same target this soon after
// the first one's result is a repeat (V3: 0.4 to 2 s after the result).
export const REPEAT_WINDOW_MS = 5000;
// Two texts with this share of their words in common are one target.
export const SAME_TEXT_SHARE = 0.6;

const SILENT_TOOLS = new Set(['skip_turn']);

function _norm(v) {
  if (typeof v === 'string') {
    return v.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim();
  }
  if (v === undefined) return null;
  return JSON.stringify(v);
}

function _words(s) {
  return new Set(_norm(s).split(' ').filter(Boolean));
}

/** Do two calls' arguments name the same target? Long strings (a
 *  request's text) match when SAME_TEXT_SHARE of their words are
 *  shared; every other value must be equal after normalising. */
export function sameTarget(a, b) {
  const x = a || {}, y = b || {};
  const keys = new Set([...Object.keys(x), ...Object.keys(y)]);
  for (const k of keys) {
    const p = x[k], q = y[k];
    if (typeof p === 'string' && typeof q === 'string' && p.length > 20 && q.length > 20) {
      const wp = _words(p), wq = _words(q);
      let both = 0;
      for (const w of wp) if (wq.has(w)) both += 1;
      const all = new Set([...wp, ...wq]).size;
      if (!all || both / all < SAME_TEXT_SHARE) return false;
    } else if (_norm(p) !== _norm(q)) {
      return false;
    }
  }
  return true;
}

/**
 * The repeat filter. seen(name, args) returns the earlier call this one
 * repeats, or null; a call is a repeat while the earlier call is
 * unanswered, or answered less than windowMs ago.
 */
export function makeRepeatFilter(windowMs = REPEAT_WINDOW_MS, now = () => Date.now()) {
  const calls = [];   // {id, name, args, at, doneAt, result, isError, waiters}
  return {
    seen(name, args) {
      const t = now();
      for (let i = calls.length - 1; i >= 0; i -= 1) {
        const c = calls[i];
        if (c.doneAt !== null && t - c.doneAt > windowMs) continue;
        if (c.name === name && sameTarget(c.args, args)) return c;
      }
      return null;
    },
    add(id, name, args) {
      const c = { id, name, args, at: now(), doneAt: null, result: undefined,
        isError: false, waiters: [] };
      calls.push(c);
      while (calls.length > 50) calls.shift();
      return c;
    },
    settle(id, result, isError) {
      const c = calls.find((x) => x.id === id);
      if (!c || c.doneAt !== null) return;
      c.doneAt = now();
      c.result = result;
      c.isError = isError;
      for (const w of c.waiters.splice(0)) w(c);
    },
  };
}

let _mod = null;
// A literal specifier, so the React build bundles the client as a chunk
// and the legacy page fetches it from beside this module.
let _loader = () => import('./genai-web-3.11.1.js');
let _loading = null;

function _load() {
  if (_mod) return Promise.resolve(_mod);
  if (!_loading) {
    _loading = Promise.resolve()
      .then(() => _loader())
      .then((mod) => { _mod = mod; return mod; })
      .catch((err) => { _loading = null; throw err; });
  }
  return _loading;
}

function _rms(an, buf) {
  an.getFloatTimeDomainData(buf);
  let s = 0;
  for (let i = 0; i < buf.length; i += 1) s += buf[i] * buf[i];
  return Math.sqrt(s / buf.length);
}

/** Speech score 0..1 from an RMS level: quiet room 0, speech 1. */
export function vadScore(rms) {
  return Math.max(0, Math.min(1, (rms - 0.01) / 0.04));
}

// The signaling POST (offer SDP to Google's :webrtc URL). @google/genai
// 3.11.1 catches a fetch that throws and throws its own "WebRTC SDP
// signaling request failed." with the browser's error dropped, so the
// adapter hands the client this fetch: it records each try and tries
// once more after a network failure that was not an abort.
export const SIGNAL_RETRIES = 1;
export const SIGNAL_RETRY_MS = 400;

/**
 * A fetch for the client that records every request in `tries`:
 * {url, ms, status} or {url, ms, error_name, error, aborted, online}.
 * A request to a :webrtc URL that throws (not aborted) is sent again,
 * up to `retries` times, after `retryMs`.
 */
export function makeSignalFetch(tries, { retries = SIGNAL_RETRIES, retryMs = SIGNAL_RETRY_MS,
  base = (u, i) => globalThis.fetch(u, i), now = () => Date.now() } = {}) {
  return async (url, init) => {
    const signaling = /:webrtc(\?|$)/.test(String(url));
    for (let n = 0; ; n += 1) {
      const t = now();
      try {
        const r = await base(url, init);
        tries.push({ url: String(url).split('?')[0].slice(-80), ms: now() - t, status: r.status });
        return r;
      } catch (err) {
        const aborted = !!(init && init.signal && init.signal.aborted);
        const online = (typeof navigator !== 'undefined' && navigator && 'onLine' in navigator)
          ? navigator.onLine : null;
        tries.push({ url: String(url).split('?')[0].slice(-80), ms: now() - t,
          error_name: (err && err.name) || 'Error',
          error: String((err && err.message) || err).slice(0, 200), aborted, online });
        if (!signaling || aborted || n >= retries) throw err;
        await new Promise((res) => setTimeout(res, retryMs));
        if (init && init.signal && init.signal.aborted) throw err;
      }
    }
  };
}

/** One line for a report: what each signaling try did. */
export function describeTries(tries) {
  return tries.map((t) => (t.status !== undefined
    ? `HTTP ${t.status} in ${t.ms} ms`
    : `${t.error_name}: ${t.error} after ${t.ms} ms${t.aborted ? ' (aborted)' : ''}`
      + (t.online === false ? ' (offline)' : ''))).join('; ');
}

/** Name where a start failed and why, on the error itself: stage
 *  (mic, signaling, connect), code (HTTP status, server code or the
 *  error's name) and detail (the signaling tries). */
function _explain(err, stage, tries) {
  const e = err instanceof Error ? err : new Error(String(err));
  const msg = String(e.message || '');
  let s = stage;
  const lastTry = tries[tries.length - 1];
  if (s === 'connect' && (/signaling/i.test(msg) || (lastTry && lastTry.status === undefined))) {
    s = 'signaling';
  }
  try {
    if (!e.stage) e.stage = s;
    if (!e.code) {
      const last = tries[tries.length - 1];
      e.code = String(e.httpStatus || e.serverCode
        || (last && (last.status || last.error_name)) || e.name || '');
    }
    if (tries.length && !e.detail) e.detail = describeTries(tries);
  } catch (_) { /* a frozen error keeps what it has */ }
  return e;
}

function _toText(result, isError) {
  if (isError) {
    const msg = result && result.message ? result.message : String(result);
    return 'Error: ' + msg;
  }
  if (typeof result === 'string') return result;
  if (result === undefined || result === null) return 'ok';
  try { return JSON.stringify(result); } catch (_) { return String(result); }
}

// ── Reconnecting ─────────────────────────────────────────────────────
// Live Interactions ends each connection ("stream leg") from time to
// time, up to 60 minutes, sending interaction.requires_reconnection
// first; the client reconnects to the same interaction id and Google
// keeps the call's context (ai.google.dev Live Interactions guide, read
// 2026-12-18). Over WebRTC @google/genai 3.11.1 reports that close as
// code 1006, an error, so the adapter treats any end it did not ask for
// as a drop and reconnects, unless Google said the interaction is over.
export const RECONNECTION_EVENT = 'interaction.requires_reconnection';
export const TERMINAL_EVENTS = Object.freeze(
  ['interaction.completed', 'interaction.canceled', 'interaction.cancelled']);
// Tries per drop, and the wait before each.
export const RECONNECT_WAITS_MS = Object.freeze([0, 600, 2000]);
// A call that drops this often with nothing heard in between stops.
export const MAX_RECONNECTS = 30;
// The server mints tokens for two hours (gemini_live.TOKEN_TTL_S); past
// this age the adapter asks the server for a fresh one before it
// reconnects.
export const TOKEN_FRESH_MS = 100 * 60 * 1000;   // tokens are minted for 2 h
// The page has this long to notice a failed peer connection before the
// adapter ends the dead connection itself.
export const PC_FAILED_GRACE_MS = 3000;
// Planned reconnect. Both long Gemini calls of 2026-12-18 ended 1,022
// and 1,023 s after they connected, mid-reply, while V3 held a call
// 1,200 s with a silent mic (directive 9ce73de0; the limit is not
// documented, unverified). From PLAN_AFTER_MS on one connection the
// adapter reconnects at the first quiet moment (nothing playing, no
// turn or tool call open, no reply owed, no speech for QUIET_MS), and
// at PLAN_DEADLINE_MS whatever is happening. A requires_reconnection from
// Google starts the same wait at once.
export const PLAN_AFTER_MS = 15 * 60 * 1000;
export const PLAN_DEADLINE_MS = 16 * 60 * 1000 + 30 * 1000;
export const QUIET_MS = 1500;
// A planned reconnect also waits while the model owes a reply: a
// tool's answer or a typed line was sent and no reply has begun. On
// 2026-12-19 one planned reconnect of eight came in the same second as
// ask_reflect's answer, and the Overseer's "Handed to reflect" was
// never spoken. In the Gemini calls of 2026-12-18 to 21 the reply to a
// tool's answer began within 9.9 s in 99 of 100 cases (136 replies),
// and to a typed line or notice within 1.5 s (168). A reply that has
// not begun after REPLY_WAIT_MS is taken as not coming.
export const REPLY_WAIT_MS = 10 * 1000;
// The text the adapter sends after a reconnect when the drop cut a
// reply or a turn of the originator that was not answered.
export const RESUME_CUE = '[CALL RESUMED]';
const RECENT_MAX = 12;
const QUIET_EVENTS = new Set(['output.transcript.delta']);

function _cap(v, n = 300) {
  return v === undefined || v === null ? null : String(v).slice(0, n);
}

/** Why a connection ended, from the error @google/genai threw (or
 *  none for a clean end), for the logs. */
export function closeInfo(err) {
  if (!err) return { close_code: null, close_reason: null, error_name: null, error_text: null };
  return {
    close_code: typeof err.closeCode === 'number' ? err.closeCode : null,
    close_reason: _cap(err.reason || err.serverCode || null),
    http_status: typeof err.httpStatus === 'number' ? err.httpStatus : null,
    error_name: _cap(err.name || 'Error', 60),
    error_text: _cap(err.message || err),
  };
}

/** Whether the model still owes a reply to what was sent at owedAt (a
 *  tool's answer or a typed line; 0 when nothing is owed). */
export function replyOwed(owedAt, now = Date.now(), waitMs = REPLY_WAIT_MS) {
  return owedAt > 0 && now - owedAt < waitMs;
}

/** The text that tells the model a drop cut its reply (said: what it
 *  had said of it) or the originator's turn (heard: their words). Null
 *  when nothing was cut. */
export function resumeCue({ said = '', heard = '' } = {}) {
  if (said) {
    return `${RESUME_CUE} The line dropped for a moment while you were saying: "${
      said.slice(-400)}". Finish that answer in one or two sentences, without ` +
      'repeating what you already said.';
  }
  if (heard) {
    return `${RESUME_CUE} The line dropped for a moment just after the originator said: "${
      heard.slice(-400)}". Answer them now.`;
  }
  return null;
}

/**
 * Start the call and return its connection.
 * @param {{kind: string, interaction_id: string, token: string,
 *          api_version?: string, opening?: string}} info
 * @param {{emit: (name: string, payload: object) => void,
 *          tools?: string[],
 *          refreshToken?: () => Promise<{token: string}>}} opts
 *   refreshToken: asked for a fresh token for the same interaction
 *   when the call reconnects with an old or refused one.
 */
async function connect(info, { emit, tools = [], refreshToken = null } = {}) {
  if (!info || info.kind !== 'gemini_interaction_token') {
    throw new Error('gemini adapter: connect info of kind ' +
      (info && info.kind) + ' is not a Gemini interaction token');
  }
  const mod = _mod || await _load();
  const apiVersion = info.api_version || 'v1beta';

  // The microphone. The page owns it here (the ElevenLabs client opens
  // its own).
  let mic;
  try {
    mic = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
  } catch (err) {
    throw _explain(err, 'mic', []);
  }
  const Ctx = window.AudioContext || window.webkitAudioContext;
  const ctx = new Ctx();
  try { await ctx.resume(); } catch (_) { /* resumes on the next gesture */ }
  const micAn = ctx.createAnalyser();
  micAn.fftSize = 1024;
  ctx.createMediaStreamSource(mic).connect(micAn);
  const micBuf = new Float32Array(micAn.fftSize);
  let outAn = null;
  let outBuf = null;

  const audio = document.createElement('audio');
  audio.autoplay = true;
  audio.setAttribute('playsinline', '');
  audio.setAttribute('data-voice-provider', 'gemini_live');
  audio.style.display = 'none';
  document.body.appendChild(audio);

  let micOn = true;
  let ended = false;
  let gone = false;
  let conn = null;
  const pending = new Map();         // call_id -> {name}
  const repeats = makeRepeatFilter();
  const lines = new Map();           // transcript_id -> {source, text}
  let speaking = false;
  let listenTimer = null;
  let vadTimer = null;
  // Reconnecting (see RECONNECTION_EVENT).
  let reconnectAsked = false;       // Google sent requires_reconnection
  let terminal = null;              // Google said the interaction is over
  let reconnecting = false;
  let reconnects = 0;
  let heardSince = 0;               // events since the last (re)connect
  let idleDrops = 0;                // drops in a row with no event heard
  let pcState = null;
  let pcTimer = null;
  let planned = null;               // why a reconnect waits for quiet
  let lastVoiceAt = 0;              // the mic last carried speech
  let lastUser = '';                // the originator's last line ...
  let answered = true;              // ... and whether a reply began
  let owedAt = 0;                   // a tool's answer or a typed line went
                                    // out and no reply has begun (ms)
  const outbox = [];                // sends made while reconnecting
  const recent = [];                // [ms, event_type] of the last events
  let token = info.token;
  let tokenAt = Date.now();

  const disconnect = (reason, details) => {
    if (gone) return;
    gone = true;
    clearInterval(vadTimer);
    clearTimeout(listenTimer);
    clearTimeout(pcTimer);
    for (const t of mic.getTracks()) t.stop();
    try { ctx.close(); } catch (_) { /* ignore */ }
    audio.remove();
    emit('disconnected', { reason, resumable: false, details: details || null });
  };

  const transport = new mod.InteractionWebRTCTransport({
    mediaStream: mic,
    audioElement: audio,
    onPeerConnection: (pc) => {
      // A reconnect makes a new peer connection on the same transport.
      pcState = null;
      pc.addEventListener('track', (e) => {
        if (e.track.kind !== 'audio') return;
        outAn = ctx.createAnalyser();
        outAn.fftSize = 1024;
        ctx.createMediaStreamSource(new MediaStream([e.track])).connect(outAn);
        outBuf = new Float32Array(outAn.fftSize);
      });
      pc.addEventListener('connectionstatechange', () => {
        pcState = pc.connectionState;
        if (pc.connectionState !== 'failed') return;
        // The client fails the connection, which ends the receive loop
        // and reconnects (onDrop). If it has not after the grace, end
        // the dead connection here so the loop sees it.
        const failed = conn;
        clearTimeout(pcTimer);
        pcTimer = setTimeout(() => {
          if (failed && failed === conn && !reconnecting && !gone) {
            try { failed.detach(); } catch (_) { /* already gone */ }
          }
        }, PC_FAILED_GRACE_MS);
      });
    },
  });

  // While reconnecting, sends wait in the outbox and go out in order on
  // the new connection; a send on a connection that just died is kept
  // for the next one too.
  const send = (obj) => {
    if (reconnecting || !conn) {
      return new Promise((resolve, reject) => outbox.push({ obj, resolve, reject }));
    }
    return conn.send(obj).catch((err) => {
      if (gone || ended) throw err;
      return new Promise((resolve, reject) => outbox.push({ obj, resolve, reject }));
    });
  };
  const result = (callId, name, text) => send({
    event_type: 'function_result', call_id: callId, name, result: text,
  });

  const onCall = (ev) => {
    const id = ev.call_id;
    const name = ev.name;
    let args = ev.arguments || {};
    if (typeof args === 'string') {
      try { args = JSON.parse(args); } catch (_) { args = { text: args }; }
    }
    if (SILENT_TOOLS.has(name)) {
      // skip_turn: nothing to run; answer so the model stays quiet.
      result(id, name, 'ok');
      emit('provider_tool', { name, is_error: false, event: ev });
      return;
    }
    const earlier = repeats.seen(name, args);
    if (earlier) {
      // A repeat: answer it with the earlier call's answer, never run
      // the tool twice (two asks for one request).
      const answer = (c) => result(id, name, _toText(c.result, c.isError));
      if (earlier.doneAt !== null) answer(earlier); else earlier.waiters.push(answer);
      emit('provider_tool', { name: 'repeat_dropped', is_error: false,
        event: { call_id: id, repeat_of: earlier.id, tool: name } });
      return;
    }
    repeats.add(id, name, args);
    pending.set(id, { name });
    emit('tool_call', { id, name, args });
  };

  const onEvent = (ev) => {
    const type = ev && ev.event_type;
    heardSince += 1;
    if (!QUIET_EVENTS.has(type)) {
      recent.push([Date.now(), String(type).slice(0, 60)]);
      if (recent.length > RECENT_MAX) recent.shift();
    }
    if (type === RECONNECTION_EVENT) {
      reconnectAsked = true;
      planned = planned || 'requires_reconnection';
      console.info('[voice] gemini: Google asked for a reconnect');
      return;
    }
    if (TERMINAL_EVENTS.includes(type)) { terminal = type; return; }
    if (type === 'output.transcript.start') {
      lines.set(ev.transcript_id, { source: ev.source, text: '' });
    } else if (type === 'output.transcript.delta') {
      const l = lines.get(ev.transcript_id) || { source: ev.source, text: '' };
      l.text += ev.text || '';
      if (!l.source) l.source = ev.source;
      lines.set(ev.transcript_id, l);
      // The Overseer's line so far. Gemini sends the reply's text in
      // parts while it speaks and stops the line only when the speech
      // ends, so the page draws the row from these parts (final: false)
      // instead of waiting up to the whole reply for the stop.
      const sofar = l.text.trim();
      if (l.source !== 'user' && sofar) {
        emit('agent_text', { text: sofar, final: false, id: ev.transcript_id });
      }
    } else if (type === 'output.transcript.stop') {
      const l = lines.get(ev.transcript_id);
      lines.delete(ev.transcript_id);
      const text = l && l.text.trim();
      if (!text) return;
      if (l.source === 'user') {
        lastUser = text;
        answered = false;
        emit('user_text', { text, final: true });
      } else {
        emit('agent_text', { text, final: true, id: ev.transcript_id });
      }
    } else if (type === 'output.audio.start') {
      answered = true;
      owedAt = 0;
      clearTimeout(listenTimer);
      if (!speaking) { speaking = true; emit('mode', { mode: 'speaking' }); }
    } else if (type === 'output.audio.stop') {
      // The audio element still plays what arrived; listening once the
      // remote level is quiet, at most 1.5 s later.
      const stopAt = Date.now();
      const check = () => {
        if (!speaking) return;
        if (Date.now() - stopAt >= 1500 || conn_output() < 0.02) {
          speaking = false;
          emit('mode', { mode: 'listening' });
        } else {
          listenTimer = setTimeout(check, 100);
        }
      };
      listenTimer = setTimeout(check, 100);
    } else if (type === 'function_call') {
      answered = true;
      owedAt = 0;
      onCall(ev);
    } else if (type === 'error' || type === 'interaction.error') {
      emit('error', { code: ev.code || null, message: ev.message || 'Gemini error',
        fatal: false, context: ev });
    }
  };

  const conn_output = () => (outAn ? Math.min(1, _rms(outAn, outBuf) * 4) : 0);

  const tries = [];
  const client = () => new mod.GoogleGenAI({ apiKey: token, apiVersion,
    httpOptions: { fetch: makeSignalFetch(tries) } });
  let ai = client();
  const open = () => ai.interactions.connect(info.interaction_id,
    { transport, api_version: apiVersion }, { timeout_ms: 30000 });

  const flushOutbox = () => {
    for (const o of outbox.splice(0)) {
      conn.send(o.obj).then(o.resolve, o.reject);
    }
  };
  const dropOutbox = (err) => {
    for (const o of outbox.splice(0)) o.reject(err);
  };

  // Read one connection's events. When it ends without the page asking,
  // reconnect to the same interaction (onDrop).
  const pump = async (c) => {
    let err = null;
    try {
      for await (const ev of c.receive()) {
        if (c !== conn) return;
        onEvent(ev);
      }
    } catch (e) {
      err = e;
    }
    if (c !== conn || gone) return;
    if (ended) { disconnect('user', null); return; }
    await onDrop(err);
  };

  const onDrop = async (err) => {
    const drop = {
      ...closeInfo(err),
      reconnection_requested: reconnectAsked,
      planned,
      terminal_event: terminal,
      connection_state: pcState,
      connected_ms: Date.now() - connectedAt,
      reconnects,
      recent: recent.map(([t, type]) => [t - Date.now(), type]),
    };
    planned = null;
    console.warn('[voice] gemini connection ended', drop);
    if (terminal) {
      // Google ended the interaction itself: it cannot be resumed.
      dropOutbox(new Error('The call ended.'));
      disconnect('closed', drop);
      return;
    }
    // A reply the drop cut, or the originator's words nothing answered.
    // A line the drop cut is finished as far as it got, so its row on
    // the page is not left tentative (the new connection will not stop it).
    let said = '';
    for (const [id, l] of lines) {
      const text = l.text.trim();
      if (!text) continue;
      if (l.source === 'user') {
        lastUser = text;
        answered = false;
        emit('user_text', { text, final: true });
      } else {
        said = text;
        emit('agent_text', { text, final: true, id });
      }
    }
    const cue = resumeCue({ said, heard: answered ? '' : lastUser });
    lines.clear();
    if (speaking) { speaking = false; emit('mode', { mode: 'listening' }); }
    // A connection that ended before Google sent anything is no
    // progress; two of those in a row end the call.
    idleDrops = heardSince === 0 ? idleDrops + 1 : 0;
    if (reconnects >= MAX_RECONNECTS || idleDrops >= 2) {
      dropOutbox(new Error('The call could not reconnect.'));
      emit('error', { code: 'reconnect_limit', message: 'The call kept dropping and was ended.',
        fatal: true, context: drop });
      disconnect('error', { ...drop, gave_up: 'reconnect_limit' });
      return;
    }
    reconnecting = true;
    const t0 = Date.now();
    const failures = [];
    let fresh = Date.now() - tokenAt > TOKEN_FRESH_MS;
    const old = conn;
    try { old.detach(); } catch (_) { /* already closed */ }
    for (let i = 0; i < RECONNECT_WAITS_MS.length; i += 1) {
      emit('reconnecting', { ...drop, attempt: i + 1 });
      if (RECONNECT_WAITS_MS[i]) await new Promise((r) => setTimeout(r, RECONNECT_WAITS_MS[i]));
      if (ended || gone) break;
      try {
        if (fresh && refreshToken) {
          const got = await refreshToken();
          if (got && got.token) { token = got.token; tokenAt = Date.now(); ai = client(); }
          fresh = false;
        }
        tries.length = 0;
        const c = await open();
        if (ended || gone) {
          try { await c.cancel(); } catch (_) { /* over */ }
          break;
        }
        conn = c;
        reconnecting = false;
        reconnectAsked = false;
        reconnects += 1;
        heardSince = 0;
        connectedAt = Date.now();
        flushOutbox();
        pump(c);
        emit('reconnected', { ...drop, attempt: i + 1, ms: Date.now() - t0,
          resumed: cue ? 'cue' : null });
        if (cue) send({ event_type: 'input', content: [{ type: 'text', text: cue }] }).catch(() => {});
        return;
      } catch (e) {
        failures.push(closeInfo(e));
        const status = e && e.httpStatus;
        if (status === 401 || status === 403 || /auth/i.test(String(e && e.message))) fresh = true;
      }
    }
    reconnecting = false;
    if (ended) { dropOutbox(new Error('The call ended.')); disconnect('user', null); return; }
    if (gone) return;
    dropOutbox(new Error('The call could not reconnect.'));
    const details = { ...drop, reconnect_failures: failures };
    emit('error', { code: 'reconnect_failed',
      message: 'Google ended the call and it could not reconnect.', fatal: true, context: details });
    disconnect('error', details);
  };

  // Reconnect on purpose at a quiet moment: detach the connection, so
  // its receive loop ends and onDrop opens a new one.
  const checkPlanned = () => {
    if (reconnecting || ended || gone || !conn) return;
    const age = Date.now() - connectedAt;
    if (!planned && age >= PLAN_AFTER_MS) planned = 'connection_age';
    if (!planned) return;
    const quiet = !speaking && answered && pending.size === 0 && lines.size === 0
      && !replyOwed(owedAt) && Date.now() - lastVoiceAt >= QUIET_MS;
    if (!quiet && age < PLAN_DEADLINE_MS) return;
    console.info('[voice] gemini: planned reconnect,', planned, quiet ? 'quiet' : 'deadline');
    try { conn.detach(); } catch (_) { /* already closed */ }
  };

  let connectedAt = Date.now();
  try {
    conn = await open();
  } catch (err) {
    for (const t of mic.getTracks()) t.stop();
    try { ctx.close(); } catch (_) { /* ignore */ }
    audio.remove();
    throw _explain(err, 'connect', tries);
  }
  if (tries.length > 1) {
    // Connected on a later try: say so, so a flaky network shows up.
    console.warn('[voice] gemini signaling retried:', describeTries(tries));
  }

  // user_vad from the mic, every 100 ms (provider_vad is false).
  // The same timer runs the planned reconnect (PLAN_AFTER_MS).
  vadTimer = setInterval(() => {
    if (gone) return;
    if (micOn) {
      const score = vadScore(_rms(micAn, micBuf));
      if (score >= 0.5) lastVoiceAt = Date.now();
      emit('user_vad', { score });
    }
    checkPlanned();
  }, 100);

  connectedAt = Date.now();
  pump(conn);

  emit('connected', { provider_session_id: info.interaction_id });
  if (info.opening) {
    send({ event_type: 'input', content: [{ type: 'text', text: info.opening }] })
      .catch(() => {});
  }

  return {
    async end() {
      if (ended) return;
      ended = true;
      if (!reconnecting) {
        try { await conn.cancel(); } catch (_) { /* already over */ }
      }
      dropOutbox(new Error('The call ended.'));
      disconnect('user', null);
    },
    send_context(text) {
      return send({ event_type: 'input', mode: 'silent',
        content: [{ type: 'text', text }] });
    },
    send_user_text(text) {
      owedAt = Date.now();
      return send({ event_type: 'input', content: [{ type: 'text', text }] });
    },
    mute_output(muted) { audio.muted = !!muted; },
    hold(on) { this.send_context(on ? HOLD_ON_NOTE : HOLD_OFF_NOTE); },
    tool_result(id, value, is_error = false) {
      const p = pending.get(id);
      if (!p) return;
      pending.delete(id);
      owedAt = Date.now();
      // The call's own answer first, then any repeat waiting on it.
      result(id, p.name, _toText(value, is_error)).catch(() => {});
      repeats.settle(id, value, is_error);
    },
    set_mic(on) {
      micOn = !!on;
      for (const t of mic.getAudioTracks()) t.enabled = micOn;
    },
    input_level() { return micOn ? Math.min(1, _rms(micAn, micBuf) * 4) : 0; },
    output_level() { return conn_output(); },
  };
}

export const adapter = Object.freeze({
  name: 'gemini_live',
  client_name: '@google/genai',
  capabilities: CAPABILITIES,
  /** Plug in the client loader: a function returning the module (a
   *  promise of {GoogleGenAI, InteractionWebRTCTransport}). */
  useClient(loader) {
    if (typeof loader !== 'function') return;
    _loader = loader;
    if (!_mod) _loading = null;
  },
  preload() { return _load().then(() => undefined); },
  ready() { return !!_mod; },
  connect,
});
