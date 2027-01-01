/* @scry.entry
id: code.voice-queue-turn-queue~83ffd4af
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:turn-taking", "turn-taking", "turn-queue", "TurnQueue", "scope:dashboard", "dashboard", "release-gate", "overseer-hold"]
summary: >
  TurnQueue for /voice (design.voice-turn-queue U1, U2): one queue for
  finished ask results and landed-report notices. Releases only when
  the FloorTracker says QUIET (2.0 s shared silence, no reply pending, 6 s
  reply-pending wait) and every release gate passes; then queued ask
  results go out as one user message (send_user_text), each with the [REFLECT RESULT]
  prefix, and queued report notices follow at the next pause as their own
  message (a notice after a result went unspoken, 2026-12-16). Acks a job when the message is sent, not when
  it is queued. Before the first send of an ask result or report notice
  the queue claims it from the server (claim option, POST
  /voice/deliver/claim, voice_delivery.py) and drops what was told
  elsewhere: by another page, or by list_reflect_asks (bug 8f0b6a1c).
  A barge-in on the reply drops its items and never says them again
  (noteCut): the originator talking over a result means stop, and a
  repeat at the next pause sounded like the barge-in had failed
  (originator voice call 2026-12-23). The result stays unread on /voice
  and the Overseer can read it when asked. Report notices go out as one [REPORT NOTICE] block after
  the results: two reports in full (needs-you first), then one overflow
  line; a queued notice is dropped when an Overseer reply names its track
  and repeats its subject (noteOverseerReply, saidSubject). Release gates (addGate/hold/holdForTurn) are where the
  Overseer hold and the reconnect "Welcome back" recap plug in. Progress
  items of running asks ([REFLECT PROGRESS], voice-progress.js) go out
  after results and before notices, one kind to a message; a newer one
  replaces an ask's queued one, the ask's result removes it, it is
  dropped after 20 s in the queue and never re-queued after a cut. Also:
  result delivery, pendingInjections replacement, ack at send, barge-in
  drop, cut result not read again, release gate hook, recap hold, opening turn hold, REPORT NOTICE
  format, formatReportNotice, two-entry cap, overflow line, report drop,
  notice never after a result, enqueueAll, report notices not announced,
  claim before send, told twice, said twice, duplicate result, cut after
  most spoken, dropWhere, delivery_dropped.
rationale: >
  Replaces _pendingInjections/_flushPending and the mode check in
  _deliverResult, which released results mid-answer and while the
  originator talked, and acked results that were never spoken.
applies: >
  changing how ask results or report notices reach the Overseer, adding
  the Overseer hold gate, holding the queue behind the reconnect recap,
  debugging a result that was never spoken or spoken twice
seeded_questions:
  - "Where does the Overseer hold plug into the /voice queue?"
  - "When is a /voice ask result acked as delivered?"
  - "TurnQueue release gate hook"
  - "voice result queue barge-in requeue once"
  - "How is the [REPORT NOTICE] block built?"
  - "landed report notice dropped when Overseer names track"
  - "Why were /voice report notices not spoken?"
depends_on: ["design.voice-turn-queue~dda47cfd", "code.voice-turns-floor-tracker~a83d34da"]
@scry.entry.end */

/**
 * voice-queue.js — the turn-aware queue for things the page says to the
 * Overseer unprompted.
 *
 * Release rule: the floor is QUIET (voice-turns.js: 2.0 s shared silence
 * and no reply pending; a reply is pending for up to 6 s) AND every
 * release gate passes. Then all queued items go out as one
 * user message (send_user_text) and the floor expects a reply.
 *
 * Release gates: named predicates, all must return true. The Overseer
 * hold (design.voice-overseer-hold) is one gate; the reconnect recap
 * (design.voice-context-window Q4) holds the queue with hold() or
 * holdForTurn() until its turn ends. A gate that throws counts as closed.
 */

import { floor as defaultFloor, QUIET, OVERSEER } from './voice-turns.js';
import { PROGRESS_PREFIX, PROGRESS_MAX_AGE_MS } from './voice-progress.js';

