/**
 * @scry.entry
 * id: code.voice-question-push-js~69a6e1e3
 * kind: code
 * status: active
 * weight: 0.7
 * tags: ["topic:voice", "voice", "topic:overseer", "overseer",
 *        "topic:question-registry", "question-registry", "long-poll",
 *        "scope:dashboard", "dashboard"]
 * summary: >
 *   The page side of the settled-question notes. While a call is live it
 *   holds GET /voice/questions/settled and gives each note to the call as a
 *   contextual update (send_context), which starts no turn and no speech.
 *   The same answer recorded twice in one call is sent once. A failed
 *   request is retried with a growing wait; a 404 (the server has not been
 *   restarted since the route landed) waits a minute. Also: startQuestionPush,
 *   stopQuestionPush, QUESTION SETTLED, question answered during a call.
 * rationale: >
 *   Without the note the Overseer reads a question out as open after it was
 *   answered somewhere else.
 * applies: >
 *   changing how a live call hears of an answered question, debugging a
 *   repeated or missing QUESTION SETTLED note
 * seeded_questions:
 *   - "How does the voice page push an answered question to the Overseer?"
 *   - "voice-question-push long poll"
 * depends_on: ["code.voice-question-push~c8fe8b38"]
 * @scry.entry.end
 */

const REQUEST_TIMEOUT_MS = 35000;   // the server holds a request for 20 s
const RETRY_MS = 2000;
const RETRY_MAX_MS = 30000;
const NO_ROUTE_MS = 60000;

let _run = null;    // {stopped, ctl, timer, wake}

/**
 * Start watching for questions that close. Stops a watch already running.
 *
 * @param {function(string): void} deliver  receives one note per closed
 *                                          question; bind to send_context
 */
export function startQuestionPush(deliver, fetchFn = (...a) => fetch(...a)) {
  stopQuestionPush();
  const run = { stopped: false, ctl: null, timer: null, wake: null };
  _run = run;
  _loop(run, deliver, fetchFn);
}

/** Stop the watch and abandon the request in flight. */
export function stopQuestionPush() {
  const run = _run;
  _run = null;
  if (!run) return;
  run.stopped = true;
  if (run.ctl) run.ctl.abort();
  clearTimeout(run.timer);
  if (run.wake) run.wake();
}

function _sleep(run, ms) {
  return new Promise(resolve => {
    run.wake = resolve;
    run.timer = setTimeout(resolve, ms);
  });
}

async function _loop(run, deliver, fetchFn) {
  const sent = new Map();   // question number -> the key last sent
  let cursor = null;
  let retry = RETRY_MS;
  while (!run.stopped) {
    run.ctl = new AbortController();
    const timeout = setTimeout(() => run.ctl.abort(), REQUEST_TIMEOUT_MS);
    let wait = 0;
    try {
      const q = cursor === null ? '' : '?after=' + cursor;
      const r = await fetchFn('/voice/questions/settled' + q,
                              { signal: run.ctl.signal });
      if (!r.ok) {
        wait = r.status === 404 ? NO_ROUTE_MS : retry;
        retry = Math.min(retry * 2, RETRY_MAX_MS);
      } else {
        const data = await r.json();
        if (run.stopped) return;
        if (typeof data.cursor !== 'number') throw new Error('no cursor');
        cursor = data.cursor;
        retry = RETRY_MS;
        for (const m of data.messages || []) {
          if (sent.get(m.n) === m.key) continue;
          sent.set(m.n, m.key);
          try {
            deliver(m.text);
          } catch (err) {
            console.warn('[voice] question note not sent', err);
          }
        }
      }
    } catch (err) {
      if (run.stopped) return;
      console.warn('[voice] question watch failed', err);
      wait = retry;
      retry = Math.min(retry * 2, RETRY_MAX_MS);
    } finally {
      clearTimeout(timeout);
    }
    if (wait && !run.stopped) await _sleep(run, wait);
  }
}
