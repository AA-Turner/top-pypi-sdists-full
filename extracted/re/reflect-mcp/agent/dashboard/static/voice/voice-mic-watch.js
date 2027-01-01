/* @scry.entry
id: code.voice-mic-watch~fb01ae4a
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:mic-stall", "mic-stall", "topic:barge-in", "barge-in", "scope:dashboard", "dashboard", "microphone", "dead-mic"]
summary: >
  The /voice dead-mic watch in the browser. During a live call it reads
  the provider's input level and, through a Web Audio analyser on the
  call's own microphone stream, the raw samples. When the level reads
  exactly zero and the raw samples are exactly zero for 5 s in a row, the
  mic is stalled: the watch logs a mic_stall row, tells the page (banner,
  read-outs held), tries one restart of the input and waits for sound to
  come back before it clears. The browser taking the mic (track ended or
  muted) is not a stall: the watch counts nothing while the track is taken,
  and a mic that returns and is still flat for 5 s is a stall, logged with
  after_return true. A level of exactly zero with live raw samples is a
  quiet room, not a stall. When the raw samples cannot be read (no Web
  Audio, or an audio context that is not running) the watch cannot tell
  a quiet mic from a dead one: it warns of nothing, logs mic_blind once
  the samples have been unreadable for 5 s, and asks the context to run
  again once a second. Also: voice-mic-watch.js,
  createMicWatch, mic_stall, mic_return, mic_recover, mic_restart,
  mic_blind, raw unavailable, false dead-mic warning in a quiet pause,
  barge-in failed, mic input went to zero, flat zero input, dead
  microphone, Your mic isn't being heard, FLAT_MS, raw samples flat,
  getInputVolume zero is quiet.
rationale: >
  A voice call lost its microphone for 3 minutes on 2026-12-20 and again
  on 2026-12-19 (originator bug, ask 47e0f598); nothing on the page
  noticed, so the Overseer read long results into a dead mic and the
  originator's speech never reached the provider.
applies: >
  changing how the /voice page detects a dead microphone, changing the
  5 s flat-zero rule, wiring a new microphone source into the call,
  debugging a barge-in that did not register
seeded_questions:
  - "How does /voice detect that the microphone stopped sending audio?"
  - "Why does a level of exactly zero not always mean a dead mic?"
  - "What happens when the browser takes the mic during a call?"
  - "mic_stall log row fields"
  - "voice dead mic banner restart once"
@scry.entry.end */

/**
 * voice-mic-watch.js — notice a microphone that has gone flat.
 *
 * Originator's rule (2026-12-20): "a flat signal, exactly zero, is the
 * signal. If the browser takes the mic away, that's not a signal ...
 * however, if the mic returns and then it's still zero, that's a signal."
 *
 * - A stall is flat input for FLAT_MS in a row.
 * - While the browser has taken the mic (track ended or muted, or no
 *   track yet) nothing counts and nothing is done.
 * - The count starts again when the mic returns; flat for FLAT_MS after
 *   the return is a stall (after_return).
 *
 * "Flat" is the provider's input level at exactly 0 AND the raw samples of
 * the call's mic stream all exactly 0. The provider's level alone reads 0
 * in a quiet room (log of 2026-12-20: 79 zero readings in a row while
 * nobody spoke, and 354 of 436 readings while the Overseer spoke), so the
 * raw samples are what tell a quiet mic from a dead one.
 *
 * When the samples cannot be read (no Web Audio, or a context that is
 * not running) the level alone cannot decide, so nothing is a stall and
 * nothing clears one. Until 2026-12-24 the level alone decided then: on
 * two iPhone calls of 2026-12-22 that warned ten times in ordinary
 * pauses, restarted the mic each time and held read-outs until the
 * originator spoke. The watch now logs mic_blind once the samples have
 * been unreadable for FLAT_MS and asks the context to run again every
 * NUDGE_MS (iOS starts a context made outside a tap suspended).
 *
 * No provider names: the engine passes the level read, the stream, the
 * restart and the callbacks.
 */