// Prefix for ask results sent as a user message. The Overseer prompt
// says to speak a message with this prefix; the page hides it from the
// "You" rows.
export const REFLECT_PREFIX = '[REFLECT RESULT]: ';

// Prefix of the one report notice block a release can carry (U2). The
// Overseer prompt's "Report notices" paragraph keys on it; the page hides
// it from the "You" rows.
export const REPORT_PREFIX = '[REPORT NOTICE]: ';

// Prefix of a track update (a worker's one-line progress on an ask of
// this call, posted with `reflect ask update`). The Overseer prompt's
// "Track updates" paragraph keys on it; the page hides it from the
// "You" rows. Items have source 'track' and an updateId.
export const TRACK_PREFIX = '[TRACK UPDATE]: ';

// Prefix of the one count line of weblab voice-unread-reminder (T3, T4),
// queued like a notice: "Three reports, three asks still unread." Items
// have source 'unread'. The line is in the message, so the Overseer needs
// no prompt paragraph; the page hides it from the "You" rows.
export const UNREAD_PREFIX = '[UNREAD REMINDER]: ';

// Prefix of a Reflect reply (weblab voice-reflect-to-overseer, arm T2): the
// answer Reflect gave to a line the originator sent it, queued like a track
// update. The Overseer prompt's "Reflect replies" paragraph keys on it; the
// page hides it from the "You" rows. Items have source 'reflect' and turnIds.
export const REFLECT_REPLY_PREFIX = '[REFLECT REPLY]: ';

// Reports given in full per release; the rest share one overflow line
// that names at most OVERFLOW_TRACKS tracks, then "others".
export const REPORTS_IN_FULL = 2;
export const OVERFLOW_TRACKS = 3;

// Prefix of a line the originator typed on the page (typed input on
// /voice, 2026-12-18). The Overseer prompt's "Typed lines" paragraph
// keys on it: answer it, and pass it to ask_reflect word for word. It
// is sent at once, never through this queue: the originator is taking
// the floor. The page draws its row itself, so an echo of it is not a
// spoken line (no recording cut, no hold mute).
export const TYPED_PREFIX = '[TYPED]: ';

/** The page's note that a hold ended with no words to answer (the wake
 *  word heard locally, or a tap). The Overseer says it is back. */
export const HOLD_ENDED_PREFIX = '[HOLD ENDED]: ';
export const HOLD_ENDED_TEXT = HOLD_ENDED_PREFIX +
  'The hold is over: the originator came back from a side conversation ' +
  'and said only your name, or tapped to wake you. Do NOT call ' +
  'skip_turn. Say "I\'m back." in one short line and wait for them. ' +
  'Do not say anything else.';

/** A system failure the page tells the Overseer at once (agent/lib/alarms.py). */
export const ALARM_PREFIX = '[REFLECT ALARM]: ';

/** True for a line the originator typed, as the provider echoes it. */
export function isTyped(text) {
  return typeof text === 'string' && text.startsWith(TYPED_PREFIX);
}

/** True for a message the page sent, not the originator. */
export function isInjected(text) {
  return typeof text === 'string' &&
    (text.startsWith(REFLECT_PREFIX) || text.startsWith(REPORT_PREFIX) ||
     text.startsWith(PROGRESS_PREFIX) || text.startsWith(TRACK_PREFIX) ||
     text.startsWith(REFLECT_REPLY_PREFIX) || text.startsWith(HOLD_ENDED_PREFIX) ||
     text.startsWith(UNREAD_PREFIX) || text.startsWith(ALARM_PREFIX));
}

