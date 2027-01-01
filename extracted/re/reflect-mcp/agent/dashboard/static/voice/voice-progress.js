/* @scry.entry
id: code.voice-progress-spoken-schedule~5883af26
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:voice-ask-progress", "voice-ask-progress", "ask-progress", "spoken-updates", "scope:dashboard", "dashboard", "turn-queue"]
summary: >
  Spoken progress for a running /voice ask (unit 2 of
  design.voice-ask-progress-updates, the answered schedule). The
  ProgressSpeaker decides, on each poll of an ask this call made, when
  the page queues a [REFLECT PROGRESS] item: the acknowledgement at the
  15 s slot once the fork has made a tool call or written an update (not
  said if nothing happened by the first update slot), then at 45 s and
  every 60 s after (105, 165, ...) the latest update, only if it is
  newer than the last one handed to the Overseer. Four interval
  settings plus the spoken switch (R6) come from GET /voice/session
  (agent/runtime/voice-progress.yaml). A cut-off spoken item turns that
  ask's updates off (R5). After an update was handed over and not cut,
  the result carries the "Already said to the originator in a progress
  update" line. Also: ProgressSpeaker, PROGRESS_PREFIX, slot schedule,
  acknowledgement, ack slot 15 s, first gap 30 s, later gap 60 s, later
  from 60 s, nextSlot, normalizeSettings, ackMessage, updateMessage,
  alreadySaidLine, spoken updates switch, R5 cut mutes, R6.
rationale: >
  Keeps the schedule and its rules in one module with no DOM or
  provider code, so the rules are tested under node and the engine only
  routes polls, sends and cuts into it.
applies: >
  changing when a running voice ask is spoken, changing the progress
  intervals, debugging an update said twice or never, changing the
  acknowledgement or update wording
seeded_questions:
  - "When does /voice speak a progress update for a running ask?"
  - "Where are the voice progress intervals set?"
  - "voice progress acknowledgement 15 seconds slot"
  - "Already said to the originator in a progress update"
  - "How do I turn spoken progress updates off?"
depends_on: ["design.voice-ask-progress-updates~9bdd41bd", "code.voice-queue-turn-queue~83ffd4af"]
@scry.entry.end */

/**
 * voice-progress.js — when a running ask is spoken, and in what words.
 *
 * A slot is a moment, counted from the start of an ask, at which the
 * page may queue one spoken item for that ask. With the defaults:
 *
 *   15 s  acknowledgement   45 s  update   105 s, 165 s, ...  update
 *
 * The page reads the ask's age from the poll (elapsed_s), so a reload
 * or a reconnect finds its place in the schedule. When a poll passes
 * several slots at once, only the last one acts.
 */

export const PROGRESS_PREFIX = '[REFLECT PROGRESS]: ';

// A queued progress item older than this is dropped at release (R4).
export const PROGRESS_MAX_AGE_MS = 20000;

export const DEFAULT_SETTINGS = Object.freeze({
  spoken: true,       // R6: false turns every spoken item off
  ack_s: 15,          // the acknowledgement's slot; 0 turns it off
  first_gap_s: 30,    // the gap after the acknowledgement's slot
  later_gap_s: 60,    // the gap once a slot would fall past later_from_s
  later_from_s: 60,   // the moment the later gap starts
});

/** The settings with every bad or missing value set to its default. */
export function normalizeSettings(raw) {
  const out = { ...DEFAULT_SETTINGS };
  if (!raw || typeof raw !== 'object') return out;
  if (typeof raw.spoken === 'boolean') out.spoken = raw.spoken;
  for (const key of ['ack_s', 'later_from_s']) {
    const v = Number(raw[key]);
    if (raw[key] != null && Number.isFinite(v) && v >= 0) out[key] = v;
  }
  for (const key of ['first_gap_s', 'later_gap_s']) {
    const v = Number(raw[key]);
    if (raw[key] != null && Number.isFinite(v) && v > 0) out[key] = v;
  }
  return out;
}

/** The update slot after slot `t` (seconds from the ask's start). */
export function nextSlot(t, s) {
  const next = t + s.first_gap_s;
  return next > s.later_from_s ? t + s.later_gap_s : next;
}

/** The first n slots of the schedule: [{at, kind: 'ack'|'update'}]. */
export function slots(settings, n = 6) {
  const s = normalizeSettings(settings);
  const out = [];
  if (s.ack_s > 0) out.push({ at: s.ack_s, kind: 'ack' });
  let t = s.ack_s;
  while (out.length < n) {
    t = nextSlot(t, s);
    out.push({ at: t, kind: 'update' });
  }
  return out;
}

/** The first 60 characters of an ask's words, on one line. */
export function askName(request) {
  return String(request || '').replace(/\s+/g, ' ').trim().slice(0, 60);
}

