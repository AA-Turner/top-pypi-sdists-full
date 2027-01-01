/**
 * voice-feed.js — Landed-reports feed for the /voice page.
 *
 * Polls GET /voice/feed every 20 s and delivers each batch as a
 * context note to the live voice call (the connection's send_context).
 *
 * Does NOT touch the DOM or the voice provider. Callers supply two
 * callbacks via startFeed(deliver, onItems, onJobs):
 *
 *   deliver(text)   — called with the note text; bind to send_context
 *   onItems(items, meta) — called with the new items (oldest first) once per
 *                     poll that returned any; meta = { isSeed, windowHours,
 *                     earlierCount }. For cue rendering (voice-landed.js).
 *
 * Implements design.overseer-wake-monitoring~c7cb7964 — D5, D6.
 *
 * Exports:
 *   startFeed(deliver, onItems, onJobs, onTrackUpdates) — begin polling;
 *                                fires seed request immediately. onJobs(jobs)
 *                                (optional) gets the response's `jobs`:
 *                                finished reflect jobs not yet delivered
 *                                (late delivery). onTrackUpdates(updates)
 *                                (optional) gets `track_updates`: lines
 *                                tracks posted on asks (reflect ask update)
 *                                that the Overseer has not said yet.
 *   stopFeed()                   — cancel timer and reset all state
 *   formatReportsNote(items, opts) — pure formatter; also exported for tests
 *   formatLocalTime(isoAt)       — local time used by notes and the cue
 *   activityTool(name, params)   — the list_activity, read and mark_read
 *                                client tools: POST /voice/activity/<name>,
 *                                for a call whose tools run in the page
 */

const POLL_INTERVAL_MS = 20_000;

// D6: context budget rules
const FULL_DETAIL_LIMIT = 40;   // items 0–39 get subject + summary
const ITEMS_PER_NOTE = 8;       // per-note cap; overflow becomes a tail line

let _deliver = null;
let _onItems = null;
let _onJobs = null;
let _onTrackUpdates = null;
let _onAlarms = null;
let _cursor = null;
let _isSeed = true;
let _deliveredIds = new Set();
let _totalDelivered = 0;
let _timerId = null;
// Bumped by stopFeed(); a poll whose response arrives after the feed
// stopped or restarted is discarded.
let _generation = 0;

// ---------------------------------------------------------------------------
// Formatting helpers
// ---------------------------------------------------------------------------

