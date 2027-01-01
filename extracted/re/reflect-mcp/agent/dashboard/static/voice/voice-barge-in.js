/* @scry.entry
id: code.voice-barge-in-guard~dca1dd63
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:barge-in", "barge-in", "scope:dashboard", "dashboard", "BargeInGuard", "injected-reply", "elevenlabs", "vad"]
summary: >
  Client-side barge-in for /voice replies the page started itself
  ([REFLECT RESULT], [REFLECT PROGRESS], [TRACK UPDATE], [REPORT NOTICE],
  sent by the TurnQueue). ElevenLabs does not always send an
  interruption when the originator talks over one: in the turn log of
  2026-12-23 five of thirteen long injected replies ran on through
  seconds of speech at vad 0.4 to 1.0 with no interruption event. The
  guard watches vad_score: when the originator's voice is sustained
  (vad at least 0.7 for 600 ms, mic level up, so it is not the speaker's
  echo) while an injected reply is being heard, it mutes the Overseer's
  audio at once (onBarge) and releases the mute when the old audio is
  quiet, when the provider's interruption arrives, or after 20 s. Also:
  barge-in broken, talk over reflect result, interruption event missing,
  force cut, client VAD barge-in, BargeInGuard, mute on speech, cut
  injected reply.
rationale: >
  The originator's barge-in did not stop injected replies, and the
  provider's own interruption is the only thing that stopped them
  before. A page-side rule makes a spoken over reply stop on the page's
  own evidence of speech.
applies: >
  changing how the originator stops the Overseer, tuning barge-in
  thresholds, debugging a result that kept talking over the originator
seeded_questions:
  - "Why does barge-in fail while the Overseer reads a result?"
  - "How does /voice cut an injected reply without an interruption event?"
  - "BargeInGuard thresholds"
  - "client side barge in elevenlabs vad_score"
depends_on: ["code.voice-queue-turn-queue~83ffd4af", "code.voice-turns-floor-tracker~a83d34da"]
@scry.entry.end */

/**
 * voice-barge-in.js — the page cuts an injected reply when the
 * originator's voice is clearly on the line, without waiting for the
 * provider's interruption event.
 *
 * Why: the turn log shows ElevenLabs missing interruptions on long
 * replies the page sent itself. The vad_score events still arrive
 * (0.4 to 1.0 for seconds, mic level 0.2) but no interruption follows,
 * so the reply plays on. The page already receives those scores.
 *
 * A frozen meter (2026-12-25, CarPlay): iOS suspended the page's Web
 * Audio while the phone was locked, both level reads stopped changing,
 * and the mic gate could never pass. voice-meter.js tells a frozen
 * reading from a measured one; with a frozen meter the guard goes by
 * what the provider sends instead (vad_score and mode).
 *
 * Rule:
 *   - Speech is vad >= VAD_MIN scores that follow each other within
 *     GAP_MS (scores swing 0 to 1 many times a second in speech).
 *   - It counts as barge-in once the run has lasted SPEECH_MS, has at
 *     least MIN_HITS high scores, and the mic level is at least MIC_MIN
 *     (the Overseer's voice coming back through the speaker is quieter
 *     than the originator's voice at the mic). A frozen mic reading is
 *     not asked: vad_score alone decides.
 *   - Only while canBarge() is true: an injected reply is being heard.
 *     Replies to the originator's own speech keep the provider's
 *     interruption, which worked in 9 of 10 cases.
 *   - onBarge() mutes the audio. The mute is released when the old
 *     audio has been quiet for QUIET_MS (and was muted at least
 *     MIN_MUTE_MS), when the provider's interruption arrives, or after
 *     MAX_MUTE_MS.
 *   - With a frozen output reading, "quiet" is the provider's mode: not
 *     speaking and no speech from the originator for DEAD_QUIET_MS
 *     (mode reads listening while the originator is the louder one).
 *     The cap is MAX_MUTE_DEAD_MS, so a long reply does not come back,
 *     and a reply that answers the originator's new words is let through.
 */

import { MeterWatch } from './voice-meter.js';


export const BARGE = Object.freeze({
  VAD_MIN: 0.7,
  GAP_MS: 400,
  SPEECH_MS: 600,
  MIN_HITS: 3,
  MIC_MIN: 0.1,
  OUTPUT_QUIET: 0.02,
  QUIET_MS: 800,
  MIN_MUTE_MS: 1000,
  MAX_MUTE_MS: 20000,
  DEAD_QUIET_MS: 1500,
  MAX_MUTE_DEAD_MS: 120000,
  TICK_MS: 200,
});

