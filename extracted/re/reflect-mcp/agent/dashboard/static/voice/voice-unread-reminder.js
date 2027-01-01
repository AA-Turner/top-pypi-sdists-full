/* @scry.entry
id: code.voice-unread-reminder~ff766dd0
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:weblab", "weblab", "unread-reminder", "voice-unread-reminder", "scope:dashboard", "dashboard"]
summary: >
  The reminder of weblab voice-unread-reminder: one short count line
  ("Three reports, three asks still unread.") that says what is waiting
  after the originator talked over an update. T1 ends a reply with the
  line only when the count changed since it was last said, T2 ends every
  reply with it, T3 says it once at a topic break (an answer ended and
  the originator said "ok" or nothing for about 4 seconds), T4 says it
  only after 2 seconds of silence and never as the end of a reply. C does
  nothing. A cut update invalidates the last count said, so the line
  comes again. "Skip" or "not now" silences the items waiting for the
  rest of the call. Also: unread reminder, count line, talked over update,
  barge-in reminder, topic break detection, skip reminders.
rationale: >
  Keeps the four ways of saying what is unread in one DOM-free module, so
  the originator can compare them on calls and the engine only wires it.
applies: >
  changing when the Overseer says what is unread, adding a treatment of
  voice-unread-reminder, debugging a missing or repeated count line
seeded_questions:
  - "How does the voice unread reminder decide when to speak?"
  - "How does T3 detect a topic break?"
  - "What does Skip do to reminders?"
@scry.entry.end */

/**
 * voice-unread-reminder.js — the count line of weblab
 * voice-unread-reminder. DOM-free (the voice engine split).
 */

import { UNREAD_PREFIX } from './voice-queue.js';
export { UNREAD_PREFIX };
/** No count line twice within this long (T3, T4). */
export const MIN_GAP_MS = 30000;
/** T3: quiet this long after an answer, with no reply from the originator,
 *  is a topic break (the floor is QUIET after 2 s; this adds the rest). */
export const BREAK_QUIET_MS = 4000;
const FLOOR_QUIET_MS = 2000;
export const POLL_MS = 15000;

const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven',
  'eight', 'nine', 'ten', 'eleven', 'twelve'];
const _num = (n) => (n >= 0 && n < WORDS.length ? WORDS[n] : String(n));

/** "Three reports, three asks still unread." A kind with none is left out;
 *  '' when nothing is unread. */
export function countLine({ reports = 0, asks = 0 } = {}) {
  const parts = [];
  if (reports > 0) parts.push(`${_num(reports)} report${reports === 1 ? '' : 's'}`);
  if (asks > 0) parts.push(`${_num(asks)} ask${asks === 1 ? '' : 's'}`);
  if (!parts.length) return '';
  const line = parts.join(', ') + ' still unread.';
  return line[0].toUpperCase() + line.slice(1);
}

