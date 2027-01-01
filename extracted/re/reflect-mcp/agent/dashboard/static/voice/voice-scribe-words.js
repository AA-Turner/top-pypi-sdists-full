/* <!-- @scry.entry
id: code.voice-scribe-words~b1472218
kind: code
status: active
weight: 0.6
tags:
  - "topic:voice"
  - "voice"
  - "topic:live-words"
  - "live-words"
  - "topic:scribe"
  - "scribe"
  - "topic:multi-pane"
  - "multi-pane"
  - "scope:dashboard"
  - "dashboard"
summary: >
  Live words for a phone call (unit LW1 of weblab voice-multi-pane). The
  page that holds the call taps the call's own microphone stream (the one
  the provider's client opened, no second microphone), resamples it to
  16 kHz 16-bit PCM and streams it to ElevenLabs realtime Scribe
  (scribe_v2_realtime, commit by VAD). partial_transcript carries the text
  of the phrase so far; committed_transcript ends the phrase, and its text
  joins the turn so far. onWords gets the whole turn heard so far each time
  it changes, the same shape LiveWords gives the browser recognizer, so the
  words go to POST /voice/live/words and the other panes draw them every
  second or so while the originator speaks. Each phrase is judged for echo
  (isEcho) before it counts. The page's token route mints a short-lived
  Scribe token (the API key never reaches the page) and charges one block
  of BLOCK_MS against the $5 a day cap; the tap closes and takes a new
  token at the end of each block. Mute, hold, hang up and any error close
  the socket and the tap, silently: the call behaves as it did without
  words. A socket that closes or errors, or a token that fails to arrive,
  gets a new socket and token after a backoff (1 s doubling to 30 s, 8
  failures in a row with no word from the socket, then it gives up for the
  call); the close code and reason go to the turn log (scribe_close). A
  new socket inside the paid block runs only for what is left of it. A
  refused token (cap reached, not in the weblab) or an auth_error,
  quota_exceeded or unaccepted_terms message turns it off for the call. turnDone() starts the next turn empty and drops partials that
  arrive late for the turn the provider already ended. Also: realtime
  Scribe, scribe_v2_realtime, partial_transcript, committed_transcript,
  16 kHz PCM, ScriptProcessor tap, Resampler, ScribeWords, phone live
  words, iPhone live words, word by word, second mic tap, token route,
  single-use token, block metering, LW1.
rationale: >
  ElevenLabs sends the originator's words only when the turn ends and the
  browser recognizer is off on iPhone, so a phone call had no in-progress
  words for the other panes; the research (research.voice-phone-live-words-source~b824c765)
  measured realtime Scribe as the one source that works there.
applies: >
  changing live words on a phone, changing the Scribe socket or its
  messages, changing how long one token's block lasts, debugging words
  that stop mid-call, changing what stops the tap
seeded_questions:
  - "How do live words work on a phone call?"
  - "What stops the Scribe tap?"
  - "Why does the Scribe socket reconnect every ten minutes?"
  - "voice scribe words resample 16 kHz"
  - "Does the Scribe API key reach the page?"
@scry.entry.end --> */

/** The realtime Scribe socket; the single-use token goes in the query. */
export const SCRIBE_URL = 'wss://api.elevenlabs.io/v1/speech-to-text/realtime';
export const TARGET_RATE = 16000;
/** One token pays for this much wall time (the server charges per block). */
export const BLOCK_MS = 10 * 60 * 1000;
/** After the provider's final words, partials for that turn are dropped
 *  until the commit arrives, but no longer than this. */
const LATE_PARTIAL_MS = 3000;
/** Error types the socket may send that do not end the tap. */
const SOFT_ERRORS = new Set(['commit_throttled', 'insufficient_audio_activity']);
/** Error types that mean it will not work again this call (the key, the
 *  terms, the account's quota): the tap stops for the call. Any other
 *  error or a closed socket gets a new socket after a backoff. */
const HARD_ERRORS = new Set(['auth_error', 'quota_exceeded', 'unaccepted_terms']);
/** Wait before a new socket after a failure: 1 s, doubling, up to 30 s. */
const RETRY_BASE_MS = 1000;
const RETRY_MAX_MS = 30000;
/** Failures in a row, with no word from the socket between, before it
 *  gives up for the call. The count starts over when a socket works. */
const MAX_ATTEMPTS = 8;
const SEND_AT = 3200; // samples per chunk sent: 200 ms at 16 kHz

