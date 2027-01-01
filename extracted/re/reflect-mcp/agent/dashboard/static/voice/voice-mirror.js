/* <!-- @scry.entry
id: code.voice-mirror-client~0225506d
kind: code
status: active
weight: 0.6
tags:
  - "topic:voice"
  - "voice"
  - "topic:overseer"
  - "overseer"
  - "topic:multi-pane"
  - "multi-pane"
  - "topic:mirror"
  - "mirror"
  - "scope:dashboard"
  - "dashboard"
  - "weblab"
summary: >
  The client half of the multi-pane Overseer (unit M2 of
  design.overseer-multi-pane-call-sync~383d0d27, weblab voice-multi-pane).
  createMirror() polls GET /voice/live with a cursor, every 1.5 s while
  the page is visible and 5 s while hidden, and only while the Overseer
  chat is open. It hands the engine the rows another pane wrote, after the
  rules of section 4.3: only roles you, overseer, handoff, addendum, reflect, links and steps; not a row of
  a conversation this page hosted; not a typed row this page sent; not a
  row id already seen. A pane that holds a call runs the same poll but
  takes no rows, so its own rows are never drawn twice. It also draws the
  live words of the originator that the calling pane posts (section 4.7)
  as one tentative row that the final row replaces, and on `reset` (New
  conversation) asks the engine to clear and redraw. A final row drops the
  growing copy of its line at once, and live words that only repeat the
  start of a line whose final row landed in the last 10 s are not drawn
  (a late post of the calling pane left a second copy of the reply on
  screen). spokenOrderIndex() says where a row goes so lines read in the
  order they were spoken: the record stores the Overseer's reply before the
  line that prompted it. createWordsReporter()
  is the calling pane's side: it posts the words so far to POST
  /voice/live/words, at most about 6 a second with the last words never
  lost. The module has no DOM and no microphone access: it never starts a
  call and imports nothing from the adapters. Also: voice mirror, mirror
  pane, second tab shows conversation, poll /voice/live, live cursor,
  mirrored rows, createMirror, createWordsReporter, voice-multi-pane
  client, own handoff dedupe, calling pane takes no rows, spoken order,
  spokenOrderIndex, user line above the reply, growing copy dropped when
  the final lands, stale live words, duplicate greeting.
rationale: >
  A second Overseer tab showed ask results but not the spoken
  conversation. The server already stores every row; this module is the
  small reader that draws them in every other pane without drawing a
  pane's own rows twice and without ever opening a microphone.
applies: >
  changing how a second Overseer pane gets rows, changing the /voice/live
  poll, adding a role that mirrors across panes, posting live words from
  the calling pane
seeded_questions:
  - "How does a second Overseer tab get the conversation?"
  - "Why is a row not drawn twice in the calling pane?"
  - "voice-mirror.js poll interval hidden visible"
  - "createMirror rules 4.3"
depends_on:
  - "design.overseer-multi-pane-call-sync~383d0d27"
@scry.entry.end --> */

/** Poll gap while the page is visible, and while it is hidden (ms). */
export const VISIBLE_MS = 1500;
export const HIDDEN_MS = 5000;
/** Roles a pane takes from the record. An addendum or a reflect result
 *  reaches a pane that made the ask through the job poll too; the engine
 *  pairs the two copies and draws one (voice-session.js, _pairCopy). */
export const TAKEN_ROLES = ['you', 'overseer', 'handoff', 'addendum', 'reflect', 'links', 'steps'];
/** The push socket (WS /voice/live/ws): a socket that has said nothing for
 *  this long is dropped (the server sends a heartbeat every 2 s), the
 *  pane's own state is checked this often, and a failed socket is tried
 *  again after these waits, the last one repeating. While it is down the
 *  1.5 s poll above carries the pane. */