// A tool answer the Overseer reads out is watched (watchReply). A watch no
// reply begins on within this long is dropped: the Overseer said nothing.
export const WATCH_WAIT_MS = 20000;
// After the Overseer's voice stops and the originator's does not leave the
// floor quiet, this long before the reply counts as ended with no cut.
export const WATCH_SETTLE_MS = 1500;
// A watch set while the Overseer was speaking counts as heard only when
// its voice was still heard this long after the watch was set.
export const WATCH_VOICE_MS = 800;
// The Overseer has been silent this long: the reply to a release has
// ended, whatever the floor says (it stays OVERSEER for 2 s after the last
// sound). Pauses between sentences in a reply are under this (the turn log
// of 2026-12-24); the 3 s flicker of the provider's mode is not audio.
export const REPLY_ENDED_MS = 1000;
// A cut that arrives before the reply to a release began, with the
// originator silent for this long, was for some other reply (the reply to
// the originator's own sentence, a tool answer): it does not touch the
// release (2026-12-24 05:46:04, the provider's interruption came 95 ms
// after the release and the Overseer then spoke it).
export const STALE_CUT_MS = 1000;

/** Claim key of an item told at most once: ask results, report
 *  notices and track updates. Progress items have none. */
export function claimKey(item) {
  if (!item) return '';
  if (item.source === 'report') return item.reportId ? 'report:' + item.reportId : '';
  if (item.source === 'track') return item.updateId ? 'update:' + item.updateId : '';
  if (item.source === 'progress') return '';
  return item.jobId ? 'job:' + item.jobId : '';
}

// Release order: ask results, then progress items of running asks, then
// report notices; one kind to a message (design.voice-ask-progress-updates,
// unit 2). An item with no known source is a result.
const _ORDER = { job: 0, progress: 1, track: 1, reflect: 1, report: 2, unread: 3 };
const _rank = (item) => _ORDER[item.source] ?? 0;

export class TurnQueue {
  /**
   * @param {object} o
   * @param {FloorTracker} [o.floor]
   * @param {(text: string) => boolean} o.send  true if the message went out
   * @param {(item: object) => void} [o.onSent] once per item, first send (ack)
   * @param {(items: object[]) => Promise<Set<string>>} [o.claim] asks the
   *   server which of these items this page may tell (keys of claimKey);
   *   the rest were told another way and are dropped. A claim that fails
   *   lets every item go (a repeat is better than a lost result).
   *   Without it nothing is claimed.
   * @param {(items: object[], why: string) => void} [o.onDropped] items
   *   dropped as already told: 'claimed' (told elsewhere) or 'spoken'
   *   (most of the reply was said before a cut)
   * @param {(items: object[]) => void} [o.onSpoken] the Overseer finished
   *   speaking the reply to a release: it began and ended with no cut
   *   (the read state of an ask, voice_read_state.py). A reply that was
   *   cut, or a call that ended first, reports nothing.
   * @param {() => boolean} [o.canHear] false while the Overseer's sound
   *   is off (muted, or a hold), when a finished reply was not heard
   */
  constructor({ floor = defaultFloor, send, onSent = () => {}, claim = null,
                revise = null, onDropped = () => {}, onSpoken = () => {},
                canHear = () => true } = {}) {
    this._floor = floor;
    this._send = send;
    this._onSent = onSent;
    this._claim = claim;
    this._revise = revise;
    this._revising = false;
    this._onDropped = onDropped;
    this._onSpoken = onSpoken;
    this._canHear = canHear;
    // True once the Overseer's voice has been heard since the release
    // now in flight (the floor reached OVERSEER).
    this._heard = false;
    // Overseer replies (agent_response) begun since the release in flight:
    // the first is the release's, a second means the release's has ended.
    this._replies = 0;
    // Replies the page is watching for the same, none made by a release:
    // one per tool answer the Overseer reads out (watchReply). Several
    // can be open at once: a read-through calls the tool again before
    // the reply to the last call has ended.
    this._watches = [];
    this._claiming = false;
    this._items = [];
    this._gates = new Map();
    this._inFlight = null;
    this._unsub = floor.onFloorChange((s, prev) => this._onFloor(s, prev));
  }