/** Box-filter resampler: Float32 samples at `from` Hz to `to` Hz. */
export class Resampler {
  constructor(from, to = TARGET_RATE) {
    this.ratio = from / to;
    this.acc = 0;
    this.filled = 0;
  }

  push(samples) {
    const out = [];
    for (let i = 0; i < samples.length; i++) {
      let left = 1;
      while (left > 1e-9) {
        const take = Math.min(this.ratio - this.filled, left);
        this.acc += samples[i] * take;
        this.filled += take;
        left -= take;
        if (this.filled >= this.ratio - 1e-9) {
          out.push(this.acc / this.ratio);
          this.acc = 0;
          this.filled = 0;
        }
      }
    }
    return Float32Array.from(out);
  }
}

/** 16-bit little-endian PCM bytes of Float32 samples in -1..1. */
export function toPcm16(samples) {
  const out = new Int16Array(samples.length);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    out[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return out;
}

export function pcmBase64(pcm16, g = globalThis) {
  const bytes = new Uint8Array(pcm16.buffer, pcm16.byteOffset, pcm16.byteLength);
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) {
    bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  }
  return g.btoa(bin);
}

/**
 * The browser tap: the call's microphone stream through Web Audio,
 * resampled, as chunks of 16 kHz PCM. Returns {stop()} or null when the
 * browser cannot (no Web Audio, no audio track).
 */
export function createTap(stream, onPcm, g = globalThis) {
  const Ctor = g.AudioContext || g.webkitAudioContext;
  const track = stream && stream.getAudioTracks ? stream.getAudioTracks()[0] : null;
  if (!Ctor || !track) return null;
  let ctx, src, proc;
  try {
    ctx = new Ctor();
    const rs = new Resampler(ctx.sampleRate);
    src = ctx.createMediaStreamSource(stream);
    proc = ctx.createScriptProcessor(4096, 1, 1);
    let pending = new Float32Array(0);
    proc.onaudioprocess = (e) => {
      const got = rs.push(e.inputBuffer.getChannelData(0));
      const all = new Float32Array(pending.length + got.length);
      all.set(pending); all.set(got, pending.length);
      let at = 0;
      for (; all.length - at >= SEND_AT; at += SEND_AT) onPcm(toPcm16(all.subarray(at, at + SEND_AT)));
      pending = all.slice(at);
    };
    src.connect(proc);
    // A ScriptProcessor runs only while connected; it writes nothing.
    proc.connect(ctx.destination);
    if (ctx.state === 'suspended' && ctx.resume) ctx.resume().catch(() => {});
  } catch (_) {
    try { if (ctx && ctx.close) ctx.close(); } catch (__) { /* ignore */ }
    return null;
  }
  return {
    stop() {
      try { src.disconnect(); } catch (_) { /* ignore */ }
      try { proc.onaudioprocess = null; proc.disconnect(); } catch (_) { /* ignore */ }
      try { if (ctx.close) ctx.close().catch(() => {}); } catch (_) { /* ignore */ }
    },
  };
}

/**
 * Scribe words for one call. onWords(text) gets the whole turn heard so
 * far, each time it changes (empty text when nothing of it is left).
 * Dependencies are injected so a test needs no browser:
 *   getToken()          Promise<string|null>; null (or a throw) = refused
 *   getKeyterms()       the words the socket is biased toward (the shared
 *                       voice vocabulary), read after each token
 *   openSocket(url)     a WebSocket-like: onopen onmessage onerror onclose
 *                       send close readyState
 *   makeTap(stream, f)  {stop()} feeding f(Int16Array) or null
 *   isEcho(text)        true when the phrase is the Overseer's own voice
 */
export class ScribeWords {
  constructor({ getToken, getKeyterms = () => [], openSocket, makeTap = createTap, onWords, isEcho = () => false,
    log = () => {}, now = () => Date.now(), blockMs = BLOCK_MS,
    setTimer = (f, ms) => setTimeout(f, ms), clearTimer = (t) => clearTimeout(t),
    encode = pcmBase64 } = {}) {
    Object.assign(this, { _getToken: getToken, _getKeyterms: getKeyterms, _openSocket: openSocket, _makeTap: makeTap,
      _onWords: onWords || (() => {}), _isEcho: isEcho, _log: log, _now: now,
      _blockMs: blockMs, _setTimer: setTimer, _clearTimer: clearTimer, _encode: encode });
    this._on = false;       // the call wants live words
    this._paused = false;   // muted
    this._held = false;     // on hold
    this._dead = false;     // it cannot run for this call
    this._stream = null;
    this._gen = 0;          // a socket's messages count only while its gen is current
    this._ws = null;
    this._tap = null;
    this._timer = null;
    this._retryTimer = null; // waiting out a backoff before a new socket
    this._attempts = 0;      // failures in a row
    this._openedAt = 0;      // when the current socket opened
    this._blockStart = null; // when the block being streamed began
    this._opening = false;
    this._carry = [];       // committed phrases of this turn
    this._partial = '';
    this._last = '';
    this._lateUntil = 0;    // partials are late for an ended turn until this time
    this._phraseSeen = false;
  }

