/* @scry.entry
id: code.voice-turns-floor-tracker~a83d34da
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:turn-taking", "turn-taking", "floor-tracker", "FloorTracker", "scope:dashboard", "dashboard", "elevenlabs", "vad"]
summary: >
  FloorTracker for /voice (design.voice-turn-queue U1): decides who holds
  the floor from the Overseer's audio level and mode, the originator's
  vad_score or mic level, final transcripts, agent responses and tool
  returns. States quiet, originator, overseer, reply_pending, off. QUIET
  needs 2.0 s in which nobody is audible and no reply is pending; a reply
  is pending for 6 s after a final transcript, an injection, a tool
  return or connect. While music plays only VAD counts for the
  originator. Shared interface onFloorChange(cb) and floorState(), also
  used by named-piece music M3. Also: floor state machine, shared
  silence, end of turn detection, output_level, input_level, mode
  event flicker, reply pending, FLOOR thresholds. Reads the voice
  adapter's connection (voice-adapter.js), never a provider's client.
rationale: >
  The mode event alone flips to listening between sentences, during reply
  latency and while the originator talks, which made reflect results cut
  the Overseer off. One module holds the rule and its thresholds.
applies: >
  changing when /voice treats the conversation as paused, tuning floor
  thresholds (U4), subscribing to floor changes for music pause/resume,
  debugging results that cut the Overseer off
seeded_questions:
  - "How does /voice decide nobody is speaking?"
  - "Where are the /voice floor thresholds?"
  - "FloorTracker onFloorChange floorState"
  - "voice reply pending 6 s quiet 2 s"
depends_on: ["design.voice-turn-queue~dda47cfd"]
@scry.entry.end */

/**
 * voice-turns.js — who holds the floor on /voice.
 *
 * Exports:
 *   FLOOR                 — thresholds (first guesses; U4 tunes them)
 *   QUIET, ORIGINATOR, OVERSEER, REPLY_PENDING, OFF — state names
 *   FloorTracker          — the state machine
 *   floor                 — the page's one FloorTracker
 *   onFloorChange(cb)     — cb(state, prev) on every change; returns unsubscribe
 *   floorState()          — current state of `floor`
 *
 * Rule (design.voice-turn-queue, "The detection rule"):
 *   Overseer audible   output_level() >= 0.02, or mode is 'speaking'.
 *   Originator audible last vad_score >= 0.5 when a score arrived in the
 *                      last 2 s, else input_level() >= 0.06. While music
 *                      plays only VAD counts (the mic hears the music), and
 *                      only after MUSIC_VAD_RUN high scores in a row.
 *   REPLY_PENDING      from a final user transcript, an injection, a tool
 *                      return or connect, until agent audio starts or 6 s
 *                      pass with no audio (an agent_response restarts the
 *                      6 s).
 *   QUIET              2.0 s in which neither is audible, nothing pending.
 * Sampled every 100 ms while a session is live, and on every mode change
 * and vad_score, so a throttled timer (hidden or locked page) cannot miss
 * the originator's speech.
 */

import { MeterWatch } from './voice-meter.js';

// An output level unchanged this long is a frozen meter, not audio.
const FROZEN_OUTPUT_MS = 5000;

export const FLOOR = Object.freeze({
  QUIET_MS: 2000,          // shared silence before the floor is QUIET
  REPLY_PENDING_MS: 6000,  // how long to wait for a reply to start
  SAMPLE_MS: 100,          // sampling period
  OVERSEER_VOLUME: 0.02,   // output_level() at or above = Overseer audible
  MIC_VOLUME: 0.06,        // input_level() at or above = originator audible
  VAD_SPEECH: 0.5,         // vad_score at or above = originator speaking
  VAD_FRESH_MS: 2000,      // vad_score older than this is ignored
  MUSIC_VAD_RUN: 2,        // while music plays: scores >= VAD_SPEECH in a row
                           // (about 200 ms) before the originator counts
                           // (design.voice-named-music M3)
});

export const QUIET = 'quiet';
export const ORIGINATOR = 'originator';
export const OVERSEER = 'overseer';
export const REPLY_PENDING = 'reply_pending';
export const OFF = 'off';

function _volume(session, name) {
  try {
    const fn = session && session[name];
    const v = typeof fn === 'function' ? fn.call(session) : 0;
    return Number.isFinite(v) ? v : 0;
  } catch (_) {
    return 0;
  }
}

export class FloorTracker {
  constructor({ now = () => Date.now() } = {}) {
    this._now = now;
    this._outWatch = new MeterWatch({ now, staleMs: FROZEN_OUTPUT_MS });
    this._state = OFF;
    this._listeners = new Set();
    this._timer = null;
    this._getSession = () => null;
    this._musicPlaying = () => false;
    this._reset();
  }

  _reset() {
    this._outWatch.reset();
    this._mode = 'listening';
    this._vad = 0;
    this._vadRun = 0;
    this._vadAt = -Infinity;
    this._lastOverseer = -Infinity;
    this._lastOriginator = -Infinity;
    this._replyPendingUntil = 0;
  }

