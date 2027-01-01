/* @scry.entry
id: code.voice-clean-track~e2273ed6
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:recording", "recording", "topic:clean-track", "clean-track", "scope:dashboard", "dashboard", "web-audio", "wav"]
summary: >
  The /voice clean-track recorder in the browser: records the user's own
  microphone, one WAV file per user turn, from the same MediaStream the
  provider's client opened for the call (voice-session.js hands it over
  from its getUserMedia wrapper; no second microphone). A Web Audio
  ScriptProcessor copies the mic samples into a ring buffer of the last
  5 minutes. On each final user transcript the turn is cut from the
  first VAD score of 0.5 or more since the last cut, less a 600 ms
  lead-in, to the transcript's arrival; it is downsampled to about
  24 kHz, encoded as 16-bit mono WAV and posted to POST /voice/audio
  (voice_audio.py) with the conversation id, the turn's start time, the
  server session id and the transcript. Uploads run one at a time and
  never block the call; a failure is logged to the console and sent to
  /ui/load-report as a voice_record event, and the call goes on. A 403
  (setting off) stops the recorder. MediaRecorder is not used: it
  cannot give a lead-in from before the turn started, and a slice of
  one continuous recording is not a file that plays on its own. Also:
  voice-clean-track.js, CleanTrack, record my voice, per-turn audio,
  ring buffer, lead-in, encodeWav, downsample, voice_record report,
  clean mic track, originator voice acting.
rationale: >
  ElevenLabs keeps one mixed track of a call; the originator wants
  their own acted lines as clean audio (followup
  2026-12-17T09-05-00Z-voice-clean-track-recorder-after-v2).
applies: >
  changing how /voice records the user's turns, changing the lead-in or
  VAD threshold of a recorded turn, debugging a missing or clipped turn
  recording, changing the recorded audio format
seeded_questions:
  - "How does /voice record the originator's own voice per turn?"
  - "Why does the clean-track recorder use WAV and not MediaRecorder?"
  - "voice clean track lead-in vad threshold"
  - "What happens if a voice turn upload fails?"
@scry.entry.end */

/**
 * voice-clean-track.js — record the user's microphone, one WAV per turn.
 * No provider names: the engine passes the stream, the VAD scores and
 * the final user transcripts.
 */

export const LEAD_MS = 600;           // kept before the first speech of a turn
export const VAD_ON = 0.5;            // a score at or over this is speech
export const BUFFER_S = 300;          // the ring buffer keeps 5 minutes
export const MIN_TURN_S = 0.3;        // shorter cuts are not uploaded
export const TARGET_RATE = 24000;     // downsampled to about this rate
const FRAME = 4096;                   // ScriptProcessor buffer size

/** 16-bit mono PCM WAV of Float32 samples in -1..1. */
export function encodeWav(samples, rate) {
  const buf = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buf);
  const str = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  str(0, 'RIFF'); v.setUint32(4, 36 + samples.length * 2, true); str(8, 'WAVE');
  str(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true);
  v.setUint16(22, 1, true); v.setUint32(24, rate, true);
  v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  str(36, 'data'); v.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buf;
}

/** Average every `factor` samples (factor 1 returns the input). */
export function downsample(samples, factor) {
  if (factor <= 1) return samples;
  const out = new Float32Array(Math.floor(samples.length / factor));
  for (let i = 0; i < out.length; i++) {
    let sum = 0;
    for (let j = 0; j < factor; j++) sum += samples[i * factor + j];
    out[i] = sum / factor;
  }
  return out;
}

/**
 * Samples of the chunks [{end, data}] (end: ms on the now() clock of the
 * chunk's last sample) between from and to, both in ms.
 */
export function cutWindow(chunks, rate, from, to) {
  const parts = [];
  let n = 0;
  for (const c of chunks) {
    const start = c.end - (c.data.length / rate) * 1000;
    if (c.end <= from || start >= to) continue;
    const a = Math.max(0, Math.round(((from - start) / 1000) * rate));
    const b = Math.min(c.data.length, Math.round(((to - start) / 1000) * rate));
    if (b > a) { parts.push(c.data.subarray(a, b)); n += b - a; }
  }
  const out = new Float32Array(n);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}

/**
 * @param {object} deps  fetchFn, now (ms, monotonic), wallNow (Date.now),
 *   AudioContextCtor, log (console-like)
 */