const _SKIP = /^\s*(skip( (it|that|those|them|the reminders?))?|not now|later|never ?mind( that)?|(don'?t|do not) remind me|stop reminding me|no (more )?reminders?)\b/i;
/** The originator turns the waiting items down for now. */
export function isSkipLine(text) { return _SKIP.test(String(text || '')); }

const _ACK = /^\s*(ok(ay)?|alright|all right|right|got it|i see|thanks?|thank you|cool|great|nice|sure|yes|yeah|yep|mm+|uh[- ]?huh|understood|fine|good|perfect|makes sense)[\s.!,]*$/i;
/** A short acknowledgement: the answer is done and the topic can change. */
export function isAckLine(text) { return _ACK.test(String(text || '')); }

const _SAID = /still unread/i;
const _total = (c) => (c.reports || 0) + (c.asks || 0);
const _key = (c) => `${c.reports || 0}/${c.asks || 0}`;

export class UnreadReminder {
  /**
   * @param {object} o
   * @param {string} o.mode 'C', 'T1', 'T2', 'T3' or 'T4'
   * @param {object} o.floor FloorTracker (onFloorChange)
   * @param {() => Promise<{reports:number, asks:number}>} o.fetchCounts
   * @param {(text: string) => void} o.sendContext add to the Overseer's context
   * @param {(item: object) => void} o.enqueue queue an item for the next pause
   */
  constructor({ mode = 'C', floor, fetchCounts, sendContext, enqueue,
                now = () => Date.now(), setTimer = setTimeout,
                clearTimer = clearTimeout, setRepeat = setInterval,
                clearRepeat = clearInterval } = {}) {
    this.mode = ['T1', 'T2', 'T3', 'T4'].includes(mode) ? mode : 'C';
    this._floor = floor; this._fetch = fetchCounts;
    this._context = sendContext; this._enqueue = enqueue;
    this._now = now; this._setTimer = setTimer; this._clearTimer = clearTimer;
    this._setRepeat = setRepeat; this._clearRepeat = clearRepeat;
    this.counts = { reports: 0, asks: 0 };
    this.lastKey = null;     // the count last said (or being said)
    this.armedKey = null;    // the count the Overseer was told to end replies with
    this.skip = null;        // counts when the originator said skip
    this.lastFireAt = 0;
    this.userTurns = 0;
    this.cutSeen = false;
    this.breakOpen = false;
    this._timer = null; this._poll = null; this._unsub = null;
  }

  get active() { return this.mode !== 'C'; }

  start() {
    if (!this.active || !this._floor) return;
    this._unsub = this._floor.onFloorChange((s) => this._onFloor(s));
    this._poll = this._setRepeat(() => { this.refresh(); }, POLL_MS);
    this.refresh();
  }

  stop() {
    if (this._unsub) this._unsub();
    this._unsub = null;
    if (this._poll) this._clearRepeat(this._poll);
    this._poll = null;
    this._clearBreakTimer();
  }

  /** Read the counts and act on them. */
  async refresh() {
    if (!this.active) return;
    try {
      const c = await this._fetch();
      if (c && Number.isFinite(c.reports) && Number.isFinite(c.asks)) this.counts = c;
    } catch (_) { /* keep the last counts */ }
    if (this.skip) {
      this.skip = { reports: Math.min(this.skip.reports, this.counts.reports),
                    asks: Math.min(this.skip.asks, this.counts.asks) };
    }
    if (!_total(this.counts)) this.lastKey = null;
    this._sync();
  }

  _suppressed() {
    const s = this.skip;
    return !!s && this.counts.reports <= s.reports && this.counts.asks <= s.asks;
  }

  _due() {
    return _total(this.counts) > 0 && !this._suppressed() && _key(this.counts) !== this.lastKey;
  }

  /** T1, T2: keep the Overseer's instruction in step with the count. */
  _sync() {
    if (this.mode !== 'T1' && this.mode !== 'T2') return;
    let want = null;
    if (this.mode === 'T2') want = _total(this.counts) > 0 && !this._suppressed() ? _key(this.counts) : null;
    else want = this._due() ? _key(this.counts) : null;
    if (want === this.armedKey) return;
    this.armedKey = want;
    if (!want) { this._context(UNREAD_PREFIX + 'Stop adding the unread line to your replies.'); return; }
    const line = countLine(this.counts);
    const how = this.mode === 'T2'
      ? 'End every reply you give with this one short line, after your answer, until a new [UNREAD REMINDER] note changes it: '
      : 'End your next reply with this one short line, after your answer. Say it once; do not add it to later replies unless a new [UNREAD REMINDER] note asks: ';
    this._context(UNREAD_PREFIX + how + '"' + line + '" Do not read the items themselves unless the originator asks for them.');
  }

  /** An Overseer reply ended (final text). */
  noteOverseerReply(text) {
    if (!this.active) return;
    const said = _SAID.test(String(text || ''));
    if (said && this.armedKey) {
      this.lastKey = this.armedKey;
      if (this.mode === 'T1') this.armedKey = null;
    }
    if (this.mode === 'T3' && !said) this.breakOpen = true;
    this.refresh();
  }

  /** The originator said something (a final transcript). */
  noteUserText(text) {
    if (!this.active) return;
    this.userTurns += 1;
    if (isSkipLine(text)) {
      this.skip = { ...this.counts };
      this.breakOpen = false;
      this._clearBreakTimer();
      this._sync();
      return;
    }
    if (this.mode === 'T3' && this.breakOpen) {
      this._clearBreakTimer();
      this.breakOpen = false;
      if (isAckLine(text)) this._fire();
    }
  }

  /** A reply the page sent was talked over: the item stays unread, and
   *  the count line is owed again. */
  noteCut() {
    if (!this.active) return;
    this.cutSeen = true;
    this.lastKey = null;
    this.refresh();
  }

  _onFloor(state) {
    if (state !== 'quiet') { this._clearBreakTimer(); return; }
    if (this.mode === 'T4' && (this.userTurns > 0 || this.cutSeen)) this._fire();
    if (this.mode === 'T3' && this.breakOpen && !this._timer) {
      this._timer = this._setTimer(() => {
        this._timer = null;
        this.breakOpen = false;
        this._fire();
      }, BREAK_QUIET_MS - FLOOR_QUIET_MS);
    }
  }

  _clearBreakTimer() {
    if (this._timer) this._clearTimer(this._timer);
    this._timer = null;
  }

  /** T3, T4: queue the count line for the next pause. */
  async _fire() {
    if (this.mode !== 'T3' && this.mode !== 'T4') return;
    if (this._now() - this.lastFireAt < MIN_GAP_MS && this.lastFireAt) return;
    await this.refresh();
    if (!this._due()) return;
    this.lastFireAt = this._now();
    this.lastKey = _key(this.counts);
    this._enqueue({ source: 'unread', text: countLine(this.counts), key: _key(this.counts) });
  }
}
