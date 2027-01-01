/**
 * voice-bar.js — voice bar UI: state pill + job stack
 *
 * Exports:
 *   setState(s)                          — update state pill
 *   setJob(jobId, text, status, elapsed, addenda) — add or update a job
 *                                          item; addenda is the number of
 *                                          addenda made to that ask
 *   clearJob(jobId?)                     — remove a job item (or all if no arg)
 *   renderJobs(jobs)                     — show exactly the engine's jobs
 *                                          (one per ask; each may carry
 *                                          an addenda count)
 *   hasRunningJobs()                     — true if any job is running
 *   setMicActive(bool)                   — toggle mic button appearance
 *   setMutedUi(bool) / isMutedUi()       — Mute buttons + "Muted" pill
 *   setLive(bool)                        — html.voice-live + 'voice-live' event
 *
 * States: 'off' | 'listening' | 'interrupted' | 'speaking'
 *         (+ 'muted', shown over call states while the mic is muted)
 *
 * Job stack behaviour:
 *   - Up to MAX_VISIBLE items shown; extras appear as "+N more" text.
 *   - Each item has its own row: request text + elapsed + status icon.
 *   - A job running STILL_WORKING_S or longer shows a clock icon and
 *     "still working, N min" in its row (waiting cue).
 *   - Unicode symbols forbidden as icons (lesson.no-emoji-icons-
 *     lucide-or-svg~d48e1495). Done icon is an inline SVG check path.
 */

const pill       = document.getElementById('state-pill');
const stateLabel = document.getElementById('state-label');
const jobStack   = document.getElementById('job-stack');
const micBtn     = document.getElementById('mic-btn');

/** Max job items shown fully before collapsing to "+N more". */
const MAX_VISIBLE = 3;

const STATE_LABELS = {
  off:          'Voice off',
  connecting:   'Connecting…',
  listening:    'Listening',
  interrupted:  'You interrupted',
  speaking:     'Speaking',
  busy:         'Voice busy',
  muted:        'Muted',
};

/** The pill while a start is under way, by what the start waits for
 *  (the engine's connectPhase). */
const CONNECT_LABELS = {
  token:   'Starting…',
  waiting: 'Ending the other call…',
  mic:     'Allow the microphone…',
  rtc:     'Connecting…',
};

/** True for the first seconds of a start: a tap on the mic does nothing
 *  (voice-main.js), so the mic is not named "Cancel" yet. */
let _startGuard = false;

/** Mic muted (setMutedUi): the pill reads "Muted" over call states. */
let _muted = false;
/** The last state set, shown again on unmute. */
let _lastState = 'off';
/** States the pill shows even while muted. */
const MUTE_KEEPS = new Set(['off', 'connecting', 'busy']);

/** Lucide-style check SVG (stroke, no fill, no emoji). */
const CHECK_SVG =
  '<svg width="10" height="10" viewBox="0 0 24 24" fill="none" ' +
  'stroke="currentColor" stroke-width="2.5" stroke-linecap="round" ' +
  'stroke-linejoin="round" aria-hidden="true">' +
  '<polyline points="20 6 9 17 4 12"/></svg>';

/**
 * A running job older than this shows "still working" in its row, so a
 * long job does not look stuck. Seconds.
 */
const STILL_WORKING_S = 180;

/** Lucide "clock" icon (stroke SVG, no emoji). */
const CLOCK_SVG =
  '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" ' +
  'stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
  'stroke-linejoin="round" aria-hidden="true">' +
  '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>';

/** "still working, 4 min" — the waiting cue text for a long job. */
export function stillWorkingLabel(elapsedS) {
  const min = Math.floor(elapsedS / 60);
  return 'still working, ' + min + ' min';
}

/**
 * Per-job state map.
 * Values: {text, status, elapsed}
 */
const _jobs = new Map();

/** Update the state pill. phase: the engine's connectPhase, which
 *  picks the text while a start is under way. */
export function setState(s, phase) {
  _lastState = s;
  const shown = (_muted && !MUTE_KEEPS.has(s)) ? 'muted' : s;
  pill.dataset.s = shown;
  stateLabel.textContent = (shown === 'connecting' && CONNECT_LABELS[phase])
    || STATE_LABELS[shown] || shown;
  _nameMic();
}

/** While a start is under way a tap on the mic cancels it, once the
 *  start guard is over (voice-main.js). */
function _nameMic() {
  const micLabel = _lastState !== 'connecting' ? 'Toggle voice session'
    : _startGuard ? 'Starting voice session' : 'Cancel voice session start';
  micBtn.setAttribute('aria-label', micLabel);
  micBtn.setAttribute('title', micLabel);
}

/** The start guard began or ended (voice-main.js). */
export function setStartGuard(on) {
  _startGuard = !!on;
  _nameMic();
}

/** Returns true if at least one job has status 'running'. */
export function hasRunningJobs() {
  for (const job of _jobs.values()) {
    if (job.status === 'running') return true;
  }
  return false;
}

/**
 * Add or update a job item in the stack.
 * @param {string} jobId
 * @param {string} text   — request text (truncated for display)
 * @param {'running'|'done'|'error'|'timeout'|'cancelled'} status
 * @param {number} [elapsed]  — elapsed seconds (for running state)
 */