/** Format a local time string from an ISO-8601 UTC string. */
export function formatLocalTime(isoAt) {
  try {
    const d = new Date(isoAt);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch (_) {
    return isoAt || '';
  }
}

/**
 * Format a single item line.
 *
 * Full detail (index < FULL_DETAIL_LIMIT): time | track | kind | subject | summary
 * Headline only (index >= FULL_DETAIL_LIMIT): time | track | kind | subject
 */
function _formatItem(item, includeDetail) {
  const time = formatLocalTime(item.at);
  const kindStr = item.needs_originator
    ? `${item.kind}, needs the originator`
    : item.kind;
  const base = `- ${time} | ${item.track} | ${kindStr} | ${item.subject}`;
  if (includeDetail && item.summary) {
    return `${base} | ${item.summary}`;
  }
  return base;
}

/**
 * Build the full note text for a batch of items (D6).
 *
 * @param {Array}   items               - feed items, oldest first
 * @param {Object}  opts
 * @param {boolean} opts.isSeed         - true for the opening seed note
 * @param {number}  opts.totalDelivered - items delivered before this batch
 * @param {number}  opts.windowHours    - seed window size (seed only)
 * @param {number}  opts.earlierCount   - items in window not shown (seed only)
 * @returns {string} note text for send_context
 */
export function formatReportsNote(items, opts = {}) {
  const {
    isSeed = false,
    totalDelivered = 0,
    windowHours = 6,
    earlierCount = 0,
  } = opts;

  const header =
    '[SUBSTRATE REPORTS] Background only. Do not speak about this unless ' +
    'the originator asks.';

  let intro;
  if (isSeed) {
    if (items.length === 0) {
      intro = `Session start. No reports in the last ${windowHours} hours.`;
    } else {
      const extraNote = earlierCount > 0
        ? ` (${items.length} shown, ${earlierCount} earlier not shown)`
        : '';
      intro = `Session start. Reports from the last ${windowHours} hours${extraNote}:`;
    }
  } else {
    const count = items.length;
    intro = `${count} new report${count !== 1 ? 's' : ''}:`;
  }

  if (items.length === 0) {
    return `${header}\n${intro}`;
  }

  // Split into shown rows (up to ITEMS_PER_NOTE) and overflow
  const shown = items.slice(0, ITEMS_PER_NOTE);
  const overflow = items.slice(ITEMS_PER_NOTE);

  const lines = shown.map((item, i) => {
    const detailIndex = totalDelivered + i;
    const includeDetail = detailIndex < FULL_DETAIL_LIMIT;
    return _formatItem(item, includeDetail);
  });

  if (overflow.length > 0) {
    // Group overflow by track for a compact tail line
    /** @type {Map<string, number>} */
    const byTrack = new Map();
    overflow.forEach(item => {
      byTrack.set(item.track, (byTrack.get(item.track) || 0) + 1);
    });
    const summary = Array.from(byTrack.entries())
      .map(([t, n]) => `${t} (${n})`)
      .join(', ');
    lines.push(`- plus ${overflow.length} earlier: ${summary}`);
  }

  return `${header}\n${intro}\n${lines.join('\n')}`;
}

// ---------------------------------------------------------------------------
// list_activity, read and mark_read client tools
// ---------------------------------------------------------------------------

// read may search the project for a marker, which takes a few seconds.
const ACTIVITY_TIMEOUT_MS = 15000;

/**
 * list_activity, read or mark_read as a client tool, for a call whose
 * tools run in the page. It asks the server (POST /voice/activity/<name>
 * with the tool's arguments), which answers what the server tool
 * answers. Never throws: a failure comes back as {error}, so the
 * Overseer can say the tool did not answer.
 */
export async function activityTool(name, params = {}, fetchFn = fetch) {
  return _postTool('/voice/activity/' + name, name, params, fetchFn);
}

/**
 * dashboard_help as a client tool, for a call whose tools run in the
 * page (Gemini Live, or no server tools): POST /voice/help answers the
 * same {guide} as the server tool. Arguments are ignored.
 */
export async function dashboardHelpTool(fetchFn = fetch) {
  return _postTool('/voice/help', 'dashboard_help', {}, fetchFn);
}

/**
 * scry_sql as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/scry answers what the
 * server tool answers. Only a call of a user on weblab voice-scry-sql
 * T1 is offered the tool; the server refuses anyone else.
 */
export async function scrySqlTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/scry', 'scry_sql', { query: (params || {}).query }, fetchFn);
}

/**
 * query as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/query answers what the
 * server tool answers (up to about 8 seconds). Only a call of a user on
 * weblab voice-scry-sql T2 is offered the tool; the server refuses
 * anyone else.
 */
export async function queryTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/query', 'query', { question: (params || {}).question }, fetchFn);
}

/**
 * find_document as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/find answers what the
 * server tool answers. Only a call of a user on weblab
 * voice-page-actions T1 is offered the tool; the server refuses anyone
 * else.
 */
export async function findDocumentTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/find', 'find_document', { words: (params || {}).words }, fetchFn);
}

/**
 * post_link as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/post-link writes the
 * links row to the record and answers with `row_text`, the row this page
 * draws itself. `drawRow(text)` draws it; the field is removed from the
 * answer, so the Overseer never sees a link to say.
 */
export async function postLinkTool(params = {}, drawRow = null, page = '', fetchFn = fetch) {
  const out = await _postTool('/voice/post-link', 'post_link',
                              { links: (params || {}).links, labels: (params || {}).labels, page }, fetchFn);
  if (out && typeof out.row_text === 'string') {
    if (typeof drawRow === 'function') drawRow(out.row_text);
    delete out.row_text;
  }
  return out;
}

/**
 * The link rows a server-side post_link left for this page since it last
 * asked: GET /voice/post-link/pending -> [{text}], each handed over once.
 */
export async function pendingLinkRows(fetchFn = fetch) {
  try {
    const r = await fetchFn('/voice/post-link/pending', { cache: 'no-store' });
    if (!r.ok) return [];
    const data = await r.json();
    return Array.isArray(data && data.rows) ? data.rows.filter(x => x && typeof x.text === 'string') : [];
  } catch (_) {
    return [];
  }
}

/**
 * now as a client tool, for a call whose tools run in the page (Gemini
 * Live, or no server tools): POST /voice/now answers the same
 * {text, local, utc, weekday, iso, zone} as the server tool.
 */
export async function nowTool(fetchFn = fetch) {
  return _postTool('/voice/now', 'now', {}, fetchFn);
}

/**
 * claude_limits as a client tool, for a call whose tools run in the
 * page (Gemini Live, or no server tools): POST /voice/claude-limits
 * answers the same {text, state, weekly_percent, ...} as the server
 * tool.
 */
export async function claudeLimitsTool(fetchFn = fetch) {
  return _postTool('/voice/claude-limits', 'claude_limits', {}, fetchFn);
}