export const FLAT_MS = 5000;        // flat this long is a stall
export const TICK_MS = 100;         // how often the level and samples are read
export const RECOVER_MS = 1000;     // sound this long clears a stall
export const NUDGE_MS = 1000;       // how often a stopped context is asked to run
export const FFT_SIZE = 4096;       // about 85 ms of samples per read
export const BAND_LO_HZ = 100;      // the bands cover the voice: 100 Hz ...
export const BAND_HI_HZ = 4000;     // ... to 4 kHz, spaced by octave
// A band reads as silence below this share of the analyser's byte range
// (0..1; 0.30 is -79 dB with the analyser's -100..-30 dB window). Room
// noise sits under it; speech and clapping go well over it. The share
// above it is stretched to 0..1.
export const BAND_FLOOR = 0.30;

/**
 * Bucket one frame of analyser frequency bytes into `n` voice bands and
 * give each a level 0..1. Pure: takes the bytes and the sample rate.
 * Bands are equal in octaves between BAND_LO_HZ and BAND_HI_HZ; a band
 * reads its loudest bin. Anything under BAND_FLOOR is 0.
 *
 * @param {ArrayLike<number>} bytes  getByteFrequencyData output
 * @param {number} sampleRate
 * @param {number} n
 * @param {number} [floor]
 * @returns {number[]}
 */
export function bandsFromSpectrum(bytes, sampleRate, n, floor = BAND_FLOOR) {
  const out = new Array(n).fill(0);
  const bins = bytes.length;
  if (!bins || !(sampleRate > 0) || !(n > 0)) return out;
  const hzPerBin = (sampleRate / 2) / bins;
  const ratio = Math.pow(BAND_HI_HZ / BAND_LO_HZ, 1 / n);
  for (let b = 0; b < n; b++) {
    const lo = BAND_LO_HZ * Math.pow(ratio, b);
    const hi = lo * ratio;
    const from = Math.max(0, Math.floor(lo / hzPerBin));
    const to = Math.min(bins - 1, Math.max(from, Math.ceil(hi / hzPerBin) - 1));
    let peak = 0;
    for (let i = from; i <= to; i++) if (bytes[i] > peak) peak = bytes[i];
    const v = peak / 255;
    out[b] = v <= floor ? 0 : Math.min(1, (v - floor) / (1 - floor));
  }
  return out;
}

/**
 * @param {object} o
 * @param {() => number} o.inputLevel      the provider's level, 0..1
 * @param {() => boolean} [o.expectMic]    false while the mic is closed on
 *                                         purpose (the user's Mute, hold)
 * @param {() => (Promise|void)} [o.restart]  one try to restart the input
 * @param {(info: object) => void} [o.onStall]
 * @param {(info: object) => void} [o.onRecover]
 * @param {(kind: string, data: object) => void} [o.log]
 * @param {() => number} [o.now]
 * @param {Function} [o.setIntervalFn]
 * @param {Function} [o.clearIntervalFn]
 * @param {Function} [o.AudioContextCtor]  for the raw-sample analyser
 */