export function setJob(jobId, text, status, elapsed, addenda) {
  _jobs.set(jobId, { text, title: '', status, elapsed: elapsed ?? null, addenda: addenda || 0 });
  _renderStack();
}

/**
 * Remove a job item from the stack.
 * @param {string} [jobId]  — omit to remove all items
 */
export function clearJob(jobId) {
  if (jobId == null) {
    _jobs.clear();
  } else {
    _jobs.delete(jobId);
  }
  _renderStack();
}

/**
 * Show exactly these jobs (the engine snapshot's `jobs`, in order).
 * @param {Array<{id, text, status, elapsed}>} jobs
 */
export function renderJobs(jobs) {
  _jobs.clear();
  for (const j of jobs) {
    _jobs.set(j.id, {
      text: j.text, title: j.title || '', status: j.status, elapsed: j.elapsed ?? null,
      addenda: j.addenda || 0,
    });
  }
  _renderStack();
}

/** Re-render the full job stack from _jobs. */
function _renderStack() {
  if (!jobStack) return;
  jobStack.innerHTML = '';

  const entries = Array.from(_jobs.entries());
  if (entries.length === 0) {
    jobStack.style.display = 'none';
    return;
  }

  jobStack.style.display = 'flex';
  const visible  = entries.slice(0, MAX_VISIBLE);
  const overflow = entries.length - MAX_VISIBLE;

  for (const [jobId, job] of visible) {
    const item = document.createElement('span');
    item.className = 'job-chip ' + _chipClass(job.status);
    item.dataset.jobId = jobId;

    // Haiku's title of the ask when it has one, else the first line of
    // what was said. The tooltip below keeps the full words.
    const label = job.title || job.text;
    const shortText =
      label.length > 40 ? label.slice(0, 39) + '…' : label;

    if (job.status === 'running' &&
        typeof job.elapsed === 'number' && job.elapsed >= STILL_WORKING_S) {
      item.classList.add('still-working');
      item.innerHTML =
        '<span class="job-chip-text">' + _esc(shortText) + '</span>' +
        '<span class="job-chip-cue">' +
        '<span class="job-chip-icon">' + CLOCK_SVG + '</span>' +
        '<span class="job-chip-cue-text">' +
        _esc(stillWorkingLabel(job.elapsed)) + '</span></span>';
    } else if (job.status === 'running') {
      const secs =
        typeof job.elapsed === 'number' ? ' ' + job.elapsed + 's' : '';
      if (job.addenda > 0) {
        // In a span, so a long request is cut and the count stays visible.
        item.innerHTML =
          '<span class="job-chip-text">' + _esc(shortText + secs) + '</span>';
      } else {
        item.textContent = shortText + secs;
      }
    } else if (job.status === 'done') {
      item.innerHTML =
        '<span class="job-chip-text">' + _esc(shortText) + '</span>' +
        '<span class="job-chip-icon">' + CHECK_SVG + '</span>';
    } else {
      /* error / timeout / cancelled */
      item.textContent = shortText;
    }

    // One chip per ask: its addenda are a count on the chip, not chips
    // of their own (FR33).
    if (job.addenda > 0) {
      const add = document.createElement('span');
      add.className = 'job-chip-add';
      add.textContent = '+' + job.addenda + ' added';
      item.appendChild(add);
    }
    item.title = job.addenda > 0
      ? job.text + ' (' + job.addenda +
        (job.addenda === 1 ? ' addendum)' : ' addenda)')
      : job.text;
    jobStack.appendChild(item);
  }

  if (overflow > 0) {
    const more = document.createElement('span');
    more.className = 'job-chip job-chip-overflow';
    more.textContent = '+' + overflow + ' more';
    jobStack.appendChild(more);
  }
}

/** Map a job status to a CSS modifier class. */
function _chipClass(status) {
  if (status === 'running')   return 'running';
  if (status === 'done')      return 'done';
  return 'cancelled';  /* error / timeout / cancelled */
}

/** HTML-escape a string for safe innerHTML use. */
function _esc(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/** Toggle mic button active state. */
export function setMicActive(active) {
  micBtn.dataset.active = active ? 'true' : 'false';
}

/**
 * Show the mic as muted or not: the Mute button's pressed state and label,
 * and the pill reads "Muted" until unmuted. The voice page bar and the
 * shell dock are the same element, so there is one mute state.
 */
export function setMutedUi(muted) {
  _muted = !!muted;
  document.querySelectorAll('.vb-mute').forEach((b) => {
    b.setAttribute('aria-pressed', _muted ? 'true' : 'false');
    const label = _muted ? 'Unmute microphone' : 'Mute microphone';
    b.setAttribute('aria-label', label);
    b.setAttribute('title', label);
  });
  setState(_lastState);
}

/** True while the mic is muted. */
export function isMutedUi() {
  return _muted;
}

/**
 * Mark the session live (call connected) or not: html.voice-live, and a
 * 'voice-live' event on document ({detail: {live}}) for the voice shell.
 * Ending the session also clears the mute.
 */
export function setLive(live) {
  const on = !!live;
  if (!on && _muted) setMutedUi(false);
  const root = document.documentElement;
  if (root.classList.contains('voice-live') === on) return;
  root.classList.toggle('voice-live', on);
  document.dispatchEvent(new CustomEvent('voice-live', { detail: { live: on } }));
}