export function createCleanTrack(deps = {}) {
  const g = globalThis;
  const fetchFn = deps.fetchFn || ((...a) => g.fetch(...a));
  const now = deps.now || (() => g.performance.now());
  const wallNow = deps.wallNow || (() => Date.now());
  const log = deps.log || console;
  const Ctor = deps.AudioContextCtor || g.AudioContext || g.webkitAudioContext;

  let stream = null;
  let meta = null;          // {conversationId, sessionId, page} while recording
  let ctx = null, src = null, proc = null, track = null;
  let chunks = [], total = 0, rate = 0;
  let speechAt = null, lastCut = 0;
  let uploads = Promise.resolve();
  const stats = { turns: 0, uploaded: 0, failed: 0, bytes: 0 };

  function report(what, message) {
    stats.failed += what === 'upload' ? 1 : 0;
    try { log.warn('[voice] clean track:', what, message); } catch (_) { /* ignore */ }
    try {
      const sent = fetchFn('/ui/load-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          path: (meta && meta.page) || '',
          events: [{ kind: 'voice_record', name: what, message: String(message || '') }],
        }),
        keepalive: true,
      });
      if (sent && typeof sent.catch === 'function') sent.catch(() => {});
    } catch (_) { /* never let a report break the call */ }
  }

  function onAudio(e) {
    const data = Float32Array.from(e.inputBuffer.getChannelData(0));
    chunks.push({ end: now(), data });
    total += data.length;
    const max = BUFFER_S * rate;
    while (total > max && chunks.length > 1) total -= chunks.shift().data.length;
  }

  function capture() {
    if (!meta || !stream || ctx) return;
    track = stream.getAudioTracks ? stream.getAudioTracks()[0] : null;
    if (!track) { report('no_track', 'the call stream has no audio track'); return; }
    if (!Ctor) { report('no_audio_context', 'Web Audio is not available'); return; }
    try {
      ctx = new Ctor();
      rate = ctx.sampleRate;
      src = ctx.createMediaStreamSource(stream);
      proc = ctx.createScriptProcessor(FRAME, 1, 1);
      proc.onaudioprocess = onAudio;
      src.connect(proc);
      // A ScriptProcessor runs only while connected to the output; it
      // writes nothing, so nothing is heard.
      proc.connect(ctx.destination);
      if (ctx.state === 'suspended' && ctx.resume) {
        ctx.resume().catch((err) => report('resume', err && err.message));
      }
      track.addEventListener('ended', onTrackEnded);
      lastCut = now();
    } catch (err) {
      report('start', err && err.message);
      release();
    }
  }

  function onTrackEnded() { report('track_ended', 'the microphone track ended'); }

  function release() {
    try { if (track) track.removeEventListener('ended', onTrackEnded); } catch (_) { /* ignore */ }
    try { if (src) src.disconnect(); } catch (_) { /* ignore */ }
    try { if (proc) { proc.onaudioprocess = null; proc.disconnect(); } } catch (_) { /* ignore */ }
    try { if (ctx && ctx.close) ctx.close().catch(() => {}); } catch (_) { /* ignore */ }
    ctx = src = proc = track = null;
    chunks = []; total = 0; speechAt = null;
  }

  function upload(wav, turnAt, text) {
    const m = meta;
    const headers = {
      'Content-Type': 'audio/wav',
      'X-Voice-Conversation': m.conversationId || '',
      'X-Voice-Session': m.sessionId || '',
      'X-Voice-Turn-At': turnAt,
      'X-Voice-Text': encodeURIComponent(String(text || '').slice(0, 1500)),
    };
    uploads = uploads.then(() => fetchFn('/voice/audio', { method: 'POST', headers, body: wav })
      .then((res) => {
        if (res && res.ok) { stats.uploaded += 1; stats.bytes += wav.byteLength; return; }
        const status = res ? res.status : 0;
        report('upload', 'HTTP ' + status);
        if (status === 403) stop();
      })
      .catch((err) => report('upload', err && err.message)));
    return uploads;
  }

  /** The stream the provider's client opened for the call. */
  function noteStream(s) {
    if (!s || s === stream) return;
    stream = s;
    if (meta && !ctx) capture();
  }

  /** The call connected: start recording if `enabled`. */
  function start({ enabled, conversationId, sessionId, page } = {}) {
    stop();
    if (!enabled) return;
    meta = { conversationId: conversationId || '', sessionId: sessionId || '', page: page || '' };
    capture();
  }

  function noteVad(score) {
    if (ctx && speechAt === null && score >= VAD_ON) speechAt = now();
  }

  /** A final user transcript: cut and upload the turn. Returns the upload. */
  function cutTurn(text) {
    if (!ctx || !rate) return null;
    const end = now();
    const from = speechAt !== null ? Math.max(lastCut, speechAt - LEAD_MS)
      : Math.max(lastCut, end - BUFFER_S * 1000);
    lastCut = end;
    speechAt = null;
    const raw = cutWindow(chunks, rate, from, end);
    if (raw.length < MIN_TURN_S * rate) return null;
    const factor = Math.max(1, Math.floor(rate / TARGET_RATE));
    const wav = encodeWav(downsample(raw, factor), Math.round(rate / factor));
    stats.turns += 1;
    const turnAt = new Date(wallNow() - (end - from)).toISOString();
    return upload(wav, turnAt, text);
  }

  function stop() {
    release();
    meta = null;
  }

  /** The call ended: stop recording and forget the stream. */
  function end() {
    stop();
    stream = null;
  }

  return {
    noteStream, start, noteVad, cutTurn, stop, end,
    stats: () => ({ ...stats, recording: !!ctx, rate }),
    idle: () => uploads,
  };
}

/** The engine's one recorder. */
export const cleanTrack = createCleanTrack();