  _onFloor(state, prev) {
    if (state === OVERSEER) {
      if (this._inFlight) this._heard = true;
      // A reply began after these watches were set (or, for one set while
      // the Overseer was speaking, went on): it is the one that reads them.
      for (const w of this._watches) if (!w.endedAt) w.heard = true;
      return;
    }
    // The Overseer's voice stopped: the replies watched so far have ended.
    if (prev === OVERSEER) this._endWatches(state === QUIET);
    if (state !== QUIET) return;
    // The reply to the last release ended without a cut. When the
    // Overseer's voice was heard in it, it finished speaking the items;
    // when it never began, the items were not said (logged, unread).
    const flight = this._inFlight;
    if (flight) this._finishFlight(flight, true);
    // Nothing is left unheard after the floor is quiet: a watch no reply
    // began on is dropped (the Overseer said nothing about it).
    for (const w of this._watches.slice()) {
      if (w.endedAt) this._commitWatch(w);
      else if (!w.heard) this._dropWatch(w);
    }
    this.tryRelease();
  }

  /**
   * The Overseer went quiet: each watch whose reply began has ended. Heard
   * means the floor entered OVERSEER after the watch was set, or, for a
   * watch set while the Overseer was already speaking, that its voice was
   * still heard WATCH_VOICE_MS after the watch was set (so "one moment"
   * said before the answer arrived is not taken for the answer).
   * It is read once the floor is quiet; going to the originator instead
   * waits WATCH_SETTLE_MS, in case an interruption is what stopped it.
   */
  _endWatches(quiet) {
    const snap = typeof this._floor.snapshot === 'function' ? this._floor.snapshot() : null;
    const lastVoice = snap && snap.overseer_ms != null ? Date.now() - snap.overseer_ms : 0;
    const now = Date.now();
    for (const w of this._watches.slice()) {
      if (w.endedAt) continue;
      if (!w.heard && lastVoice >= w.at + WATCH_VOICE_MS) w.heard = true;
      if (!w.heard) continue;
      w.endedAt = now;
      if (quiet) this._commitWatch(w);
      else w.settle = setTimeout(() => this._commitWatch(w), WATCH_SETTLE_MS);
    }
  }

  _commitWatch(w) {
    if (!this._watches.includes(w)) return;
    this._dropWatch(w);
    if (!this._canHearNow()) return;
    try { w.done(); } catch (err) { console.warn('[voice] watchReply', err); }
  }

  _dropWatch(w) {
    clearTimeout(w.settle);
    clearTimeout(w.expire);
    this._watches = this._watches.filter(x => x !== w);
  }

  _canHearNow() {
    try { return !!this._canHear(); } catch (err) { return false; }
  }

  /**
   * Watch the next reply, one this queue did not send (the Overseer
   * reading out a tool's answer): done() runs when it has begun and
   * ended with no cut, and the Overseer's sound was on. A cut drops the
   * watch (or the ones that reply was speaking), and so does the end of
   * the call. Watches add up: a tool answer read out while an earlier
   * one's reply is still ending does not replace it. A watch no reply
   * begins on within WATCH_WAIT_MS is dropped.
   */
  watchReply(done) {
    const w = { heard: false, endedAt: 0, done, at: Date.now(), settle: null, expire: null };
    w.expire = setTimeout(() => this._dropWatch(w), WATCH_WAIT_MS);
    this._watches.push(w);
    return w;
  }

  /** Queue an item: {source: 'job'|'progress'|'report', text, jobId?, ...}. */
  enqueue(item) {
    this.enqueueAll([item]);
  }

  /**
   * Queue several items, then try one release, so a feed batch of N
   * reports goes out as one "N new reports" block, not N notices.
   */
  enqueueAll(items) {
    const now = Date.now();
    for (const item of items) {
      const next = { source: 'job', attempts: 0, at: now, ...item };
      if (next.jobId && (next.source === 'progress' || next.source === 'job')) {
        // R3: a newer progress item of an ask replaces the queued one.
        // R4: the ask's result removes its queued progress items.
        this._items = this._items.filter(i =>
          !(i.source === 'progress' && i.jobId === next.jobId));
      }
      this._items.push(next);
    }
    this.tryRelease();
  }

