/**
 * voice-jobs.js — job polling loop
 *
 * Exports:
 *   startPoll(jobId, onDone)  — start polling for a job (no-op if already
 *                               polling it; reattach calls this freely)
 *   isPolling(jobId)          — true while polling jobId
 *   describeResult(status, result) — page/Overseer words for a final job
 *
 * onDone(finalStatus: string, result: string) is called when the job
 * reaches any terminal state: 'done', 'error', 'timeout', 'turn_limit',
 * 'cancelled'. For timeout / turn_limit / error, result is the
 * describeResult() text.
 * Every terminal state calls onDone — the caller is responsible for
 * updating its own ledger.
 *
 * Part of the voice engine (design.reflect-dashboard-react-migration
 * 8.3): no DOM access. What a poll shows goes to the `sink` the engine
 * passes to startPoll, never to a view module:
 *   sink.job(jobId, text, status, elapsed, more) — add or update the job
 *                                            chip; for a running job `more`
 *                                            is {steps, update}: the fork's
 *                                            tool calls so far and its latest
 *                                            update {n, at, text, done, found}
 *                                            or null (the server's
 *                                            progress_latest)
 *   sink.clear(jobId)                      — drop that job's chip
 *   sink.row(role, text)                   — a transcript row
 * Per-job clear(jobId) is used so finishing one job never hides the
 * chips of still-running jobs.
 */

const _NO_SINK = { job() {}, clear() {}, row() {} };

// The page polls until the server reports a terminal state. There is no
// client-side cap: the server stops a job after 90 minutes and reports
// status 'timeout' (voice_page._JOB_MAX_S).
const POLL_INTERVAL_MS = 1000;
// Poll errors back off (2 s, 4 s, ... up to 30 s) and never end the job.
const ERROR_BACKOFF_MAX_MS = 30000;

// Active polls: jobId -> timerId
const _polls = new Map();

/** Final job statuses (server voice_page._TERMINAL). */
export const TERMINAL = ['done', 'error', 'cancelled', 'timeout', 'turn_limit'];

/**
 * The words the page shows and the Overseer hears for a finished job.
 * 'turn_limit': the fork hit the control session's max_turns, so the
 * work is unfinished and is never reported as done.
 */
export function describeResult(status, result) {
  const text = (result || '').trim();
  if (status === 'timeout') {
    return 'reflect ran for 90 minutes and was stopped.' +
      (text ? ' Partial reply: ' + text : '');
  }
  if (status === 'turn_limit') {
    return 'reflect stopped at the turn limit before it finished.' +
      (text ? ' Partial reply: ' + text : '');
  }
  if (status === 'error') return text || 'reflect returned an error.';
  if (status === 'cancelled') return '';
  return text || '(no reply)';
}

/** True while this page is polling jobId. */
export function isPolling(jobId) {
  return _polls.has(jobId);
}

/**
 * Start polling GET /voice/job/{jobId}.
 * Updates the job item every tick.
 * Calls onDone(finalStatus, result) when the job reaches any terminal state.
 */
export function startPoll(jobId, onDone, sink = {}) {
  if (_polls.has(jobId)) return;
  const out = { ..._NO_SINK, ...sink };
  let errorStreak = 0;

  function tick() {
    if (!_polls.has(jobId)) return;  // cancelled externally

    fetch(`/voice/job/${encodeURIComponent(jobId)}`)
      .then(r => r.json())
      .then(data => {
        if (!_polls.has(jobId)) return;
        errorStreak = 0;

        const { status, result, elapsed_s, text } = data;
        const shortText = (text || '').slice(0, 60);

        if (status === 'running') {
          out.job(jobId, shortText, 'running', elapsed_s, {
            steps: data.steps || 0,
            update: data.progress_latest || null,
            // Haiku's title of the ask; "" until it has written one.
            title: data.title || '',
          });
          _polls.set(jobId, setTimeout(tick, POLL_INTERVAL_MS));
        } else if (status === 'done') {
          _stopPoll(jobId);
          out.job(jobId, shortText, 'done');
          out.row('reflect', result || '(no reply)');
          // Remove only this job's item after 3 s
          setTimeout(() => out.clear(jobId), 3000);
          // Always call onDone, even when result is empty string
          onDone('done', result != null ? result : '');
        } else if (status === 'cancelled') {
          _stopPoll(jobId);
          out.clear(jobId);
          onDone('cancelled', '');
        } else if (status === 'timeout') {
          onDone('timeout', _endWithMessage(jobId, status, result, out));
        } else if (status === 'turn_limit') {
          // The fork hit max_turns: unfinished work, never "done".
          onDone('turn_limit', _endWithMessage(jobId, status, result, out));
        } else if (status === 'error') {
          onDone('error', _endWithMessage(jobId, status, result, out));
        }
      })
      .catch(err => {
        console.warn('voice-jobs: poll error', err);
        if (!_polls.has(jobId)) return;
        errorStreak++;
        const delay = Math.min(
          POLL_INTERVAL_MS * 2 ** errorStreak, ERROR_BACKOFF_MAX_MS);
        _polls.set(jobId, setTimeout(tick, delay));
      });
  }

  _polls.set(jobId, setTimeout(tick, POLL_INTERVAL_MS));
}

/** Stop polling, drop the row, show the result; returns the text. */
function _endWithMessage(jobId, status, result, out) {
  _stopPoll(jobId);
  out.clear(jobId);
  const msg = describeResult(status, result);
  out.row('reflect', msg);
  return msg;
}

/** Stop the poll timer for a job. */
function _stopPoll(jobId) {
  const tid = _polls.get(jobId);
  if (tid != null) clearTimeout(tid);
  _polls.delete(jobId);
}