  /** The call is live: words may run once the call's stream is known. */
  start() { this._on = true; this._dead = false; this._attempts = 0; this._reset(); this._sync(); }
  /** The call ended. */
  stop() {
    this._on = false; this._stream = null; this._attempts = 0; this._blockStart = null;
    this._reset(); this._sync();
  }
  /** The call's microphone stream (the one the provider's client opened). */
  noteStream(stream) {
    const changed = (stream || null) !== this._stream;
    this._stream = stream || null;
    // A new stream (the provider's client restarted the mic) needs a new tap.
    if (changed && this._ws) this._close();
    this._sync();
  }
  /** Muted: close the socket and the tap, drop the turn so far. */
  pause(on) { this._paused = !!on; this._reset(); this._sync(); }
  /** On hold: close the socket and the tap. */
  setHeld(on) { this._held = !!on; this._reset(); this._sync(); }

  /** The provider sent this turn's final words: the next turn starts empty. */
  turnDone() {
    this._lateUntil = this._phraseSeen ? this._now() + LATE_PARTIAL_MS : 0;
    this._reset();
  }

  get on() { return this._on; }
  get running() { return !!this._ws; }
  get dead() { return this._dead; }

  _reset() { this._carry = []; this._partial = ''; this._last = ''; this._phraseSeen = false; }
  _wanted() { return this._on && !this._paused && !this._held && !this._dead && !!this._stream; }

  _sync() {
    if (this._wanted()) { if (!this._ws && !this._opening) this._open(); return; }
    this._close();
  }

  async _open() {
    const gen = ++this._gen;
    this._opening = true;
    let token = null;
    let threw = false;
    try { token = await this._getToken(); } catch (_) { token = null; threw = true; }
    if (gen !== this._gen) return;
    this._opening = false;
    // A token that never arrived (network, the server's 5xx) is tried
    // again; one the server refused (null: cap reached, not in the weblab) is final.
    if (threw) { this._retry('token_error', {}); return; }
    if (!token) { this._fail('token_refused'); return; }
    let ws;
    try {
      ws = this._openSocket(SCRIBE_URL + '?model_id=scribe_v2_realtime&audio_format=pcm_16000'
        + '&commit_strategy=vad&vad_silence_threshold_secs=1.0&token=' + encodeURIComponent(token)
        + this._getKeyterms().map((t) => '&keyterms=' + encodeURIComponent(t)).join(''));
    } catch (_) { this._retry('socket_open', {}); return; }
    this._ws = ws;
    ws.onopen = () => {
      if (gen !== this._gen) return;
      this._tap = this._makeTap(this._stream, (pcm) => this._send(ws, pcm));
      if (!this._tap) { this._fail('no_tap'); return; }
      this._openedAt = this._now();
      // A new socket inside the paid block runs only for what is left of
      // it; the server charges a new block only when the last is over.
      let left = this._blockMs;
      if (this._blockStart !== null && this._now() - this._blockStart < this._blockMs) {
        left = this._blockMs - (this._now() - this._blockStart);
      } else { this._blockStart = this._now(); }
      this._log('scribe_open', { block_ms: left, attempt: this._attempts });
      this._timer = this._setTimer(() => this._rollover(), left);
    };
    ws.onmessage = (ev) => { if (gen === this._gen) this._message(ev && ev.data); };
    ws.onerror = (ev) => { if (gen === this._gen) this._retry('socket_error', this._closeInfo(ev)); };
    ws.onclose = (ev) => {
      if (gen === this._gen && this._ws === ws) this._retry('socket_closed', this._closeInfo(ev));
    };
  }

  /** The close code and reason of a close event, for the turn log. */
  _closeInfo(ev) {
    const o = {};
    if (ev && typeof ev.code === 'number') o.code = ev.code;
    if (ev && typeof ev.reason === 'string' && ev.reason) o.reason = ev.reason.slice(0, 120);
    return o;
  }