  /**
   * Begin sampling for a live session. The Overseer opens every
   * conversation with a first message, so the floor starts REPLY_PENDING.
   * @param {() => object|null} getSession  returns the live connection
   *   (voice-adapter.js); its input_level() and output_level() are read
   * @param {{musicPlaying?: () => boolean}} opts
   */
  start(getSession, { musicPlaying } = {}) {
    this.stop(true);
    this._reset();
    this._getSession = getSession || (() => null);
    if (musicPlaying) this._musicPlaying = musicPlaying;
    this._replyPendingUntil = this._now() + FLOOR.REPLY_PENDING_MS;
    this._timer = setInterval(() => this.sample(), FLOOR.SAMPLE_MS);
    this.sample();
  }

  /** Stop sampling; the floor is OFF until the next start(). */
  stop(quiet = false) {
    if (this._timer) clearInterval(this._timer);
    this._timer = null;
    if (!quiet) this._set(OFF);
  }

  noteMode(mode) {
    this._mode = mode;
    if (this._timer) this.sample();
  }

  noteVad(score) {
    if (!Number.isFinite(score)) return;
    this._vad = score;
    this._vadRun = score >= FLOOR.VAD_SPEECH ? this._vadRun + 1 : 0;
    this._vadAt = this._now();
    // Judge every score as it arrives, not only at the 100 ms sample.
    // A hidden or locked page throttles setInterval to about 1 Hz; speech
    // scores swing between 0 and 1 several times a second, so a 1 Hz
    // sample can read three low scores in a row and call the floor QUIET
    // mid-sentence (live 2026-12-15 23:35:10Z: a result went out while the
    // originator was talking). vad_score events are not throttled.
    if (this._timer) this.sample();
  }

  /** The provider committed the originator's turn: a reply is coming. */
  noteUserTranscript() { this.expectReply(); }

  /** The reply's text arrived; its audio follows. Restart the wait. */
  noteAgentResponse() {
    if (this._overseerAudible()) return;
    this.expectReply();
  }

  /** An injection was sent or a client tool returned: a reply is coming. */
  expectReply() {
    if (this._state === OFF && !this._timer) return;
    this._replyPendingUntil = this._now() + FLOOR.REPLY_PENDING_MS;
    this.sample();
  }

  _overseerAudible() {
    if (this._mode === 'speaking') return true;
    // A meter frozen on a loud value (iOS suspended the page's Web
    // Audio) would hold the floor for the rest of the call.
    const out = _volume(this._getSession(), 'output_level');
    return this._outWatch.note(out) && out >= FLOOR.OVERSEER_VOLUME;
  }

  _originatorAudible(t) {
    const vadFresh = t - this._vadAt <= FLOOR.VAD_FRESH_MS;
    const music = this._musicPlaying();
    if (vadFresh) {
      // Under music one high score may be the music itself; ask for a run.
      if (music) return this._vadRun >= FLOOR.MUSIC_VAD_RUN;
      return this._vad >= FLOOR.VAD_SPEECH;
    }
    if (music) return false;  // only VAD counts under music
    return _volume(this._getSession(), 'input_level') >= FLOOR.MIC_VOLUME;
  }

  /** Take one sample and update the state. */
  sample() {
    if (!this._timer) return this._state;
    const t = this._now();
    const o = this._overseerAudible();
    const u = this._originatorAudible(t);
    if (o) { this._lastOverseer = t; this._replyPendingUntil = 0; }
    if (u) this._lastOriginator = t;
    let s;
    if (o) s = OVERSEER;
    else if (u) s = ORIGINATOR;
    else if (t < this._replyPendingUntil) s = REPLY_PENDING;
    else if (t - Math.max(this._lastOverseer, this._lastOriginator) < FLOOR.QUIET_MS) {
      s = this._lastOverseer >= this._lastOriginator ? OVERSEER : ORIGINATOR;
    } else s = QUIET;
    this._set(s);
    return s;
  }

  _set(s) {
    if (s === this._state) return;
    const prev = this._state;
    this._state = s;
    for (const cb of Array.from(this._listeners)) {
      try { cb(s, prev); } catch (err) { console.warn('[voice] floor listener', err); }
    }
  }

  floorState() { return this._state; }

  /**
   * The floor at this instant, for the turn log: state, and ms since the
   * originator and the Overseer were last audible (null if never). An
   * inject row carries it so a live check reads the exact silence the
   * release saw, not a 1 s vad bucket (turn queue U1 case B).
   */
  snapshot() {
    const t = this._now();
    const ago = (at) => (Number.isFinite(at) ? Math.round(t - at) : null);
    return {
      state: this._state,
      originator_ms: ago(this._lastOriginator),
      overseer_ms: ago(this._lastOverseer),
    };
  }

  onFloorChange(cb) {
    this._listeners.add(cb);
    return () => this._listeners.delete(cb);
  }
}

/** The page's one FloorTracker; the turn queue and music subscribe to it. */
export const floor = new FloorTracker();

export function onFloorChange(cb) { return floor.onFloorChange(cb); }
export function floorState() { return floor.floorState(); }