export class BargeInGuard {
  /**
   * @param {object} o
   * @param {() => boolean} o.canBarge  an injected reply is being heard
   * @param {() => number} o.micLevel  input_level() of the call
   * @param {() => number} o.outputLevel  output_level() of the call
   * @param {() => void} o.onBarge  mute the Overseer's audio and cut the reply
   * @param {() => void} o.onRelease  give the audio back
   * @param {(m: {mic: string, value: number}) => void} [o.onMicMeter]
   *     the mic reading froze ('frozen') or measures again ('live')
   * @param {() => number} [o.now]
   */
  constructor({ canBarge, micLevel, outputLevel, onBarge, onRelease,
                onMicMeter = () => {}, now = () => Date.now() }) {
    this._canBarge = canBarge;
    this._mic = micLevel;
    this._out = outputLevel;
    this._onBarge = onBarge;
    this._onRelease = onRelease;
    this._onMicMeter = onMicMeter;
    this._now = now;
    this._micWatch = new MeterWatch({ now });
    this._outWatch = new MeterWatch({ now });
    this._micFrozenTold = false;
    this._speaking = false;
    this._lastSpeakingAt = -Infinity;
    this._userSpoke = false;
    this._runStart = 0;
    this._lastHigh = -Infinity;
    this._hits = 0;
    this._mutedAt = 0;
    this._quietSince = 0;
    this._timer = null;
  }

  /** True while the guard holds the audio muted. */
  get muted() { return this._mutedAt > 0; }

  /** A vad_score arrived. Returns true when it started a barge-in. */
  noteVad(score) {
    // Read both meters on every score, speech or not: that is how a
    // frozen reading is told from a measured one before speech starts.
    const mic = this._readMic();
    this._outWatch.note(this._level(this._out));
    if (!Number.isFinite(score) || score < BARGE.VAD_MIN) return false;
    const t = this._now();
    if (t - this._lastHigh > BARGE.GAP_MS) {
      this._runStart = t;
      this._hits = 0;
    }
    this._lastHigh = t;
    this._hits += 1;
    if (this.muted || !this._canBarge()) return false;
    if (t - this._runStart < BARGE.SPEECH_MS || this._hits < BARGE.MIN_HITS) return false;
    if (mic.live && mic.level < BARGE.MIC_MIN) return false;
    this._mute(t);
    return true;
  }

  /** The provider's mode: 'speaking' or 'listening'. */
  noteMode(mode) {
    const speaking = mode === 'speaking';
    if (this._speaking || speaking) this._lastSpeakingAt = this._now();
    this._speaking = speaking;
  }

  /** The provider committed the originator's words as a turn. */
  noteUserTranscript() {
    if (this.muted) this._userSpoke = true;
  }

  /** A reply's text arrived. With no output meter, one that follows the
   *  originator's new words is the answer to them: let it be heard. */
  noteAgentResponse() {
    if (this.muted && this._userSpoke && this._outWatch.stale) this._release();
  }

  /** The provider cut the reply itself: nothing left to hold back. */
  noteInterruption() {
    if (this.muted) this._release();
    this._runStart = 0;
    this._hits = 0;
  }

  /** The call ended. */
  reset() {
    if (this.muted) this._release();
    this._runStart = 0;
    this._hits = 0;
    this._lastHigh = -Infinity;
    this._micWatch.reset();
    this._outWatch.reset();
    this._micFrozenTold = false;
    this._speaking = false;
    this._lastSpeakingAt = -Infinity;
  }

  /** True when the mic reading has stopped changing. */
  get micFrozen() { return this._micWatch.stale; }

  _readMic() {
    const level = this._level(this._mic);
    const live = this._micWatch.note(level);
    // A frozen 0 is silence or a muted mic: only a stuck value is told.
    const frozen = !live && level > 0;
    if (frozen !== this._micFrozenTold && (frozen || live)) {
      this._micFrozenTold = frozen;
      try { this._onMicMeter({ mic: frozen ? 'frozen' : 'live', value: level }); }
      catch (err) { console.warn('[voice] mic meter', err); }
    }
    return { level, live };
  }

  /** Check whether the old audio is over. Runs on a timer while muted. */
  tick() {
    if (!this.muted) return;
    const t = this._now();
    const out = this._level(this._out);
    const live = this._outWatch.note(out);
    const cap = live ? BARGE.MAX_MUTE_MS : BARGE.MAX_MUTE_DEAD_MS;
    if (t - this._mutedAt >= cap) { this._release(); return; }
    if (!live) {
      const heard = Math.max(this._lastSpeakingAt, this._lastHigh);
      if (!this._speaking && t - heard >= BARGE.DEAD_QUIET_MS
          && t - this._mutedAt >= BARGE.MIN_MUTE_MS) this._release();
      return;
    }
    if (out >= BARGE.OUTPUT_QUIET) { this._quietSince = 0; return; }
    if (!this._quietSince) this._quietSince = t;
    if (t - this._quietSince >= BARGE.QUIET_MS && t - this._mutedAt >= BARGE.MIN_MUTE_MS) {
      this._release();
    }
  }

  _level(fn) {
    try {
      const v = fn();
      return Number.isFinite(v) ? v : 0;
    } catch (_) {
      return 0;
    }
  }

  _mute(t) {
    this._mutedAt = t;
    this._quietSince = 0;
    this._userSpoke = false;
    this._timer = setInterval(() => this.tick(), BARGE.TICK_MS);
    try { this._onBarge(); } catch (err) { console.warn('[voice] barge-in', err); }
  }

  _release() {
    this._mutedAt = 0;
    this._quietSince = 0;
    if (this._timer) clearInterval(this._timer);
    this._timer = null;
    try { this._onRelease(); } catch (err) { console.warn('[voice] barge-in release', err); }
  }
}