export function createMicWatch({
  inputLevel, expectMic = () => true, restart = () => {},
  onStall = () => {}, onRecover = () => {}, log = () => {},
  now = () => Date.now(),
  setIntervalFn = (typeof setInterval === 'function') ? setInterval : null,
  clearIntervalFn = (typeof clearInterval === 'function') ? clearInterval : null,
  AudioContextCtor = (typeof globalThis !== 'undefined')
    ? (globalThis.AudioContext || globalThis.webkitAudioContext || null) : null,
} = {}) {
  let track = null;
  let ctx = null, analyser = null, buf = null, tapTrack = null;
  let timer = null;
  let taken = true;            // the browser has the mic (or no mic yet)
  let sawTaken = false;        // the mic was taken at some point this call
  let returned = false;        // ... and has come back since
  let returnedAt = null;
  let flatSince = null;
  let soundSince = null;
  let stalled = false;
  let restarted = false;
  let tickN = 0;
  let blindSince = null;       // the samples have been unreadable since
  let blindLogged = false;     // ... and this call's mic_blind row is written
  let lastNudge = null;
  const stats = { stalls: 0, recoveries: 0, returns: 0, restarts: 0, nudges: 0 };

  function emit(kind, data) {
    try { log(kind, data); } catch (_) { /* never break the call */ }
  }

  /** The newest audio track the call opened. */
  function noteStream(stream) {
    let t = null;
    try { t = stream && stream.getAudioTracks ? stream.getAudioTracks()[0] : null; } catch (_) { /* ignore */ }
    if (!t) return;
    if (t === track) return;      // the same stream noted twice
    track = t;
    closeTap();
    openTap(stream);
  }

  function openTap(stream) {
    if (!AudioContextCtor) return;
    try {
      ctx = new AudioContextCtor();
      const src = ctx.createMediaStreamSource(stream);
      analyser = ctx.createAnalyser();
      analyser.fftSize = FFT_SIZE;
      buf = new Float32Array(analyser.fftSize);
      // Not connected to the output: the analyser only reads.
      src.connect(analyser);
      tapTrack = track;
      if (ctx.state === 'suspended' && ctx.resume) ctx.resume().catch(() => {});
    } catch (_) {
      closeTap();
    }
  }

  function closeTap() {
    try { if (ctx && ctx.close) ctx.close().catch(() => {}); } catch (_) { /* ignore */ }
    ctx = analyser = buf = tapTrack = null;
  }

  /** 'flat', 'live' or 'unavailable' for the samples of this read. */
  function readRaw() {
    if (!analyser || !buf || !ctx || ctx.state !== 'running') return 'unavailable';
    try { analyser.getFloatTimeDomainData(buf); } catch (_) { return 'unavailable'; }
    for (let i = 0; i < buf.length; i++) if (buf[i] !== 0) return 'live';
    return 'flat';
  }

  /**
   * The samples cannot be read on this tick, so quiet and dead look the
   * same. Say so once a call, after FLAT_MS of it, and ask a context
   * that is not running to run, at most once every NUDGE_MS.
   */
  function blind(t) {
    if (blindSince === null) blindSince = t;
    if (!blindLogged && t - blindSince >= FLAT_MS) {
      blindLogged = true;
      emit('mic_blind', { context: ctx ? String(ctx.state) : 'none', track: trackState() });
    }
    if (!ctx || ctx.state === 'running' || ctx.state === 'closed' || !ctx.resume) return;
    if (lastNudge !== null && t - lastNudge < NUDGE_MS) return;
    lastNudge = t;
    stats.nudges += 1;
    try {
      const p = ctx.resume();
      if (p && typeof p.catch === 'function') p.catch(() => {});
    } catch (_) { /* ignore */ }
  }

  let freqBuf = null;

  /**
   * Levels 0..1 of the mic in `n` voice bands, read from the analyser
   * this watch already runs (no second tap). Null when there is nothing
   * to read: no analyser, a context that is not running, the mic taken
   * by the browser, or closed on purpose (Mute, hold).
   */
  function readBands(n) {
    if (!analyser || !ctx || ctx.state !== 'running') return null;
    if (isTaken() || !expectMic()) return null;
    try {
      if (!freqBuf || freqBuf.length !== analyser.frequencyBinCount) {
        freqBuf = new Uint8Array(analyser.frequencyBinCount);
      }
      analyser.getByteFrequencyData(freqBuf);
      return bandsFromSpectrum(freqBuf, ctx.sampleRate, n);
    } catch (_) { return null; }
  }

  function trackState() {
    if (!track) return { readyState: 'none', muted: null, enabled: null };
    return { readyState: track.readyState, muted: !!track.muted, enabled: !!track.enabled };
  }

  /** True while the browser has the mic: track gone, ended or muted. */
  function isTaken() {
    if (!track) return true;
    return track.readyState === 'ended' || track.muted === true;
  }

  function level() {
    let v = 0;
    try { v = Number(inputLevel()); } catch (_) { v = 0; }
    return Number.isFinite(v) ? v : 0;
  }

  function tick() {
    tickN += 1;
    const t = now();
    const wasTaken = taken;
    taken = isTaken();
    if (taken) {
      // The browser took the mic: not a signal. Count nothing.
      if (!wasTaken) {
        sawTaken = true;
        returned = false;
        emit('mic_taken', { track: trackState() });
      }
      flatSince = null;
      soundSince = null;
      return;
    }
    if (wasTaken && sawTaken) {
      // The mic is back. The flat count starts here.
      returned = true;
      returnedAt = t;
      stats.returns += 1;
      emit('mic_return', { track: trackState() });
    }
    if (!expectMic()) {
      // Closed on purpose (Mute, hold): nothing to hear, nothing to warn.
      flatSince = null;
      soundSince = null;
      return;
    }
    const lv = level();
    const raw = readRaw();
    if (raw === 'unavailable') blind(t); else blindSince = null;
    const flat = lv === 0 && raw === 'flat';
    if (flat) {
      soundSince = null;
      if (flatSince === null) flatSince = t;
      if (!stalled && t - flatSince >= FLAT_MS) stall(t, lv, raw);
      return;
    }
    flatSince = null;
    if (lv === 0 && raw === 'unavailable') {
      // A level of 0 with no samples to read: a quiet mic or a dead one.
      // Not a stall, and not the sound that clears one.
      soundSince = null;
      return;
    }
    if (!stalled) return;
    if (soundSince === null) soundSince = t;
    if (t - soundSince >= RECOVER_MS) recover(t, lv, raw);
  }

  function stall(t, lv, raw) {
    stalled = true;
    soundSince = null;
    stats.stalls += 1;
    const info = {
      flat_ms: t - flatSince,
      after_return: returned,
      since_return_ms: returned && returnedAt !== null ? t - returnedAt : null,
      level: lv, raw, track: trackState(), restart: 'none',
    };
    // The one restart of this stall.
    if (!restarted) {
      restarted = true;
      stats.restarts += 1;
      info.restart = 'attempted';
      if (track && track.enabled === false) {
        // The input was switched off under the page: switch it on.
        try { track.enabled = true; } catch (_) { /* ignore */ }
      }
      try {
        const r = restart();
        if (r && typeof r.catch === 'function') {
          r.catch((err) => emit('mic_restart', { ok: false, error: String(err && err.message || err) }));
        }
      } catch (err) {
        emit('mic_restart', { ok: false, error: String(err && err.message || err) });
      }
    }
    emit('mic_stall', info);
    try { onStall(info); } catch (_) { /* ignore */ }
  }

  function recover(t, lv, raw) {
    stalled = false;
    restarted = false;
    soundSince = null;
    stats.recoveries += 1;
    const info = { level: lv, raw, track: trackState() };
    emit('mic_recover', info);
    try { onRecover(info); } catch (_) { /* ignore */ }
  }

  /** Begin reading. A stream noted before the start is kept. */
  function start() {
    if (timer !== null && clearIntervalFn) clearIntervalFn(timer);
    timer = null;
    taken = isTaken();
    sawTaken = false; returned = false; returnedAt = null;
    flatSince = null; soundSince = null; stalled = false; restarted = false;
    blindSince = null; blindLogged = false; lastNudge = null;
    if (setIntervalFn) timer = setIntervalFn(tick, TICK_MS);
  }

  /** End the watch: the call is over. */
  function stop() {
    if (timer !== null && clearIntervalFn) clearIntervalFn(timer);
    timer = null;
    closeTap();
    track = null;
    taken = true; sawTaken = false; returned = false; returnedAt = null;
    flatSince = null; soundSince = null; stalled = false; restarted = false;
    blindSince = null; blindLogged = false; lastNudge = null;
  }

  return {
    noteStream, start, stop, tick, readBands,
    isStalled: () => stalled,
    /**
     * How long the input has been flat (the same signal the stall uses:
     * level exactly 0 and raw samples exactly 0), in ms; 0 when it is not
     * flat now, and while the mic is taken or closed on purpose (Mute,
     * hold). The call bar's Listening icon turns danger red from this.
     */
    flatMs: () => (flatSince === null ? 0 : Math.max(0, now() - flatSince)),
    state: () => ({ stalled, taken, returned, flatSince, track: trackState(), ...stats }),
  };
}