  /** Add a release gate; release waits until predicate() is true. */
  addGate(name, predicate) {
    this._gates.set(name, predicate);
  }

  removeGate(name) {
    if (this._gates.delete(name)) this.tryRelease();
  }

  /** Hold the queue under `name` until release(name). */
  hold(name) { this.addGate(name, () => false); }

  release(name) { this.removeGate(name); }

  /**
   * Hold the queue until the floor next reaches QUIET: the turn under way
   * (an opening message, a recap) is over. Releases at once if the floor
   * is already QUIET.
   */
  holdForTurn(name) {
    if (this._floor.floorState() === QUIET) return;
    this.hold(name);
    const unsub = this._floor.onFloorChange((s) => {
      if (s !== QUIET && s !== 'off') return;
      unsub();
      this.release(name);
    });
  }

  gatesOpen() {
    for (const [name, pred] of this._gates) {
      let ok = false;
      try { ok = !!pred(); } catch (err) { console.warn('[voice] gate', name, err); }
      if (!ok) return false;
    }
    return true;
  }

  /**
   * Send what is queued if the floor is QUIET and every gate passes.
   * Ask results go first, all together; report notices wait for the next
   * pause and go as their own message. The Overseer prompt treats only a
   * message that begins with [REPORT NOTICE] as a notice: put after a
   * [REFLECT RESULT] block it was skipped (2026-12-16 session log).
   */
  tryRelease() {
    if (!this._items.length) return false;
    if (this._floor.floorState() !== QUIET) return false;
    if (!this.gatesOpen()) return false;
    // R4: a progress item that waited 20 s is old news; drop it.
    const now = Date.now();
    this._items = this._items.filter(i =>
      i.source !== 'progress' || now - i.at <= PROGRESS_MAX_AGE_MS);
    if (!this._items.length) return false;
    const sorted = this._items.slice().sort((a, b) =>
      (_rank(a) - _rank(b)) || (a.at - b.at));
    const first = _rank(sorted[0]);
    const batch = sorted.filter(i => _rank(i) === first);
    // Each result and notice is told once, by whichever path is first
    // (bug 8f0b6a1c): claim the batch from the server before sending.
    if (this._claim) {
      if (this._claiming) return false;
      const ask = batch.filter(i => !i.claimed && claimKey(i));
      if (ask.length) {
        this._claimThenRelease(ask);
        return false;
      }
    }
    // A question answered since an item's text was written is not sent
    // as open: items that hold a question block are checked just before.
    if (this._revise) {
      if (this._revising) return false;
      const stale = batch.filter(i => holdsQuestion(i.text) &&
        !(now - i.revisedAt < REVISED_FOR_MS));
      if (stale.length) {
        this._reviseThenRelease(stale);
        return false;
      }
    }
    const text = formatRelease(batch);
    if (!this._send || !this._send(text)) return false;
    this._items = this._items.filter(i => !batch.includes(i));
    this._inFlight = batch;
    this._heard = false;
    this._replies = 0;
    this._floor.expectReply();
    for (const item of batch) {
      if (item.sent) continue;
      item.sent = true;
      try { this._onSent(item); } catch (err) { console.warn('[voice] onSent', err); }
    }
    return true;
  }

  /**
   * Put the server's current wording on items that hold a question, then
   * try the release again. A failed check sends the text as it is.
   */
  async _reviseThenRelease(items) {
    this._revising = true;
    let texts = null;
    try {
      texts = await this._revise(items.map(i => i.text));
    } catch (err) {
      console.warn('[voice] question check failed; sending anyway', err);
    }
    items.forEach((item, n) => {
      if (texts && typeof texts[n] === 'string') item.text = texts[n];
      item.revisedAt = Date.now();
    });
    this._revising = false;
    this.tryRelease();
  }