  _send(ws, pcm) {
    if (ws !== this._ws || ws.readyState !== 1) return;
    try {
      ws.send(JSON.stringify({ message_type: 'input_audio_chunk',
        audio_base_64: this._encode(pcm), sample_rate: TARGET_RATE }));
    } catch (_) { this._retry('send', {}); }
  }

  /** The block is paid for: close, and take a new token (a new block). */
  _rollover() {
    this._timer = null;
    this._log('scribe_block', {});
    this._blockStart = null;   // the block is used up: the next socket starts a new one
    this._close();
    this._sync();
  }

  _close() {
    this._gen++;
    this._opening = false;
    if (this._timer !== null) { this._clearTimer(this._timer); this._timer = null; }
    if (this._retryTimer !== null) { this._clearTimer(this._retryTimer); this._retryTimer = null; }
    const tap = this._tap; const ws = this._ws;
    this._tap = null; this._ws = null;
    if (tap) { try { tap.stop(); } catch (_) { /* ignore */ } }
    if (ws) { try { ws.close(); } catch (_) { /* ignore */ } }
  }

  /**
   * The socket failed or closed. The words stop being drawn, the tap and
   * socket close, and a new socket opens after a backoff with a new token
   * (inside the paid block the server does not charge again). After
   * MAX_ATTEMPTS failures in a row, with no word from the socket
   * between, it gives up for the call. Nothing shows the originator.
   */
  _retry(why, info) {
    const openMs = this._openedAt ? this._now() - this._openedAt : 0;
    this._attempts++;
    this._log('scribe_close', { why, ...info, open_ms: openMs, attempt: this._attempts });
    this._openedAt = 0;
    if (this._attempts > MAX_ATTEMPTS) { this._fail('gave_up'); return; }
    this._close();
    this._reset();
    this._say('');
    if (!this._on) return;
    const delay = Math.min(RETRY_MAX_MS, RETRY_BASE_MS * 2 ** (this._attempts - 1));
    this._retryTimer = this._setTimer(() => { this._retryTimer = null; this._sync(); }, delay);
  }

  /** Off for this call, with no message to the originator. */
  _fail(why) {
    this._dead = true;
    this._close();
    this._log('scribe_off', { why });
    this._say('');
  }

  _message(raw) {
    let m;
    try { m = JSON.parse(typeof raw === 'string' ? raw : String(raw)); } catch (_) { return; }
    const type = m && m.message_type;
    if (type === 'session_started' || type === 'partial_transcript' || type === 'committed_transcript'
      || type === 'committed_transcript_with_timestamps') this._attempts = 0; // it works: a later failure starts the backoff over
    if (type === 'partial_transcript') this._onPartial(String(m.text || ''));
    else if (type === 'committed_transcript' || type === 'committed_transcript_with_timestamps') this._onCommit(String(m.text || ''));
    else if (type && type !== 'session_started' && /error|exceeded|limited|unaccepted|overflow|exhausted/.test(type)
      && !SOFT_ERRORS.has(type)) {
      // The error's own text goes to the turn log, so a failure explains itself.
      const info = { error: String(m.error || m.message || '').slice(0, 200) };
      if (HARD_ERRORS.has(type)) { this._log('scribe_error', { type, ...info }); this._fail(type); }
      else this._retry(type, info);
    }
  }

  _echo(text) { try { return !!this._isEcho(text); } catch (_) { return false; } }

  _onPartial(text) {
    text = text.trim();
    if (!text) return;
    if (this._lateUntil && this._now() < this._lateUntil) return; // the ended turn's tail
    // One line per phrase, so the turn log shows whether words arrived at all.
    if (!this._phraseSeen) this._log('scribe_words', { chars: text.length, echo: this._echo(text) });
    this._phraseSeen = true;
    this._partial = this._echo(text) ? '' : text;
    this._draw();
  }

  _onCommit(text) {
    text = text.trim();
    // A commit that finishes the turn the provider already ended is that
    // turn's: it must not open the next one.
    const late = this._lateUntil && this._now() < this._lateUntil;
    this._lateUntil = 0;
    this._phraseSeen = false;
    if (late) return;
    if (text && !this._echo(text)) this._carry.push(text);
    this._partial = '';
    this._draw();
  }

  _draw() { this._say([...this._carry, this._partial].filter(Boolean).join(' ').replace(/\s+/g, ' ').trim()); }

  _say(text) {
    if (text === this._last) return;
    if (!text && !this._last) return;
    this._last = text;
    try { this._onWords(text); } catch (err) { console.warn('[voice] scribe words', err); }
  }
}
