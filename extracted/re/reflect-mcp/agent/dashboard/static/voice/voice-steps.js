/* @scry.entry
id: code.voice-steps-client~bbcb0e76
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:overseer-chat", "overseer-chat", "topic:tool-steps", "tool-steps", "scope:dashboard", "dashboard"]
summary: >
  The page side of the Overseer's tool steps (question 1044): collects the
  tool calls behind a reply and adds one "steps" row under it. A page tool
  is noted by toolsWithSteps; a server tool by its provider event, with its
  arguments and outcome read from GET /voice/steps/pending. The row is
  posted to the display record, so a reload and other panes draw it. Also:
  steps row, N steps, collector, pending steps, server tool step, client
  tool step, failed step.
rationale: >
  A reply comes after its tool calls, and a server tool reaches the page as
  a name only, so something has to hold the calls until the reply is drawn
  and fill in what the server knows.
applies: >
  changing when the steps line appears in the Overseer chat, debugging a
  step with no arguments or a steps line under the wrong reply
seeded_questions:
  - "How do Overseer tool steps get into the chat?"
  - "Why is a steps line in the wrong place?"
@scry.entry.end */
// The Overseer's tool steps in the chat. See voice_steps.py.

export const STEPS_ROLE = 'steps';
/** With no reply to wait for, the steps are drawn after this long. */
export const STEPS_WAIT_MS = 12000;
/** The most steps one row holds. */
const MAX_STEPS = 40;
const DETAIL_TIMEOUT_MS = 5000;

/** Why a page tool's answer says it failed, "" when it does not. */
export function failureOf(value) {
  if (!value || typeof value !== 'object') return '';
  const refused = value.added === false && !value.ask_first;
  if (!value.error && value.ok !== false && !refused) return '';
  const said = [value.reason, value.text, value.error, value.error && value.error.message]
    .find((s) => typeof s === 'string' && s.trim());
  return said || 'refused';
}

const thrown = (err) => String((err && err.message) || err || 'failed');

/** Wrap the page's tools so each call is noted: note(name, args, error). */
export function toolsWithSteps(tools, note) {
  const out = {};
  const safe = (...a) => { try { note(...a); } catch (_) { /* never break a tool */ } };
  for (const [name, fn] of Object.entries(tools || {})) {
    out[name] = (params) => {
      let res;
      try {
        res = fn(params);
      } catch (err) {
        safe(name, params, thrown(err));
        throw err;
      }
      if (res && typeof res.then === 'function') {
        return res.then(
          (v) => { safe(name, params, failureOf(v)); return v; },
          (err) => { safe(name, params, thrown(err)); throw err; });
      }
      safe(name, params, failureOf(res));
      return res;
    };
  }
  return out;
}

/** GET /voice/steps/pending: the server's record of this session's tool calls. */
export async function pendingSteps(sessionId, fetchFn = fetch) {
  if (!sessionId) return [];
  try {
    const signal = typeof AbortSignal !== 'undefined' && AbortSignal.timeout
      ? AbortSignal.timeout(DETAIL_TIMEOUT_MS) : undefined;
    const r = await fetchFn('/voice/steps/pending?session=' + encodeURIComponent(sessionId),
      { cache: 'no-store', ...(signal ? { signal } : {}) });
    if (!r.ok) return [];
    const data = await r.json();
    return Array.isArray(data && data.steps) ? data.steps.filter((s) => s && typeof s.name === 'string') : [];
  } catch (_) {
    return [];
  }
}

/** The steps a record row holds; [] when it is not readable. */
export function parseSteps(text) {
  try {
    const list = JSON.parse(text);
    return Array.isArray(list) ? list.filter((s) => s && typeof s.name === 'string') : [];
  } catch (_) {
    return [];
  }
}

const shown = (step) => {
  const out = { name: step.name, args: step.args || {}, ok: step.ok !== false };
  if (step.error) out.error = step.error;
  return out;
};

/**
 * addRow(entry) -> seq and replaceRow(seq, entry) draw the row;
 * record(steps, atMs) keeps it for reloads and other panes; details()
 * answers the server's steps not yet handed over.
 */
export function createStepCollector({
  addRow, replaceRow, record, details,
  now = () => Date.now(),
  setTimer = (fn, ms) => setTimeout(fn, ms), clearTimer = (id) => clearTimeout(id),
  waitMs = STEPS_WAIT_MS,
}) {
  let pending = [];
  let timer = null;
  let lastAt = 0;
  // Server steps still without their arguments, and records that came
  // before their event.
  let waiting = [];
  let early = [];
  let asking = [];
  // Rows drawn, so a late detail can redraw its row.
  const rows = new Map(); // step -> {seq, at, list}

  const entryOf = (list, at) => ({
    kind: 'row', role: STEPS_ROLE, text: '', at: new Date(at).toISOString(), steps: list.map(shown),
  });

  function push(step) {
    pending.push(step);
    if (pending.length > MAX_STEPS) pending.shift();
    lastAt = now();
    if (timer === null) timer = setTimer(() => flush(), waitMs);
  }

  function fill(step, found) {
    step.args = found.args || {};
    if (found.ok === false) step.ok = false;
    if (found.error) step.error = found.error;
    const row = rows.get(step);
    if (row) replaceRow(row.seq, { ...entryOf(row.list, row.at), seq: row.seq });
  }

  function take(list) {
    for (const found of list) {
      const i = waiting.findIndex((s) => s.name === found.name);
      if (i < 0) early.push(found);
      else fill(waiting.splice(i, 1)[0], found);
    }
  }

  /** Draw what is waiting. `replied` is true when the reply was just drawn. */
  function flush(replied = false) {
    if (timer !== null) { clearTimer(timer); timer = null; }
    if (!pending.length) return;
    const list = pending;
    pending = [];
    // With no reply, the row stands where the last call was made.
    const at = replied ? now() : lastAt;
    const seq = addRow(entryOf(list, at));
    const row = { seq, at, list };
    for (const s of list) rows.set(s, row);
    Promise.all(asking).then(() => {
      for (const s of list) rows.delete(s);
      record(list.map(shown), at);
    }).catch(() => {});
  }

  return {
    flush,
    /** A page tool was run. */
    add(name, args, error = '') {
      push({ name, args: args && typeof args === 'object' ? args : {}, ok: !error, ...(error ? { error } : {}) });
    },
    /** The provider says a server tool answered. */
    server(name, isError) {
      const step = { name, args: {}, ok: !isError };
      push(step);
      const i = early.findIndex((f) => f.name === name);
      if (i >= 0) { fill(step, early.splice(i, 1)[0]); return; }
      waiting.push(step);
      const asked = Promise.resolve().then(details).then(take).catch(() => {});
      asking = [...asking, asked];
      asked.then(() => { asking = asking.filter((p) => p !== asked); });
    },
    /** The call is over: draw what is waiting and forget the rest. */
    reset() {
      flush();
      waiting = [];
      early = [];
    },
  };
}