  /**
   * Ask the server which items this page may tell; drop the rest, mark
   * the won ones claimed, then try the release again (the floor may have
   * moved on while the claim was out; a claimed item waits for the next
   * pause like any other).
   */
  async _claimThenRelease(items) {
    this._claiming = true;
    let won = null;
    try {
      won = await this._claim(items);
    } catch (err) {
      console.warn('[voice] claim failed; sending anyway', err);
    }
    const refused = [];
    for (const item of items) {
      if (!won || won.has(claimKey(item))) item.claimed = true;
      else refused.push(item);
    }
    if (refused.length) {
      this._items = this._items.filter(i => !refused.includes(i));
      try { this._onDropped(refused, 'claimed'); } catch (err) { console.warn('[voice] onDropped', err); }
    }
    this._claiming = false;
    this.tryRelease();
  }

  /**
   * An interruption, agent_response_correction or page barge-in: if it
   * cut the reply to a release, its items are dropped. They are never said
   * again: the originator talked over them, and hearing the same item at
   * the next pause sounded like the barge-in had failed. They were acked
   * when sent, stay unread on /voice, and the Overseer still has the text.
   * Two cuts do not touch the release (2026-12-24 turn log):
   *   - its reply had ended already (replyEnded): the items were spoken,
   *     the cut is for a later reply or for nothing;
   *   - its reply had not begun and the originator was not on the line
   *     (stale): the cut was for the reply the originator's own sentence
   *     got. The release stays in flight.
   * @returns {{requeued: object[], dropped: object[]}} requeued is
   *   always empty
   */
  noteCut() {
    const cut = this._inFlight;
    this._cutWatches();
    if (!cut) return { requeued: [], dropped: [] };
    if (this._replyEnded()) {
      this._finishFlight(cut, true);
      return { requeued: [], dropped: [] };
    }
    if (!this._heard && !this._originatorOnLine()) {
      return { requeued: [], dropped: [] };
    }
    this._inFlight = null;
    this._heard = false;
    this._replies = 0;
    const dropped = cut.map(item => ({ ...item, attempts: (item.attempts || 0) + 1 }));
    try { this._onDropped(dropped, 'cut'); } catch (err) { console.warn('[voice] onDropped', err); }
    return { requeued: [], dropped };
  }

  /** The release's reply is over: the Overseer was heard in it and then a
   *  later reply began or the Overseer has been silent REPLY_ENDED_MS. */
  _replyEnded() {
    if (!this._inFlight || !this._heard) return false;
    if (this._replies >= 2) return true;
    const ms = this._snap().overseer_ms;
    return Number.isFinite(ms) && ms >= REPLY_ENDED_MS;
  }

  /** The originator's voice was on the line within STALE_CUT_MS. */
  _originatorOnLine() {
    const ms = this._snap().originator_ms;
    return Number.isFinite(ms) && ms < STALE_CUT_MS;
  }

  _snap() {
    try {
      return (typeof this._floor.snapshot === 'function' && this._floor.snapshot()) || {};
    } catch (_) { return {}; }
  }

  /** End the release in flight with no cut: its items were spoken when the
   *  Overseer was heard and the sound was on; logged as not said when no
   *  reply ever began. */
  _finishFlight(flight, quiet) {
    const heard = this._heard;
    this._inFlight = null;
    this._heard = false;
    this._replies = 0;
    if (heard && this._canHearNow()) {
      try { this._onSpoken(flight); } catch (err) { console.warn('[voice] onSpoken', err); }
    } else if (!heard && quiet) {
      try { this._onDropped(flight, 'no_reply'); } catch (err) { console.warn('[voice] onDropped', err); }
    }
  }

  /**
   * An interruption cut a reply. It cut the one being spoken; when none
   * is, it cut the one that just ended (the originator's voice moved the
   * floor before the provider's event came). Watches whose reply began
   * and have not been read lose it; ones still waiting for their reply
   * are kept.
   */
  _cutWatches() {
    const speaking = this._watches.filter(w => w.heard && !w.endedAt);
    const cut = speaking.length ? speaking : this._watches.filter(w => w.endedAt);
    for (const w of cut) this._dropWatch(w);
  }