/**
 * box_status as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/box-status answers the
 * same {text, load, cores, memory, ...} as the server tool.
 */
export async function boxStatusTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/box-status', 'box_status',
                   { processes: (params || {}).processes }, fetchFn);
}

/**
 * hypermock as a client tool, for a call whose tools run in the page: POST
 * /voice/hypermock answers {status: making, mock_id, say} at once.
 */
export async function hypermockTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/hypermock', 'hypermock',
                   { request: p.request, product: p.product, size: p.size }, fetchFn);
}

/**
 * wake_brief as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/wake-brief answers the
 * same {text, started_by, sent, ...} as the server tool.
 */
export async function wakeBriefTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/wake-brief', 'wake_brief',
                   { wake: p.wake, track: p.track }, fetchFn);
}

/**
 * running_wakes as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/running-wakes answers the
 * same {text, count, wakes} as the server tool.
 */
export async function runningWakesTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/running-wakes', 'running_wakes',
                   { track: (params || {}).track }, fetchFn);
}

/**
 * The four question tools as client tools, for a call whose tools run in
 * the page (Gemini Live, or no server tools): each POSTs the tool's
 * arguments to /voice/<name> and answers the same body as the server tool.
 */
export async function listOpenQuestionsTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/list-open-questions', 'list_open_questions',
                   { limit: p.limit, text: p.text }, fetchFn);
}

export async function showQuestionTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/show-question', 'show_question',
                   { question: (params || {}).question }, fetchFn);
}

export async function answerQuestionTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/answer-question', 'answer_question',
                   { answer: p.answer, question: p.question, text: p.text,
                     confirmed: p.confirmed },
                   fetchFn);
}

export async function withdrawQuestionTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/withdraw-question', 'withdraw_question',
                   { question: p.question, reason: p.reason, why: p.why },
                   fetchFn);
}

/**
 * check_already_answered as a client tool, for a call whose tools run in
 * the page (Gemini Live, or no server tools): POST
 * /voice/check-already-answered answers the same {state, say, ask_id,
 * answer} as the server tool. It records nothing.
 */
export async function checkAlreadyAnsweredTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/check-already-answered', 'check_already_answered',
                   { claim: p.claim, question: p.question,
                     conversation_id: p.conversation_id }, fetchFn);
}

/**
 * channel_info as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/channel-info answers the
 * same {text, members, ...} as the server tool.
 */
export async function channelInfoTool(params = {}, fetchFn = fetch) {
  return _postTool('/voice/channel-info', 'channel_info',
                   { channel: (params || {}).channel }, fetchFn);
}

/**
 * track_config as a client tool, for a call whose tools run in the page
 * (Gemini Live, or no server tools): POST /voice/track-config answers the
 * same {text} as the server tool.
 */
export async function trackConfigTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/track-config', 'track_config',
                   { track: p.track, parts: p.parts, key: p.key }, fetchFn);
}

/**
 * The server's current wording of texts that may hold question blocks
 * (POST /voice/questions/current): a question answered since reads as
 * answered. Throws when the server gave no answer.
 */
export async function currentQuestionTexts(texts, fetchFn = fetch) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), ACTIVITY_TIMEOUT_MS);
  try {
    const r = await fetchFn('/voice/questions/current', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ texts }), signal: ctl.signal,
    });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return (await r.json()).texts;
  } finally {
    clearTimeout(timer);
  }
}

/** POST a client tool's arguments to the server; never throws. */
async function _postTool(url, name, params, fetchFn, timeoutMs = ACTIVITY_TIMEOUT_MS) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const r = await fetchFn(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params || {}),
      signal: ctl.signal,
    });
    const data = await r.json();
    if (r.status === 400 && data && data.error) return { error: data.error };
    if (!r.ok) throw new Error(name + ' returned ' + r.status);
    if (!data || typeof data !== 'object') throw new Error('empty answer');
    return data;
  } catch (err) {
    console.warn('[voice] ' + name + ' failed', err);
    return { error: 'reflect did not answer ' + name + '.' };
  } finally {
    clearTimeout(timer);
  }
}

// ---------------------------------------------------------------------------
// Poll
// ---------------------------------------------------------------------------

