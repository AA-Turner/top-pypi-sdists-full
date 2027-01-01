// @scry.entry
// id: code.voice-call-report~cfeb33e8
// kind: code
// status: active
// weight: 0.6
// tags: ["topic:voice", "voice", "topic:multi-pane", "multi-pane",
//        "topic:call-state", "call-state", "scope:dashboard", "dashboard",
//        "weblab", "voice-multi-pane", "calling-pane"]
// summary: >
//   The calling pane's reporter for weblab voice-multi-pane (design
//   design.overseer-multi-pane-call-sync~383d0d27, section 5.1, unit M3).
//   createCallReporter({read, sessionId, enabled}) sends what the pill
//   shows to POST /voice/session/state: note() is called after every
//   engine change and sends at once when the last send is older than
//   MIN_GAP_MS, else once more on the trailing edge (so a flip is never
//   lost and the rate stays at two a second); beat() is called with each
//   heartbeat and sends even an unchanged state, which restores the
//   server's copy within one heartbeat after a dashboard restart. Reports
//   that equal the last one acknowledged are skipped by note(). Nothing is
//   sent unless enabled() (weblab T1) and a session id exists. Also: call
//   state reporter, calling pane report, state heartbeat, rate limit two
//   per second, leading and trailing edge, voice-multi-pane client.
// rationale: >
//   A mirror pane can only show the call's state if the pane that owns the
//   call says it. The engine changes state many times a second (rows,
//   speaking), so the reporter compares and rate-limits instead of posting
//   on every change, and the heartbeat resend makes the server's in-memory
//   copy self-healing.
// applies: >
//   changing what the calling pane reports, tuning the report rate,
//   debugging a mirror pane whose pill does not follow the call
// seeded_questions:
//   - "How often does the calling pane report its state?"
//   - "Who sends POST /voice/session/state?"
// @scry.entry.end
/**
 * The calling pane's call-state reporter (weblab voice-multi-pane).
 * The engine (voice-session.js) builds the report; this file decides when
 * to send it.
 */

/** A change is sent at once if the last send was this long ago, else the
 *  latest state goes out when the gap is over: two a second at most. */
export const MIN_GAP_MS = 500;
/** One report waits this long for an answer. */
export const TIMEOUT_MS = 6000;

/**
 * @param {object} o
 * @param {() => object|null} o.read     the report to send now, or null
 * @param {() => string|null} o.sessionId the server's id for this call
 * @param {() => boolean} o.enabled      weblab voice-multi-pane is T1
 * @param {typeof fetch} [o.fetchFn]
 * @param {() => number} [o.now]
 * @param {(fn: Function, ms: number) => any} [o.setTimer]
 * @param {(t: any) => void} [o.clearTimer]
 */
export function createCallReporter(o) {
  const fetchFn = o.fetchFn || ((...a) => fetch(...a));
  const now = o.now || (() => Date.now());
  const setTimer = o.setTimer || ((fn, ms) => setTimeout(fn, ms));
  const clearTimer = o.clearTimer || ((t) => clearTimeout(t));
  let lastKey = '';       // the report last sent and answered ok
  let sentAt = -Infinity;  // when a send last started
  let timer = null;
  let flying = false;

  function cancelTimer() {
    if (timer !== null) { clearTimer(timer); timer = null; }
  }

  async function send(force) {
    const id = o.sessionId();
    if (!o.enabled() || !id) return false;
    const rep = o.read();
    if (!rep) return false;
    const key = JSON.stringify(rep);
    if (!force && key === lastKey) return false;
    if (flying && !force) return false;
    flying = true;
    sentAt = now();
    const abort = typeof AbortController === 'function' ? new AbortController() : null;
    const guard = abort ? setTimer(() => abort.abort(), TIMEOUT_MS) : null;
    let ok = false;
    try {
      const r = await fetchFn('/voice/session/state', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: abort ? abort.signal : undefined,
        body: JSON.stringify({ session_id: id, ...rep }),
      });
      ok = !!(r && r.ok);
      if (ok) lastKey = key;
      return ok;
    } catch (_) {
      return false;          // the heartbeat tries again
    } finally {
      if (guard !== null) clearTimer(guard);
      flying = false;
      // A change that arrived while this one was in flight. A failed
      // send waits for the next heartbeat instead of retrying at once.
      if (ok && o.sessionId() === id) note();
    }
  }

  /** The engine changed: send now, or when the gap is over. */
  function note() {
    if (!o.enabled() || !o.sessionId()) return;
    const rep = o.read();
    if (!rep || JSON.stringify(rep) === lastKey) { cancelTimer(); return; }
    if (timer !== null) return;                       // a trailing send is set
    const wait = MIN_GAP_MS - (now() - sentAt);
    if (wait <= 0 && !flying) { send(false); return; }
    timer = setTimer(() => { timer = null; send(false); }, Math.max(wait, 50));
  }

  /** A heartbeat: send even an unchanged state. */
  function beat() {
    cancelTimer();
    return send(true);
  }

  /** The call ended or a new one begins: forget what was sent. */
  function reset() {
    cancelTimer();
    lastKey = '';
    sentAt = -Infinity;
  }

  return { note, beat, reset };
}