  /** Take out queued items that were told another way (pred true). */
  dropWhere(pred) {
    const gone = this._items.filter(pred);
    if (gone.length) this._items = this._items.filter(i => !gone.includes(i));
    return gone;
  }

  /**
   * An Overseer reply started (agent_response). A queued report notice is
   * dropped when the reply tells that report: it names the track AND
   * repeats its subject (saidSubject). The originator already heard it,
   * from the [SUBSTRATE REPORTS] background notes. The track name alone
   * is not enough: the Overseer names reflect-worker in most replies
   * about ask results, which dropped every reflect-worker notice.
   * A paraphrase is missed, which only costs one notice too many.
   * Job results are never dropped this way.
   * @returns {object[]} the dropped report items
   */
  noteOverseerReply(text) {
    if (this._inFlight) this._replies += 1;
    const said = _norm(text);
    if (!said) return [];
    const dropped = [];
    this._items = this._items.filter((item) => {
      if (item.source !== 'report' || !item.track) return true;
      if (!said.includes(_norm(item.track))) return true;
      if (!saidSubject(said, item)) return true;
      dropped.push(item);
      return false;
    });
    return dropped;
  }

  /** Session ended: drop everything; returns the unsent items. */
  clear() {
    const unsent = this._items.filter(i => !i.sent);
    this._items = [];
    this._inFlight = null;
    this._heard = false;
    this._replies = 0;
    for (const w of this._watches.slice()) this._dropWatch(w);
    return unsent;
  }

  /** True while the Overseer's voice is being heard in the reply to a
   *  release (a result, progress line, track update or report notice). */
  replyInFlight() { return !!this._inFlight && this._heard && !this._replyEnded(); }

  size() { return this._items.length; }
}

/**
 * What a delivery_dropped row names: the ids of dropped items by kind,
 * so a track update (no job id) and a progress line (the ask's job id)
 * are not logged as the ask's result.
 */
export function droppedLogFields(items) {
  const ids = (src, key) => items.filter(i => i.source === src).map(i => i[key] || '');
  return {
    jobs: items.filter(i => (i.source || 'job') === 'job').map(i => i.jobId || ''),
    progress: ids('progress', 'jobId'),
    updates: ids('track', 'updateId'),
    reports: ids('report', 'reportId'),
    other: items.filter(i => !['job', 'progress', 'track', 'report'].includes(i.source || 'job'))
      .map(i => i.source),
  };
}

// How long a checked question block stays good before it is checked again.
const REVISED_FOR_MS = 3000;

/** True when text holds a bold numbered question ("**12. ...?**"). */
export function holdsQuestion(text) {
  return /^ {0,3}\*\*\d{1,6}\.\s/m.test(String(text || ''));
}

/**
 * One message for a release: job results first, each under its own
 * [REFLECT RESULT] prefix, then one [REPORT NOTICE] block.
 */
export function formatRelease(batch) {
  const jobs = batch.filter(i => i.source !== 'report' &&
    i.source !== 'progress' && i.source !== 'track' && i.source !== 'reflect' &&
    i.source !== 'unread');
  const unread = batch.filter(i => i.source === 'unread');
  const progress = batch.filter(i => i.source === 'progress');
  const tracked = batch.filter(i => i.source === 'track');
  const replies = batch.filter(i => i.source === 'reflect');
  const reports = batch.filter(i => i.source === 'report');
  const parts = jobs.map(i => REFLECT_PREFIX + i.text)
    .concat(progress.map(i => PROGRESS_PREFIX + i.text))
    .concat(tracked.map(i => TRACK_PREFIX + i.text))
    .concat(replies.map(i => REFLECT_REPLY_PREFIX + i.text));
  if (reports.length) parts.push(formatReportNotice(reports));
  for (const i of unread) {
    parts.push(UNREAD_PREFIX + 'Say exactly this one line, then stop and wait: "' +
      i.text + '" Do not read any item aloud unless the originator asks.');
  }
  return parts.join('\n\n');
}