async function _poll() {
  const gen = _generation;
  try {
    const url = _isSeed
      ? '/voice/feed'
      : `/voice/feed?after=${encodeURIComponent(_cursor || '')}`;

    const r = await fetch(url);
    if (!r.ok) {
      console.warn('[voice-feed] GET /voice/feed returned', r.status);
      return;
    }
    const data = await r.json();
    if (gen !== _generation) return;  // feed stopped while in flight

    const {
      items = [],
      cursor,
      window_hours: windowHours = 6,
      earlier_count: earlierCount = 0,
    } = data;

    if (cursor) _cursor = cursor;

    // Late delivery: finished reflect jobs no live page has delivered.
    if (_onJobs && Array.isArray(data.jobs) && data.jobs.length > 0) {
      try {
        _onJobs(data.jobs);
      } catch (err) {
        console.warn('[voice-feed] onJobs error:', err);
      }
    }

    // Track updates: lines workers posted on asks, not yet said.
    if (_onTrackUpdates && Array.isArray(data.track_updates) &&
        data.track_updates.length > 0) {
      try {
        _onTrackUpdates(data.track_updates);
      } catch (err) {
        console.warn('[voice-feed] onTrackUpdates error:', err);
      }
    }

    // Alarms: system failures to read aloud at once.
    if (_onAlarms && Array.isArray(data.alarms) && data.alarms.length > 0) {
      try {
        _onAlarms(data.alarms);
      } catch (err) {
        console.warn('[voice-feed] onAlarms error:', err);
      }
    }

    // Deduplicate (cursor is the primary guard; delivered-id set is secondary)
    const newItems = items.filter(item => !_deliveredIds.has(item.id));

    const isSeed = _isSeed;
    if (_onItems && newItems.length > 0) {
      try {
        _onItems(newItems, { isSeed, windowHours, earlierCount });
      } catch (err) {
        console.warn('[voice-feed] onItems error:', err);
      }
    }

    _isSeed = false;

    const noteText = formatReportsNote(newItems, {
      isSeed,
      totalDelivered: _totalDelivered,
      windowHours,
      earlierCount,
    });

    // Seed note is always delivered (even if empty) so the Overseer learns
    // the time window it covers. Live notes only when new items arrived.
    if (isSeed || newItems.length > 0) {
      newItems.forEach(item => _deliveredIds.add(item.id));
      _totalDelivered += newItems.length;
      if (_deliver) {
        _deliver(noteText);
      }
    }
  } catch (err) {
    console.warn('[voice-feed] poll error:', err);
  }
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

/**
 * Start the feed. Fires the seed request immediately, then polls every 20 s.
 *
 * Safe to call when a feed is already running — stops the old one first.
 *
 * @param {function(string): void} deliver  — receives note text; bind to
 *                                            session.send_context
 * @param {function(Array, Object): void} onItems — receives new items and
 *                                            { isSeed, windowHours,
 *                                            earlierCount } (optional);
 *                                            for cue rendering
 */
export function startFeed(deliver, onItems, onJobs, onTrackUpdates, onAlarms) {
  stopFeed();
  _deliver = deliver;
  _onItems = onItems || null;
  _onJobs = onJobs || null;
  _onTrackUpdates = onTrackUpdates || null;
  _onAlarms = onAlarms || null;
  _cursor = null;
  _isSeed = true;
  _deliveredIds = new Set();
  _totalDelivered = 0;
  // Seed poll fires immediately; subsequent polls every POLL_INTERVAL_MS
  _poll();
  _timerId = setInterval(_poll, POLL_INTERVAL_MS);
}

/**
 * Stop the feed. Clears the timer and resets all state.
 * Safe to call when no feed is running.
 */
export function stopFeed() {
  _generation += 1;
  if (_timerId !== null) {
    clearInterval(_timerId);
    _timerId = null;
  }
  _deliver = null;
  _onItems = null;
  _onJobs = null;
  _onAlarms = null;
  _onTrackUpdates = null;
  _cursor = null;
  _isSeed = true;
  _deliveredIds = new Set();
  _totalDelivered = 0;
}

// ── Attached images (voice_images.py, weblab voice-look-at-page) ─────

/** A model call reads each image, so these wait longer than other tools. */
export const IMAGE_TIMEOUT_MS = 25000;
/** The [ATTACHED IMAGES] note of a sent message, "" when there is none or
 *  the server did not answer. The server also keeps it for later calls. */
export async function imageNote(text, fetchFn = fetch) {
  const data = await _postTool('/voice/images/describe', 'attached images',
                               { text }, fetchFn, IMAGE_TIMEOUT_MS);
  return typeof data.note === 'string' ? data.note : '';
}

/** look_at_image as a client tool, for a call whose tools run in the page. */
export async function lookAtImageTool(params = {}, fetchFn = fetch) {
  const p = params || {};
  return _postTool('/voice/images/look', 'look_at_image',
                   { drop: p.drop, question: p.question, file: p.file },
                   fetchFn, IMAGE_TIMEOUT_MS);
}