export const WS_WATCHDOG_MS = 6000;
export const WS_WATCH_MS = 250;
export const WS_BACKOFF_MS = [1000, 2000, 4000, 8000, 16000, 30000];
/** The calling pane posts its words at most this often (ms). */
export const WORDS_GAP_MS = 170;
/** A handoff this page drew itself counts for this long (ms). */
const OWN_HANDOFF_MS = 120000;
/** Ids remembered; older ones fall away (the cursor only moves on). */
const SEEN_MAX = 2000;
/** A catch-up with no cursor reads the record this many times at most. */
const BASELINE_PASSES = 20;
/** Live words that only repeat the start of a line whose final row landed,
 *  or whose last late copy was held back, this recently are late copies of
 *  it, not a new line (ms). */
export const STALE_LIVE_MS = 10000;
// A final Overseer row is held back while the calling pane is still
// revealing the same reply (its growing copy changed in the last
// GROW_LIVE_MS), and let go once the copy stalls for HOLD_STALL_MS.
export const GROW_LIVE_MS = 3000;
export const HOLD_STALL_MS = 5000;

/** The words of a line with case, punctuation and spacing taken out, so a
 *  growing copy can be compared with its final text. */
function plain(text) {
  return String(text == null ? '' : text).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

/** When a row was spoken, in ms: its `ts` (seconds, as the record stores it)
 *  or else its `at`; NaN when neither says. */
export function rowTime(r) {
  if (r && typeof r.ts === 'number') return r.ts * 1000;
  const t = r && typeof r.at === 'string' ? Date.parse(r.at) : NaN;
  return t;
}

/** Whose clock stamped a row: a spoken line carries the calling device's
 *  time (`call`); typed lines, results and addenda carry the server's
 *  (`server`). Two devices' clocks are not compared with each other. */
export function clockOf(r) {
  if (r && r.clock) return r.clock;
  const spoken = r && (r.role === 'you' || r.role === 'overseer')
    && r.conv && r.conv !== 'typed';
  return spoken ? 'call' : 'server';
}

/**
 * Where a row taken from the record goes in the transcript so the lines read
 * in the order they were spoken. The record stores a line when its text is
 * final, and the Overseer's reply is final before the originator's line that
 * prompted it, so write order is not spoken order. The row goes above the
 * rows of other panes that were spoken after it (by the same clock, see
 * clockOf), and a line of the
 * originator goes above the growing copy of the Overseer's reply (the
 * entry with seq `liveAgentSeq`). It never passes a row this page drew
 * itself: those carry this page's clock, not the calling pane's.
 */
export function spokenOrderIndex(entries, row, liveAgentSeq) {
  const mine = rowTime(row);
  let i = entries.length;
  while (i > 0) {
    const prev = entries[i - 1];
    if (!prev || prev.kind !== 'row') break;
    const growing = row.role === 'you' && liveAgentSeq !== undefined
      && prev.seq === liveAgentSeq;
    const later = !!prev.mirrored && !Number.isNaN(mine) && rowTime(prev) > mine
      && clockOf(prev) === clockOf(row);
    if (!growing && !later) break;
    i -= 1;
  }
  return i;
}

/**
 * The mirror. `deps`:
 *   fetchFn()            fetch
 *   pageId               this page's id (sent as `page`, skipped as `origin`)
 *   isCaller()           true while this page holds a call or a start
 *   hosted()             the Set of provider conversation ids this page hosted
 *   draw(row)            draw one taken row, marked mirrored
 *   drawLive(text|null)  draw or drop the tentative row of the live words
 *   drawLiveAgent(text|null)  the same for the Overseer's reply while spoken
 *   onReset()            the record was archived: clear and redraw
 *   now(), setTimer(fn, ms), clearTimer(h)   clock (tests replace them)
 *   onCall(call)         optional; the call object of a poll that changed it
 *                        (null: no call), for the pane's call state
 *   onCommands(cmds)     optional; mute and hold commands from other panes
 *                        for the pane that holds the call, oldest first
 *   onError(err)         optional; polls that fail are retried quietly
 *   wsFactory(path)      optional; a WebSocket to the path on the page's own
 *                        host, or null when the page has none (the default:
 *                        none, the pane polls). The page glue supplies it,
 *                        because this module has no DOM access. Tests pass
 *                        a fake.
 */
export function createMirror(deps) {
  const fetchFn = deps.fetchFn || ((...a) => fetch(...a));
  const now = deps.now || (() => Date.now());
  const setTimer = deps.setTimer || ((fn, ms) => setTimeout(fn, ms));
  const clearTimer = deps.clearTimer || ((h) => clearTimeout(h));

  let enabled = false;      // weblab voice-multi-pane is T1
  let shown = false;        // the Overseer chat is open
  let visible = true;       // the page's tab is visible
  let ready = false;        // the restore has answered (cursor or none)
  let cursor = '';
  let baseline = false;     // no cursor from the restore: read up, draw nothing
  let liveSeq = 0;
  let callFp = '';          // fingerprint of the last call object taken
  let lastCmd = 0;          // the last command this pane applied
  let timer = null;
  let busy = false;
  let stopped = false;      // the server answered 404: the lab is off
  let seen = new Set();
  let polls = 0;
  // The last final row taken for each speaker: {text, at}. Live words that
  // only repeat the start of it, soon after, are a late copy and not drawn.
  const finals = { you: null, overseer: null };
  const ownHandoffs = [];   // {text, at} drawn here, not yet matched
  // The Overseer's reply on this pane. ``agentLive`` is the growing copy
  // last drawn: {text, at (when it last changed)}. ``held`` is a final row
  // that landed while that copy was still growing toward it: the copy keeps
  // growing in its row, and the final row replaces it when the copy is
  // whole, stalls, or is cut. ``cut`` is the text the calling pane said
  // before the reply was cut off.
  let agentLive = null;
  let held = null;          // {row}
  let heldTimer = null;
  let cut = null;           // {text, at}
  // The push socket. While it is open the pane does not poll.
  const wsFactory = deps.wsFactory || (() => null);
  let ws = null;            // the socket, connecting or open
  let wsOpen = false;
  let wsHello = false;      // the hello went out on this socket
  let wsFails = 0;          // failed tries in a row, for the backoff
  let wsRetry = null;       // the timer of the next try
  let wsWatch = null;       // the timer of the state and watchdog check
  let wsLastMsg = 0;
  let wsGen = 0;            // rises at each setCursor; a push of an older one is dropped
  let wsSentCmd;            // the cmd the server was last told (a number, or null)
  let wsUnsupported = false;

  // A pane that holds the call keeps polling with the chat closed: the
  // commands of other panes reach it only through this poll.
  function active() {
    return enabled && ready && !stopped && (shown || !!deps.isCaller());
  }

  function gap() { return visible ? VISIBLE_MS : HIDDEN_MS; }

  function schedule(ms) {
    if (timer !== null) { clearTimer(timer); timer = null; }
    ensureSocket();
    if (!active() || wsOpen) return;
    timer = setTimer(() => { timer = null; void pollOnce(); }, ms === undefined ? gap() : ms);
  }

  function remember(id) {
    seen.add(id);
    if (seen.size > SEEN_MAX) seen = new Set(Array.from(seen).slice(-SEEN_MAX / 2));
  }

  /** A handoff this page drew itself is in the record too: skip that copy once. */
  function ownHandoff(text) {
    const t = now();
    while (ownHandoffs.length && t - ownHandoffs[0].at > OWN_HANDOFF_MS) ownHandoffs.shift();
    const i = ownHandoffs.findIndex(h => h.text === String(text).trim());
    if (i < 0) return false;
    ownHandoffs.splice(i, 1);
    return true;
  }

  /** Rules 1 to 3 of section 4.3. True when this pane should draw the row. */
  function takes(row) {
    if (!row || typeof row.text !== 'string' || !TAKEN_ROLES.includes(row.role)) return false;
    if (row.conv && deps.hosted && deps.hosted().has(row.conv)) return false;
    if (row.origin && row.origin === deps.pageId) return false;
    if (row.role === 'handoff' && ownHandoff(row.text)) return false;
    return true;
  }

  function drawFinal(row) {
    deps.draw(row);
    // The final row replaces the growing copy of the same line at once.
    if (row.role === 'you' || row.role === 'overseer') {
      finals[row.role] = { text: plain(row.text), at: now() };
      if (row.role === 'you') deps.drawLive(null);
      else {
        agentLive = null;
        if (deps.drawLiveAgent) deps.drawLiveAgent(null);
      }
    }
  }

  /** The text the pane said of this reply when it was cut, when the row is that reply. */
  function cutOf(row) {
    if (!cut || now() - cut.at > STALE_LIVE_MS) return null;
    const c = plain(cut.text);
    const t = plain(row.text);
    if (!c || !t.startsWith(c)) return null;
    const said = cut.text;
    cut = null;             // one cut closes one reply
    return said;
  }

  /** A final row of the Overseer's reply that the calling pane is still revealing. */
  function growing(row) {
    if (!agentLive || !deps.drawLiveAgent || now() - agentLive.at > GROW_LIVE_MS) return false;
    // The user's reply display is Full: the whole row takes the copy's place at once.
    if (deps.holdForGrowth && !deps.holdForGrowth()) return false;
    const w = plain(agentLive.text);
    const t = plain(row.text);
    return w !== '' && t.length > w.length && t.startsWith(w);
  }

  function releaseHeld(text) {
    if (heldTimer !== null) { clearTimer(heldTimer); heldTimer = null; }
    if (!held) return;
    const row = held.row;
    held = null;
    drawFinal(text === undefined ? row : { ...row, text });
  }

  /** Let the held final row go when its growing copy is whole, has stopped
   *  growing, or is gone. Run after every answer and by a timer. */
  function checkHeld() {
    if (!held) return;
    if (heldTimer !== null) { clearTimer(heldTimer); heldTimer = null; }
    if (!agentLive || plain(agentLive.text).length >= plain(held.row.text).length
        || now() - agentLive.at > HOLD_STALL_MS) {
      releaseHeld();
      return;
    }
    heldTimer = setTimer(() => { heldTimer = null; checkHeld(); },
      agentLive.at + HOLD_STALL_MS - now() + 50);
  }

  function applyRows(rows) {
    const caller = deps.isCaller();
    for (const row of rows) {
      if (!row || typeof row.id !== 'number' || seen.has(row.id)) continue;
      remember(row.id);
      if (baseline || caller || !takes(row)) continue;
      if (row.role === 'overseer') {
        releaseHeld();      // the earlier reply is over: its row goes in first
        const said = cutOf(row);
        if (said) { drawFinal({ ...row, text: said }); continue; }
        if (growing(row)) { held = { row }; checkHeld(); continue; }
      }
      drawFinal(row);
    }
  }

  /** True when live words are a late copy of a line whose final row landed. */
  function staleLive(role, text) {
    const f = finals[role];
    if (!f || now() - f.at > STALE_LIVE_MS) return false;
    const w = plain(text);
    if (w === '' || !f.text.startsWith(w)) return false;
    // The calling pane reveals a long reply word by word for as long as it
    // speaks it, well after the final row landed: every such post keeps the
    // line held, so the window runs from the last late copy, not the final.
    f.at = now();
    return true;
  }

  function applyLive(out) {
    if (typeof out.live_seq !== 'number' || out.live_seq === liveSeq) return;
    liveSeq = out.live_seq;
    const show = (live, role) => !baseline && !deps.isCaller() && live
      && typeof live.text === 'string' && live.text && live.page !== deps.pageId
      && !staleLive(role, live.text);
    if (show(out.live, 'you')) deps.drawLive(out.live.text); else deps.drawLive(null);
    // The Overseer's reply while the calling pane speaks it (the final row
    // replaces it); a server that sends no live_agent leaves it alone.
    if (deps.drawLiveAgent) {
      const la = out.live_agent;
      if (show(la, 'overseer')) {
        if (la.cut === true) {
          // The calling pane says the reply was cut off after these words.
          cut = { text: la.text, at: now() };
          if (held && plain(held.row.text).startsWith(plain(la.text))) {
            releaseHeld(la.text);
            return;
          }
        }
        if (!agentLive || agentLive.text !== la.text) agentLive = { text: la.text, at: now() };
        deps.drawLiveAgent(la.text);
      } else {
        if (!la || !la.text) agentLive = null;
        // A held final row takes the place of the copy: do not drop the copy first.
        if (!held || !agentLive) {
          checkHeld();
          deps.drawLiveAgent(null);
        }
      }
    }
  }

  /** The call object and the commands of a poll answer (M4, M5). */
  function applyCall(out) {
    if (typeof out.call_fp === 'string') callFp = out.call_fp;
    if (Object.prototype.hasOwnProperty.call(out, 'call') && deps.onCall) {
      deps.onCall(out.call || null);
    }
    if (Array.isArray(out.cmds) && out.cmds.length && deps.isCaller()) {
      const fresh = out.cmds.filter(c => c && typeof c.seq === 'number' && c.seq > lastCmd)
        .sort((a, b) => a.seq - b.seq);
      if (fresh.length) {
        lastCmd = fresh[fresh.length - 1].seq;
        if (deps.onCommands) deps.onCommands(fresh);
      }
    }
  }

  /** One answer of GET /voice/live, or one push of the socket: the same
   *  payload, the same drawing. Returns 'rows', 'idle' or 'reset'. */
  function applyAnswer(out) {
    let result = 'idle';
    if (out) applyCall(out);
    if (out && out.reset) {
      cursor = out.cursor || '';
      seen = new Set();
      finals.you = finals.overseer = null;
      agentLive = held = cut = null;
      if (heldTimer !== null) { clearTimer(heldTimer); heldTimer = null; }
      baseline = false;
      liveSeq = typeof out.live_seq === 'number' ? out.live_seq : liveSeq;
      deps.drawLive(null);
      if (deps.drawLiveAgent) deps.drawLiveAgent(null);
      // The pane redraws from GET /voice/context and hands back its cursor.
      ready = false;
      deps.onReset();
      result = 'reset';
    } else if (out && Array.isArray(out.rows)) {
      applyRows(out.rows);
      if (typeof out.cursor === 'string' && out.cursor) cursor = out.cursor;
      applyLive(out);
      checkHeld();
      result = out.rows.length ? 'rows' : 'idle';
    }
    return result;
  }

  /** One poll. Returns 'rows', 'idle', 'reset', 'off' or 'error'. */
  async function pollOnce() {
    if (!active() || busy || wsOpen) return 'idle';
    busy = true;
    let result = 'idle';
    try {
      polls += 1;
      let qs = 'cursor=' + encodeURIComponent(cursor) + '&live=' + liveSeq
        + '&page=' + encodeURIComponent(deps.pageId || '');
      if (callFp) qs += '&call=' + encodeURIComponent(callFp);
      // The pane that holds the call says the last command it applied; the
      // answer lists the ones after it and the server drops the ones up to it.
      if (deps.isCaller()) qs += '&cmd=' + lastCmd;
      const r = await fetchFn('/voice/live?' + qs, { cache: 'no-store' });
      if (r.status === 304) {
        checkHeld();
        result = 'idle';
      } else if (r.status === 404) {
        stopped = true;     // weblab C: the route does not exist; stay quiet
        result = 'off';
      } else if (!r.ok) {
        result = 'error';
      } else {
        result = applyAnswer(await r.json());
      }
    } catch (err) {
      result = 'error';
      if (deps.onError) deps.onError(err);
    } finally {
      busy = false;
    }
    // A catch-up that has more to read comes back at once.
    if (baseline && result === 'rows' && polls < BASELINE_PASSES) {
      schedule(0);
    } else {
      if (baseline && result !== 'error') baseline = false;
      schedule();
    }
    return result;
  }

  // --- the push socket ---------------------------------------------------

  /** The socket is wanted while the pane would poll, once the catch-up read
   *  is done (a catch-up with no cursor reads the record by polling). */
  function wantSocket() {
    return active() && !baseline && !wsUnsupported;
  }

  function wsSend(msg) {
    if (!ws || !wsOpen) return false;
    try { ws.send(JSON.stringify(msg)); return true; } catch (_) { return false; }
  }

  function cmdForServer() {
    return deps.isCaller() ? lastCmd : null;
  }

  /** The server keeps what this pane holds: it sends only what is new. */
  function sendHello() {
    wsHello = true;
    wsSentCmd = cmdForServer();
    wsSend({ type: 'hello', page: deps.pageId || '', cursor, live: liveSeq,
             call: callFp, gen: wsGen, cmd: wsSentCmd });
  }

  /** Tell the server the pane's command number when it changed (the pane
   *  became the caller, or applied a command: the acknowledgement). */
  function syncCmd() {
    if (!wsHello) return;
    const c = cmdForServer();
    if (c === wsSentCmd) return;
    wsSentCmd = c;
    wsSend({ type: 'state', cmd: c });
  }

  function stopWatch() {
    if (wsWatch !== null) { clearTimer(wsWatch); wsWatch = null; }
  }

  function watchTick() {
    wsWatch = null;
    if (!wsOpen) return;
    if (now() - wsLastMsg > WS_WATCHDOG_MS) { socketDown(null); return; }
    syncCmd();
    wsWatch = setTimer(watchTick, WS_WATCH_MS);
  }

  /** Drop the socket without a retry (the pane no longer wants it). */
  function closeSocket() {
    if (wsRetry !== null) { clearTimer(wsRetry); wsRetry = null; }
    stopWatch();
    const old = ws;
    ws = null; wsOpen = false; wsHello = false;
    if (old) {
      old.onopen = old.onmessage = old.onclose = old.onerror = null;
      try { old.close(); } catch (_) { /* already closed */ }
    }
  }

  /** The socket failed or was refused: poll now, try the socket again after
   *  a growing wait. Close code 4404 means the lab is off for this user. */
  function socketDown(code) {
    closeSocket();
    if (code === 4404) { stopped = true; schedule(); return; }
    wsFails += 1;
    if (!wantSocket()) return;
    const wait = WS_BACKOFF_MS[Math.min(wsFails, WS_BACKOFF_MS.length) - 1];
    wsRetry = setTimer(() => { wsRetry = null; ensureSocket(); }, wait);
    schedule(0);            // the poll carries the pane meanwhile
  }

  function onSocketMessage(ev) {
    wsLastMsg = now();
    wsFails = 0;
    let msg = null;
    try { msg = JSON.parse(ev && typeof ev.data === 'string' ? ev.data : ''); } catch (_) { return; }
    if (!msg || msg.type !== 'live') return;      // a heartbeat only keeps it alive
    // A push for an older cursor (a restore moved it) or while the pane is
    // not following is dropped; the server was told the newer cursor.
    if (msg.gen !== wsGen || !active()) return;
    applyAnswer(msg);
    syncCmd();
    schedule();             // a reset closes the socket until the restore answers
  }

  function openSocket() {
    let sock = null;
    try { sock = wsFactory('/voice/live/ws'); } catch (err) {
      if (deps.onError) deps.onError(err);
      socketDown(null);
      return;
    }
    if (!sock) { wsUnsupported = true; return; }
    ws = sock;
    ws.onopen = () => {
      if (ws !== sock) return;
      wsOpen = true;
      wsLastMsg = now();
      if (timer !== null) { clearTimer(timer); timer = null; }
      wsWatch = setTimer(watchTick, WS_WATCH_MS);
      if (!busy) sendHello();       // a poll in flight finishes first
    };
    ws.onmessage = (ev) => { if (ws === sock) onSocketMessage(ev); };
    ws.onclose = (ev) => { if (ws === sock) socketDown(ev && ev.code); };
    ws.onerror = () => { /* onclose follows */ };
  }

  /** Open the socket when the pane wants it, close it when it does not. */
  function ensureSocket() {
    if (!wantSocket()) {
      if (ws || wsRetry !== null) closeSocket();
      return;
    }
    if (ws) {
      if (wsOpen && !wsHello && !busy) sendHello();
      return;
    }
    if (wsRetry !== null) return;
    openSocket();
  }

  return {
    /** The lab says whether weblab voice-multi-pane is T1 for this user. */
    setEnabled(on) { enabled = !!on; if (active()) schedule(0); else schedule(); },
    /** The Overseer chat is open: poll. Closed: stop. */
    setShown(on) {
      const was = shown;
      shown = !!on;
      if (shown && !was) schedule(0); else if (!shown) schedule();
    },
    /** The page's tab is visible: poll every 1.5 s, hidden: every 5 s. */
    setVisible(on) {
      visible = !!on;
      if (active() && on) schedule(0); else schedule();
    },
    /**
     * The restore of GET /voice/context answered: poll from its cursor.
     * No cursor (the restore failed) reads the record up to its end and
     * draws nothing, so rows the page already restored are not drawn twice.
     */
    setCursor(c) {
      ready = true;
      seen = new Set();
      if (typeof c === 'string' && c) { cursor = c; baseline = false; }
      else { cursor = ''; baseline = true; polls = 0; }
      wsGen += 1;
      // An open socket is told the new cursor and generation; its pushes
      // for the old ones are dropped here.
      if (wsHello) wsSend({ type: 'state', cursor, gen: wsGen, live: liveSeq, call: callFp });
      if (active()) schedule(0);
    },
    /** This page drew a handoff row itself. */
    noteOwnHandoff(text) {
      ownHandoffs.push({ text: String(text == null ? '' : text).trim(), at: now() });
    },
    pollOnce,
    /** The last command this pane applied (the state report names it). */
    lastCommand() { return lastCmd; },
    stop() { stopped = true; schedule(); },
    /** For tests. */
    state() {
      return { enabled, shown, visible, ready, cursor, baseline, liveSeq, stopped,
               callFp, lastCmd, wsOpen, wsFails, wsGen,
               nextGapMs: gap(), scheduled: timer !== null, polls };
    },
  };
}

/**
 * The calling pane's side of the live words (section 4.7): post the words
 * so far to POST /voice/live/words, at most about 6 a second. Leading and
 * trailing edge: the first change goes at once and the last words are
 * always sent, after the gap. Empty text clears them. The server answers
 * throttled when a post came too soon; the latest words are then sent
 * again after the gap.
 */
export function createWordsReporter(deps) {
  const role = deps.role === 'overseer' ? 'overseer' : 'you';
  const fetchFn = deps.fetchFn || ((...a) => fetch(...a));
  const now = deps.now || (() => Date.now());
  const setTimer = deps.setTimer || ((fn, ms) => setTimeout(fn, ms));
  const clearTimer = deps.clearTimer || ((h) => clearTimeout(h));
  const gapMs = deps.gapMs || WORDS_GAP_MS;
  let enabled = false;
  let latest = '';
  let sent = '';
  let dirty = false;
  let latestCut = false;
  let lastAt = -Infinity;
  let timer = null;

  async function send() {
    timer = null;
    if (!enabled || !dirty) return;
    const text = latest;
    const isCut = latestCut;
    dirty = false;
    lastAt = now();
    try {
      const r = await fetchFn('/voice/live/words', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(role === 'you'
          ? { page: deps.pageId, text }
          : (isCut ? { page: deps.pageId, text, role, cut: true }
            : { page: deps.pageId, text, role })),
      });
      let out = null;
      try { out = await r.json(); } catch (_) { out = null; }
      if (out && out.throttled) { dirty = true; arm(); } else { sent = text; }
    } catch (_) { /* the next change sends again */ }
  }

  function arm() {
    if (timer !== null || !dirty) return;
    const wait = Math.max(0, lastAt + gapMs - now());
    timer = setTimer(send, wait);
  }

  return {
    setEnabled(on) { enabled = !!on; if (!enabled) { clearTimer(timer); timer = null; dirty = false; } },
    /** The words so far; '' clears them. ``cut`` says the reply stopped
     *  here: it was cut off, and these words are all that was said. */
    report(text, cut = false) {
      const t = String(text == null ? '' : text);
      if (!enabled) return;
      // Nothing to clear and nothing said: no post.
      if (t === latest && !dirty && !(cut && t)) return;
      if (!t && !latest && !sent) return;
      latest = t;
      latestCut = !!cut && !!t;
      dirty = true;
      if (now() - lastAt >= gapMs && timer === null) void send(); else arm();
    },
  };
}
