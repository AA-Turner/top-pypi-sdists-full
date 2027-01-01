/* @scry.entry
id: code.voice-meter-frozen-watch~85f63fa3
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:barge-in", "barge-in", "CarPlay", "frozen-meter", "AudioContext", "scope:dashboard", "dashboard"]
summary: >
  MeterWatch tells a /voice level reading that is measuring from one that
  is frozen: iOS suspends the page's Web Audio while the phone is locked
  or the app is in the background, and getInputVolume and getOutputVolume
  then return the same value for the rest of the call. Used by the
  barge-in guard and the floor tracker. Also: frozen mic level, stuck
  input_level, barge-in broken on CarPlay, locked phone, suspended
  AudioContext, analyser not updating.
rationale: >
  Code that gates on a level reading fails silently when the reading
  stops changing; on 2026-12-25 that disabled barge-in in a car.
applies: >
  reading input_level or output_level on /voice, gating anything on a
  level meter, debugging audio behaviour with the phone locked
seeded_questions:
  - "Why is input_level the same value for minutes?"
  - "What happens to the voice level meters when the phone is locked?"
  - "frozen analyser iOS suspended AudioContext"
@scry.entry.end */

/**
 * voice-meter.js — whether a call's level meter is still measuring.
 *
 * The mic and output levels are read from Web Audio analysers. When iOS
 * suspends the page's AudioContexts (locked screen, app in the
 * background, as in a car), the call itself goes on but every read
 * returns the last value computed, to the last digit. On 2026-12-25 the
 * mic meter of a CarPlay call read 0.0002910539215686274 for nine
 * minutes.
 *
 * A meter that measures changes between reads; in true silence it reads
 * exactly 0 and changes as soon as there is sound. So a value that has
 * not changed for staleMs says nothing about the audio.
 */

export const METER_STALE_MS = 2000;

export class MeterWatch {
  constructor({ staleMs = METER_STALE_MS, now = () => Date.now() } = {}) {
    this._staleMs = staleMs;
    this._now = now;
    this.reset();
  }

  /** Forget the readings (a new call). */
  reset() {
    this.value = null;
    this._changedAt = 0;
    this.stale = false;
  }

  /** Note one reading. Returns true while the meter is measuring. */
  note(value) {
    const t = this._now();
    if (value !== this.value) {
      this.value = value;
      this._changedAt = t;
    }
    this.stale = t - this._changedAt >= this._staleMs;
    return !this.stale;
  }
}