/**
 * The [REPORT NOTICE] block (design.voice-turn-queue, TurnQueue >
 * Batching / More than one report). At most REPORTS_IN_FULL entries,
 * needs-you first, then by arrival; the rest become one overflow line
 * naming at most OVERFLOW_TRACKS tracks, then "others". Two reports from
 * one track are two entries.
 */
export function formatReportNotice(reports) {
  const ordered = reports.slice().sort((a, b) =>
    ((b.needsOriginator ? 1 : 0) - (a.needsOriginator ? 1 : 0)) || (a.at - b.at));
  const full = ordered.slice(0, REPORTS_IN_FULL);
  const rest = ordered.slice(REPORTS_IN_FULL);
  const n = reports.length;
  const lines = [`${REPORT_PREFIX}${n} new report${n === 1 ? '' : 's'}.`];
  for (const r of full) lines.push(_reportEntry(r));
  if (rest.length) {
    const tracks = [];
    for (const r of rest) {
      const t = r.track || 'unknown track';
      if (!tracks.includes(t)) tracks.push(t);
    }
    let names;
    if (tracks.length > OVERFLOW_TRACKS) {
      names = tracks.slice(0, OVERFLOW_TRACKS).join(', ') + ' and others';
    } else if (tracks.length === 1) {
      names = tracks[0];
    } else {
      names = tracks.slice(0, -1).join(', ') + ' and ' + tracks[tracks.length - 1];
    }
    lines.push(`- and ${rest.length} more, from ${names}.`);
  }
  return lines.join('\n');
}

function _clean(s) {
  return String(s || '').replace(/\s+/g, ' ').trim().replace(/[.\s]+$/, '');
}

function _reportEntry(r) {
  const track = r.track || 'unknown track';
  const subject = _clean(r.subject);
  const summary = _clean(r.summary);
  if (!subject && !summary) {
    // Neither: the Overseer says it from kind and track
    // ("iris-worker sent a report").
    return `- ${track}${r.needsOriginator ? ', needs you' : ''}. ` +
      `Kind: ${r.kind || 'report'}. No subject or summary.`;
  }
  let line = `- ${track}${r.needsOriginator ? ', needs you' : ''}.`;
  if (subject) line += ` Subject: ${subject}.`;
  if (summary) line += ` Summary: ${summary}.`;
  return line;
}

/** Lower-case, hyphens and underscores as spaces, for the drop check. */
function _norm(s) {
  return String(s || '').toLowerCase().replace(/[-_]+/g, ' ');
}

// Words too common in subjects to show which report a reply is about.
const _STOP = new Set(('about after again also before being from have into ' +
  'just more must need needs once only over same some than that their them ' +
  'then there these this were what when with without your report reports ' +
  'shipped live done waiting blocked').split(' '));

/** Words of a subject that identify it: 4+ letters, or any with a digit. */
export function subjectWords(subject, track = '') {
  const trackWords = new Set(_norm(track).split(/[^a-z0-9]+/));
  const words = new Set();
  for (const w of _norm(subject).split(/[^a-z0-9]+/)) {
    if (!w || trackWords.has(w) || _STOP.has(w)) continue;
    if (w.length >= 4 || /\d/.test(w)) words.add(w);
  }
  return [...words];
}

/**
 * True when a reply (already _norm'ed) repeats the report's subject: at
 * least two of its identifying words and at least half of them. A
 * subject with fewer than two such words never counts; the notice is
 * then only dropped on a cut or disconnect.
 */
export function saidSubject(said, item) {
  const words = subjectWords(item.subject, item.track);
  if (words.length < 2) return false;
  const saidWords = new Set(said.split(/[^a-z0-9]+/));
  const hits = words.filter(w => saidWords.has(w)).length;
  return hits >= 2 && hits / words.length >= 0.5;
}