/** The acknowledgement (design, "The spoken schedule"). */
export function ackMessage(request) {
  return `The ask "${askName(request)}" has started. reflect is working on it.`;
}

/**
 * An update: the ask's name, then `running` — the ledger's words for a
 * running ask with that update ("still running, 2 minutes in. Done so
 * far: <...>. Found so far: <...>."), which the engine builds with
 * runningWords so the two never differ.
 */
export function updateMessage(request, running) {
  return `The ask "${askName(request)}" is ${running}`;
}

/** The words after "Found so far:" in an update, or '' without the label. */
export function foundPart(update) {
  if (!update) return '';
  if (update.found) return String(update.found).trim();
  const text = String(update.text || '');
  const i = text.toLowerCase().indexOf('found so far:');
  return i < 0 ? '' : text.slice(i + 'found so far:'.length).trim();
}

/** The line a result carries after an update was spoken. */
export function alreadySaidText(found) {
  return `Already said to the originator in a progress update: "${found}"`;
}

export class ProgressSpeaker {
  /**
   * @param {object} o
   * @param {(item: object) => void} o.enqueue  queues a progress item
   * @param {(elapsedS: number, update: object) => string} [o.running]
   *        the ledger words for a running ask with that update
   */
  constructor({ enqueue, running } = {}) {
    this._enqueue = enqueue || (() => {});
    this._running = running ||
      ((elapsedS, update) => `still running. ${update.text}`);
    this.settings = normalizeSettings(null);
    this._jobs = new Map();
  }

  setSettings(raw) { this.settings = normalizeSettings(raw); }

  _state(jobId) {
    let st = this._jobs.get(jobId);
    if (!st) {
      const s = this.settings;
      st = {
        // The next slot not yet passed.
        next: s.ack_s > 0 ? s.ack_s : nextSlot(0, s),
        ackOpen: s.ack_s > 0,   // the acknowledgement may still be said
        heardN: 0,              // n of the last update handed over
        found: '',              // its "Found so far" words, if not cut
        muted: false,           // R5: a spoken item was cut off
      };
      this._jobs.set(jobId, st);
    }
    return st;
  }

  /**
   * A poll of a running ask this call made.
   * @param {string} jobId
   * @param {{request: string, elapsedS: number, steps: number,
   *          update: ?{n, text, done, found}}} p
   * @returns {?object} the item queued, or null
   */
  onPoll(jobId, { request, elapsedS, steps, update }) {
    if (!this.settings.spoken) return null;
    const s = this.settings;
    const st = this._state(jobId);
    if (st.muted) return null;
    const age = Number(elapsedS) || 0;
    // The acknowledgement waits in its window for the fork to start.
    if (st.ackOpen && age >= s.ack_s && st.next === s.ack_s) {
      st.next = nextSlot(s.ack_s, s);
    }
    if (st.ackOpen && age >= st.next) st.ackOpen = false;  // window over
    if (st.ackOpen && age >= s.ack_s) {
      if ((steps || 0) > 0 || update) {
        st.ackOpen = false;
        return this._queue({ jobId, kind: 'ack', text: ackMessage(request) });
      }
      return null;
    }
    // Update slots: only the last one this poll passed acts.
    let passed = false;
    while (age >= st.next) { passed = true; st.next = nextSlot(st.next, s); }
    if (!passed || !update || !(update.n > st.heardN)) return null;
    return this._queue({
      jobId, kind: 'update', n: update.n, found: foundPart(update),
      text: updateMessage(request, this._running(age, update)),
    });
  }

  _queue(item) {
    const out = { source: 'progress', ...item };
    this._enqueue(out);
    return out;
  }

  /** The queue sent a progress item to the Overseer. */
  onSent(item) {
    if (!item || item.source !== 'progress') return;
    const st = this._state(item.jobId);
    if (item.kind === 'update') {
      st.heardN = Math.max(st.heardN, item.n || 0);
      st.found = item.found || '';
    }
  }

  /** Items whose reply was cut (TurnQueue.noteCut): R5 for their asks. */
  onCut(items) {
    for (const item of items || []) {
      if (!item || item.source !== 'progress') continue;
      const st = this._state(item.jobId);
      st.muted = true;
      if (item.kind === 'update') st.found = '';
    }
  }

  /**
   * The Already said line for an ask's result, or '' when no update was
   * handed over, it was cut off, or it had no "Found so far:" words.
   */
  alreadySaidLine(jobId) {
    const st = this._jobs.get(jobId);
    return st && st.found ? alreadySaidText(st.found) : '';
  }

  /** The ask ended: forget it. */
  forget(jobId) { this._jobs.delete(jobId); }

  /** The call ended. */
  reset() { this._jobs.clear(); }
}
