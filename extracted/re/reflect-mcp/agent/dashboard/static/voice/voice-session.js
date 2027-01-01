/**
 * voice-session.js — the voice engine: the voice call, ask jobs, turn
 * queue, feed and hold, with no DOM access
 * (design.reflect-dashboard-react-migration 8.3, unit V1).
 *
 * The engine talks to the voice provider through an adapter and never
 * names a provider's client (design.voice-provider-adapter-layer
 * section 1; the contract is voice-adapter.js). The adapter in use is
 * elevenlabs-adapter.js unless a page passes another to useAdapter().
 *
 * The engine has one surface for views. A view never reaches into the
 * engine's modules; it reads a snapshot, subscribes to changes and calls
 * commands:
 *   getSnapshot()      — frozen state: { state, connecting, connectPhase,
 *                        live, muted,
 *                        micActive, sessionId, jobs,
 *                        transcript, error, asks }. connectPhase says
 *                        what a start is waiting for: 'token' (the
 *                        server's answer), 'waiting' (another call of
 *                        the user is ending), 'mic' (the microphone
 *                        prompt) or 'rtc' (the call itself); null when
 *                        no start is under way. sessionId is this
 *                        page's call in the server's registry, or null. A new object after every change,
 *                        the same object until then (useSyncExternalStore).
 *                        transcript is append-only: {seq, kind:'row', role,
 *                        text} or {seq, kind:'landed', items, meta}.
 *                        error is {seq, message, durationMs} or null.
 *   subscribe(fn)      — fn(snapshot) after every change; returns unsubscribe
 *   init(opts)         — fetch the session info (boot); call once.
 *                        opts.jobs 'later': do not wait for the jobs
 *                        request before returning
 *   start(opts)        — start a call (no-op while connecting or live).
 *                        opts.tapAt: performance.now() of the tap, and
 *                        opts.page: the path it was made on, both for
 *                        the timing report
 *   warm()             — the page came back into view: let the server
 *                        fetch a token ahead of the next tap
 *   end()              — end the call, or clear a server session this
 *                        page has no WebRTC for (reload, other tab)
 *   mute(bool)         — mute the mic; the call stays connected
 *   muteSound(bool)    — mute the Overseer's audio (mute_output), with
 *                        or without a call; kept across calls (voice
 *                        spec FR40.2, sound menu); snapshot.soundMuted
 *   ask(text)          — send an ask to reflect, as the ask_reflect tool does
 *   useMusic(adapter)  — optional music (the legacy page passes
 *                        voice-music.js); without it the five music tools
 *                        answer {status: 'unavailable'}
 *   useAdapter(a)      — optional: the provider adapter to use
 *                        (voice-adapter.js says what one is)
 *   useSdk(loader)     — optional loader for the provider's client
 *   useGeminiLoader(loader) — optional loader for the Gemini Live adapter
 *                        module (the React bundle passes its own copy)
 *   useAudioHost(host) — the page's {root, Media} for the call's
 *                        <audio> elements (the engine has no DOM)
 *   cancelStart()      — give up a call start that is under way; end()
 *                        does the same while a start is under way. A
 *                        start also gives up by itself after 45 s (or
 *                        the server's start_timeout_s) with an error
 *
 * Older exports, kept for the legacy page and tests:
 *   startSession(controlSessionId)  — connect the call + set up the page's tools
 *   endSession()                    — disconnect gracefully
 *   setMuted(bool) / isMuted()      — mute the mic, call stays connected
 *   isActive()                      — returns bool
 *   getJobLedger()                  — returns current job ledger snapshot
 *   reattachJobs()                  — pick up jobs after load / reconnect
 *   setControlSession(id)           — the control session this page shows;
 *                                     jobs of other sessions are ignored
 *   addReleaseGate(name, pred)      — turn-queue release gate (hold hook)
 *   removeReleaseGate(name)
 *   isHeld()                        — Overseer hold on (voice-hold.js, H2)
 *
 * Jobs outlive the page. iOS suspends the page on screen lock or app
 * switch, and the originator may end the session while a job runs, so:
 *   - reattachJobs() (page load, page shown again, back online, session
 *     connect) asks GET /voice/jobs for jobs still running or finished
 *     but undelivered, resumes polling the running ones and finishes the
 *     rest;
 *   - when the call has server tools (the connect answer says tools:
 *     'server'), ask_reflect and list_reflect_asks run on the dashboard
 *     server as provider webhook tools. The server starts the ask; this
 *     page learns of it from the tool's response event (and from the
 *     heartbeat's ask count) and reattachJobs() shows the handoff row
 *     for it. Without server tools the two run
 *     here as page tools, as before;
 *   - a finished job's result goes onto the turn queue (voice-queue.js)
 *     only while a session is live; the queue sends it when the floor is
 *     QUIET (voice-turns.js) and acks it with POST
 *     /voice/job/{id}/delivered when it is sent, not when it is queued;
 *   - a result that lands while no session is live stays undelivered on
 *     the server; GET /voice/feed returns it in `jobs` once the page is
 *     live again (late delivery), and it is spoken then.
 */

import {
  startPoll, isPolling, describeResult, TERMINAL,
} from './voice-jobs.js';
import { startFeed, stopFeed, activityTool, dashboardHelpTool, nowTool, channelInfoTool, trackConfigTool, imageNote, lookAtImageTool, currentQuestionTexts, claudeLimitsTool, boxStatusTool, hypermockTool, wakeBriefTool, runningWakesTool, listOpenQuestionsTool, showQuestionTool, answerQuestionTool, withdrawQuestionTool, checkAlreadyAnsweredTool, scrySqlTool, queryTool, findDocumentTool, postLinkTool, pendingLinkRows } from './voice-feed.js';
import { startQuestionPush, stopQuestionPush } from './voice-question-push.js';
import { STEPS_ROLE, createStepCollector, parseSteps, pendingSteps, toolsWithSteps } from './voice-steps.js';
import { acquireWakeLock, releaseWakeLock } from './voice-wake-lock.js';
import {
  withTurnLog, toolsWithTurnLog, attachTurnLog, turnLogEvent, endDetail, setFastFlush,
} from './voice-turn-log.js';
import { createRouteLog } from './voice-audio-route.js';
import { adapter as _defaultAdapter } from './elevenlabs-adapter.js';

/** The Gemini Live adapter, fetched only when the server's connect
 *  info asks for it (the user picked Gemini Live in Settings). A bundled
 *  view passes its own loader (useGeminiLoader). */
let _geminiLoader = () => import('./gemini-live-adapter.js');
function _geminiAdapter() {
  return _geminiLoader().then((m) => m.adapter);
}
import { floor } from './voice-turns.js';
import { BargeInGuard } from './voice-barge-in.js';
import { TurnQueue, holdsQuestion, isInjected, isTyped, TYPED_PREFIX, claimKey, droppedLogFields,
  HOLD_ENDED_TEXT, ALARM_PREFIX } from './voice-queue.js';
import { ProgressSpeaker } from './voice-progress.js';
import { UnreadReminder } from './voice-unread-reminder.js';
import { OverseerHold, HOLD_AUTO_NOTE, HOLD_TOOLS, isHoldLine } from './voice-hold.js';
import { webSearch } from './voice-web-search.js';
import { lookAtPageTool, hasAttachedImage } from './voice-page-capture.js';
import { readPageTool } from './voice-page-read.js';
import { capLedger, givenIds } from './voice-ledger-cap.js';
import { matchGoTo, matchGoTab, matchGoBack, matchGoForward, matchPanel, matchPaging, matchScroll, matchGo, matchSlash, slashHelp, plain as plainWords } from './voice-goto.js';
import { cleanTrack } from './voice-clean-track.js';
import { createMicWatch } from './voice-mic-watch.js';
import { createReflectChat, parseTarget, REFLECT_ROLE } from './voice-reflect.js';
import { createMirror, createWordsReporter, spokenOrderIndex, clockOf } from './voice-mirror.js';
import { createReflectSpeaker } from './voice-reflect-speech.js';
import { createReflectFeed } from './voice-reflect-feed.js';
import { createHypermockFeed } from './voice-hypermock.js';
import { createSpokenReflect, matchSpoken, atReflect, spokenDisplay, ROUTED_REFUSAL } from './voice-spoken-reflect.js';
import { LiveWords, liveWordsAllowed, echoOf, clientInfo } from './voice-live-words.js';
import { ScribeWords } from './voice-scribe-words.js';
import { createSaid } from './voice-said.js';
import { createCallReporter } from './voice-call-report.js';

// ── Engine state and surface ─────────────────────────────────────────

/** Pill state: 'off' | 'connecting' | 'listening' | 'interrupted' |
 *  'speaking' | 'busy' | 'text' (a text-only conversation: typing
 *  with no call). Work reflect is doing is not a state of the call. */
let _state = 'off';
let _micActive = false;
/** What a start under way is waiting for (see getSnapshot); else null. */
let _connectPhase = null;
/** Call connected (the voice shell shows its dock while live). */
let _live = false;
let _muted = false;
/** The originator's "Mute sound" (FR40.2): the Overseer's audio is off.
 *  Kept across calls; applied to each call as it connects. */
let _soundMuted = false;
/** The Overseer hold has muted the audio (voice-hold.js). */
let _holdMuted = false;
/** The barge-in guard has muted a reply the originator talked over. */
let _bargeMuted = false;
/** Typed lines with no call that the server is answering (POST
 *  /voice/text). */
let _textPending = 0;
/** Lines typed while a call connects: sent once the Overseer's opening
 *  line has come, or after TYPED_WAIT_MS. */
let _typedWaiting = [];
let _typedTimer = null;
/** From connect until the Overseer's opening line (or TYPED_WAIT_MS). */
let _awaitOpening = false;
// True from endSession() until the next start: the call's end was asked
// for here, so an end before the agent spoke is not a failed start.
let _endAsked = false;
/** This page's own call in the server's registry (voice_sessions.py). */
let _serverSessionId = null;
/** The last id this page held; sent on the next connect so the server
 *  ends it if the "ended" report was lost. */
let _lastSessionId = null;
let _conversationId = null;
/** The call was registered and the server gave no session id (a server
 *  older than the registry): its end is reported the old way. */
let _registeredNoId = false;
let _heartbeatTimer = null;
// The interval, in seconds, the running heartbeat timer was started with.
let _heartbeatTimerS = 0;
let _heartbeatS = 10;
/** This call's ask_reflect and list_reflect_asks run on the server
 *  (webhook tools, voice_server_tools.py): the server starts the ask and
 *  this page picks it up (_pickUpServerAsks). False: they run here. */
let _serverTools = false;
// The background note of the earlier calls, sent once the call is up.
let _restoreNote = null;
/** The user's arm of weblab voice-spoken-reflect: 'C', 'T1', 'T2' or 'T3' send a
 *  line that starts "at reflect" to Reflect chat (voice-spoken-reflect.js);
 *  'off' sends nothing (not the originator's). */
let _spokenLab = 'off';
/** True when the weblab routes spoken "at reflect" lines (arms C, T1, T2, T3). */
function _spokenOn() { return _spokenLab !== 'off'; }
/** The user's arm of weblab voice-reflect-to-overseer: 'T1' gives the Overseer's model each Reflect chat
 *  exchange as a background note, 'T2' as a turn through the turn queue like a track update
 *  (voice-reflect-feed.js); 'C' and 'off' give it nothing. */
let _feedLab = 'off';
/** The call's provider name from the session answer (for the spoken routing log). */
let _providerName = '';
/** Settings > Voice "Say Acknowledged.": the clip plays when a line goes to Reflect. */
let _reflectAck = true;
/** The Overseer's audio is off for a line sent to Reflect (one turn). */
let _routeMuted = false;
/** The "Acknowledged." clip's audio element, made at the call's start. */
let _ackAudio = null;
/** The user's treatment of weblab voice-hold: 'C' or 'T1' (the server
 *  sends it with the session; T1 is auto hold and the indicator). */
let _holdLab = 'C';
/** The user's treatment of weblab voice-unread-reminder: 'C', 'T1', 'T2',
 *  'T3' or 'T4' (the server sends it with the session). */
let _unreadLab = 'C';
/** The call's unread reminder (voice-unread-reminder.js); null under C. */
let _unread = null;
/** The reporter of this page's call state for the other panes (weblab
 *  voice-multi-pane, POST /voice/session/state; voice-call-report.js);
 *  made below, after the engine state exists. */
let _callReporter = null;
/** The user's treatment of weblab voice-music-react: 'C' or 'T1'. Read
 *  by the React page, which plugs voice-music.js in under T1. */
let _musicLab = 'C';
/** The user's treatment of weblab voice-music-duck: 'T1' lowers the music
 *  while anyone talks instead of pausing it. */
let _musicDuckLab = 'C';
/** The user's treatment of weblab voice-go-to: 'T1' opens a dashboard page
 *  when the originator says "go to <page>" and offers the go_to_page tool;
 *  under 'C' neither does anything. */
let _goToLab = 'C';
/** The server's count of asks its tools started for this call, as last
 *  read from the heartbeat. */
let _serverAsksSeen = 0;
/** When this page last picked up an ask the server started (ms). */
let _serverAskAt = 0;
/** Job chips, one per ask: askId -> {id, text, request, status, elapsed,
 *  addenda, steps, update}, in insertion order. `request` is the ask's
 *  words in full; `steps` and `update` are the running fork's tool calls
 *  and its latest update ({n, at, text, done, found} or null). An
 *  addendum has no chip of its own: it is a part of its ask's chip
 *  (FR33). */
const _chips = new Map();
/** What each chip is made of: askId -> Map<jobId, {text, status, elapsed}>,
 *  the ask's own job and the jobs of its addenda that a poll reported. */
const _chipParts = new Map();
/** _chips as an array; a new array only when a chip changes. */
let _jobsList = Object.freeze([]);
/**
 * Transcript entries, append-only, except that a tentative row (partial:
 * true, a reply still being spoken) is replaced in place, same seq, as
 * its text grows and once more when the final text arrives.
 */
let _transcript = [];
let _seq = 0;
/** The To chip: where typed lines go with no @reflect ('overseer' or 'reflect'). */
let _to = 'overseer';
/** Tentative rows by the adapter's line id: id -> seq. */
const _partialRows = new Map();
/**
 * Finished Overseer rows by line id (the last 50), so a correction (the
 * reply was cut short) can set the row to what was actually spoken.
 */
const _lineRows = new Map();
/**
 * Lines whose final text has arrived but is not all spoken yet: id ->
 * final text. Their row stays tentative and grows with what is spoken;
 * a part equal to the final text ends it (agent_text `shown`).
 */
const _revealing = new Map();
let _error = null;
/** The mic is flat: the page says so and holds read-outs (voice-mic-watch.js). */
let _micStall = false;
let _snapshot = null;
// Weblab voice-multi-pane: the call another pane holds, as the poll last
// said it (design overseer-multi-pane-call-sync, section 5.4). Null while
// there is none or while this pane has a call of its own.
let _remote = null;
let _remoteKey = '';
/** session id of an ended call whose "Call ended" caption has run its 4 s. */
let _remoteDismissed = '';
let _remoteEndTimer = null;
/** How long a mirror pane says "Call ended" (ms). */
const REMOTE_ENDED_MS = 4000;
const _listeners = new Set();

/** States the pill shows even while muted (voice-bar.js MUTE_KEEPS). */
const _MUTE_KEEPS = new Set(['off', 'connecting', 'busy']);

/** The state the pill shows: 'muted' over call states while muted. */
function _shownState() {
  return (_muted && !_MUTE_KEEPS.has(_state)) ? 'muted' : _state;
}

function _emit() {
  _snapshot = null;
  const snap = getSnapshot();
  for (const fn of Array.from(_listeners)) {
    try { fn(snap); } catch (err) { console.error('[voice] view error', err); }
  }
  if (_callReporter) _callReporter.note();
}

/** The hold's state for the snapshot; empty before the hold exists. */
function _holdView() {
  try {
    return { held: _hold.isHeld(), reason: _hold.reason() };
  } catch (_) {
    return { held: false, reason: '' };
  }
}

/** The engine's state, frozen. Same object until the next change. */
export function getSnapshot() {
  if (_snapshot) return _snapshot;
  _snapshot = Object.freeze({
    state: _state,
    connecting: _connecting,
    connectPhase: _connecting ? _connectPhase : null,
    live: _live,
    muted: _muted,
    soundMuted: _soundMuted,
    held: _holdView().held,
    heldReason: _holdView().reason,
    holdLab: _holdLab,
    textPending: _textPending > 0,
    micActive: _micActive,
    micStall: _micStall,
    sessionId: _session ? _serverSessionId : null,
    jobs: _jobsList,
    transcript: _transcript,
    error: _error,
    asks: getJobLedger(),
    to: _to,
    remote: _remoteView(),
    // The page runs go commands for this user (weblabs voice-go-to and
    // voice-page-actions both T1): the tip and the suggestion chips show.
    pageActs: _goToLab === 'T1' && _pageActionsLab === 'T1',
    reflectUsed: _transcript.some(e => e.kind === 'row' && e.role === REFLECT_ROLE),
  });
  return _snapshot;
}

/** Call fn(snapshot) after every change. Returns an unsubscribe function. */
export function subscribe(fn) {
  _listeners.add(fn);
  return () => _listeners.delete(fn);
}

function _setState(s) {
  // Her last words reach the recognizer after she stops (_overseerSpeaking).
  if (_state === 'speaking' && s !== 'speaking') _speakingUntil = _now() + ECHO_TAIL_MS;
  _state = s;
  if (s === 'speaking') _reflectSpeech.interrupt();   // the Overseer comes first
  _emit();
}
function _setConnectPhase(phase) {
  if (_connectPhase === phase) return;
  _connectPhase = phase;
  _emit();
}
function _setMicActive(on) { _micActive = !!on; _emit(); }

/** Live or not. Ending the call also clears the mute. */
function _setLive(on) {
  _live = !!on;
  if (!_live) _muted = false;
  _emit();
}

/**
 * Add a transcript row. `ref` is a short line shown above the text: the
 * ask an addendum was added to, or the addendum a reply answers. `ask`
 * is the words of the ask a reflect result answers. `at` is when the
 * row was added (ISO). `extra.typed` marks a line the originator typed;
 * `extra.askId` is the ask a sent, added or reflect row belongs to (its
 * "Ask" link). Returns the row's seq (nothing when it was already drawn).
 */
function _row(role, text, ref = '', ask = '', extra = null) {
  // Steps of the turn before belong above the originator's next line.
  if (role === 'you') _steps.flush();
  // The mirror already drew this row from the record: it is the same row.
  if ((role === 'reflect' || role === 'addendum') && _pairCopy(role, text, true)) return;
  const entry = { seq: ++_seq, kind: 'row', role, text,
    at: (extra && extra.at) || new Date().toISOString() };
  if (ref) entry.ref = ref;
  if (ask) entry.ask = ask;
  // A line the originator typed, not said: the view marks it.
  if (extra && extra.typed) entry.typed = true;
  if (extra && extra.askId) entry.askId = extra.askId;
  _transcript = [..._transcript, Object.freeze(entry)];
  _emit();
  // The record holds a handoff this page drew too: the mirror skips that copy.
  if (role === 'handoff') _mirror.noteOwnHandoff(text);
  if (role === 'reflect' || role === 'addendum') _recordDisplay(role, text, ref, ask, entry.askId);
  return entry.seq;
}

/** Put the ask's id on the "Sent to reflect" row drawn before the server answered. */
function _setAskId(seq, askId) {
  const entry = _transcript.find(e => e.seq === seq);
  if (entry && askId) _replaceRow(seq, { ...entry, askId });
}

/**
 * An addendum or a reflect result can reach a pane twice: from the job
 * poll (a pane that made the ask) and from the record's live feed (the
 * mirror). The two copies are one row. Seqs of entries already paired
 * with their other copy are kept here, so two rows with the same words
 * pair one to one. `fromPoll` is true when the caller is the job poll
 * about to draw: it finds a mirrored entry. False when the mirror is
 * about to draw: it finds a poll's entry. True when a match was found
 * and consumed, and the caller then draws nothing.
 */
const _pairedSeqs = new Set();
function _pairCopy(role, text, fromPoll) {
  const hit = _transcript.find(e => e.kind === 'row' && e.role === role && e.text === text
    && !_pairedSeqs.has(e.seq) && !e.restored && !!e.mirrored === fromPoll);
  if (!hit) return false;
  _pairedSeqs.add(hit.seq);
  return true;
}

/**
 * Tell the server a row this page drew that it cannot see itself (a
 * reflect result, an addendum), so a refresh draws it again, word for
 * word. The server keeps one copy however many tabs send it. A failure
 * leaves the row on screen and is not retried.
 */
function _recordDisplay(role, text, ref, ask, askId) {
  try {
    const sent = fetch('/voice/display', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role, text, ref: ref || '', ask: ask || '', ask_id: askId || '' }),
    });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  } catch (_) { /* not recorded */ }
}

/**
 * Tell the server a line the originator typed during a call, so every other
 * pane draws it as a "You" row and a refresh draws it again. The row carries
 * this page's id, so this page's own mirror does not draw it a second time.
 * A failure leaves the row on screen and is not retried.
 */
function _recordTypedLine(text) {
  try {
    const sent = fetch('/voice/display', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role: 'you', text, typed: true, page: _pageId,
        id: Date.now().toString(36) + '-' + (++_seq) }),
    });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  } catch (_) { /* not recorded */ }
}

let _restoredOnce = false;
// The restore of this page load, so late results wait for it (they must
// know which results the restored chat already shows).
let _restorePromise = null;
/**
 * Once per page load: put the context window's rows (GET /voice/context)
 * at the top of the transcript, marked restored, with one divider entry
 * after them whose `at` is the newest row's time. The rows are older
 * than anything this page has drawn, so they go first.
 */
function _restoreTranscript() {
  if (_restoredOnce) return _restorePromise || Promise.resolve();
  _restoredOnce = true;
  _restorePromise = _doRestoreTranscript();
  return _restorePromise;
}
async function _doRestoreTranscript() {
  // The cursor of the same read (weblab voice-multi-pane): the mirror
  // polls from there, so no row is missed or drawn twice.
  let cursor = '';
  try {
    const r = await fetch('/voice/context');
    if (!r || !r.ok) return;
    const data = await r.json();
    if (data && typeof data.cursor === 'string') cursor = data.cursor;
    const rows = Array.isArray(data && data.rows) ? data.rows : [];
    const good = rows.filter(row => row && typeof row.text === 'string'
      && typeof row.role === 'string' && typeof row.at === 'string');
    if (!good.length) return;
    _insertRestored(good.map(row => {
      // A spoken line that went to Reflect shows as "@reflect ..." after a
      // reload too; the turn log keeps the raw words. Not gated on the arm:
      // the page restores before the call's session answer says which arm.
      const shown = row.role === 'you' && !row.typed ? spokenDisplay(row.text) : row.text;
      const entry = { kind: 'row', role: row.role, text: shown, at: row.at };
      if (typeof row.ref === 'string' && row.ref) entry.ref = row.ref;
      if (typeof row.ask === 'string' && row.ask) entry.ask = row.ask;
      if (typeof row.ask_id === 'string' && row.ask_id) entry.askId = row.ask_id;
      if (row.typed) entry.typed = true;
      if (typeof row.turn === 'string' && row.turn) { entry.turn = row.turn; entry.to = 'reflect'; }
      if (row.role === STEPS_ROLE) { entry.text = ''; entry.steps = parseSteps(row.text); }
      return entry;
    }));
  } finally {
    _mirror.setCursor(cursor);
  }
}

/**
 * Put rows of earlier page loads at the top of the transcript, oldest
 * first by their time, marked restored, with one divider after them
 * whose `at` is the newest one's time. Two sources call it (the Overseer
 * chat's record and the Reflect chat's turns), so it merges with the rows
 * already restored. Returns the new rows' seqs, in the order given.
 */
function _insertRestored(entries) {
  const made = entries.map(e => Object.freeze({ ...e, seq: ++_seq, restored: true }));
  const before = _transcript.filter(e => e.kind === 'row' && e.restored);
  const rest = _transcript.filter(e => !(e.kind === 'row' && e.restored) && e.kind !== 'divider');
  const all = [...before, ...made].sort((a, b) => {
    const x = Date.parse(a.at);
    const y = Date.parse(b.at);
    return (Number.isNaN(x) || Number.isNaN(y)) ? 0 : x - y;
  });
  if (!all.length) return [];
  const divider = Object.freeze({ seq: ++_seq, kind: 'divider', at: all[all.length - 1].at });
  _transcript = [...all, divider, ...rest];
  _emit();
  return made.map(e => e.seq);
}

/** Replace the entry with this seq; false when it is not there. */
function _replaceRow(seq, entry) {
  const i = _transcript.findIndex(e => e.seq === seq);
  if (i < 0) return false;
  const next = _transcript.slice();
  next[i] = Object.freeze(entry);
  _transcript = next;
  _emit();
  return true;
}

/** Add a finished row of any shape, with its own fields; returns its seq. */
function _addEntry(entry) {
  const e = Object.freeze({ ...entry, seq: ++_seq });
  _transcript = [..._transcript, e];
  _emit();
  return e.seq;
}

/** Add a finished row at a place in the transcript; returns its seq. */
function _insertEntryAt(index, entry) {
  const e = Object.freeze({ ...entry, seq: ++_seq });
  _transcript = [..._transcript.slice(0, index), e, ..._transcript.slice(index)];
  _emit();
  return e.seq;
}

/** Hypermock cards in the chat (voice-hypermock.js): widgets inline, pages as links. */
const _mocks = createHypermockFeed({
  addRow: _addEntry,
  replaceRow: (seq, entry) => _replaceRow(seq, entry),
  live: () => !!_session,
});

/** The tool calls behind the Overseer's replies (voice-steps.js). */
const _steps = createStepCollector({
  addRow: _addEntry,
  replaceRow: (seq, entry) => _replaceRow(seq, entry),
  record: _recordSteps,
  details: () => pendingSteps(_serverSessionId),
});

/** Keep a steps row, so a reload and other panes draw it too. */
function _recordSteps(steps, at) {
  try {
    const sent = fetch('/voice/display', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role: STEPS_ROLE, steps, at, page: _pageId,
        id: Date.now().toString(36) + '-' + (++_seq) }),
    });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  } catch (_) { /* not recorded */ }
}

/**
 * @reflect: typed lines to the dedicated Reflect control session
 * (voice-reflect.js, reflect_chat.py). Never an ask: nothing here goes to
 * the job store, the ask ledger or the model that speaks.
 */
const _reflect = createReflectChat({
  addRow: _addEntry,
  replaceRow: (seq, entry) => _replaceRow(seq, entry),
  addAfter: (seq, entry) => {
    const i = _transcript.findIndex(e => e.seq === seq);
    return i < 0 ? _addEntry(entry) : _insertEntryAt(i + 1, entry);
  },
  // How long this device waited for a send, in the voice event log (the server logs its own steps).
  report: (info) => {
    const ua = typeof navigator === 'object' && navigator ? String(navigator.userAgent || '') : '';
    const sent = fetch('/voice/music/log', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ at: new Date().toISOString(), type: 'reflect_send', ...info, ua }), keepalive: true });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  },
  addRestored: _insertRestored,
  restoredTurns: () => new Set(_transcript
    .filter(e => e.kind === 'row' && e.restored && e.role === 'you' && e.turn).map(e => e.turn)),
  get pageId() { return _pageId; },   // declared further down; read when a line is sent
  problem: (text) => _row('correction', text),
  speak: (turn, arm) => _reflectSpeech.speak(turn, arm),
  chime: () => _reflectSpeech.chime(),
  live: () => !!_session,
  accepted: (turn) => _feed.typed(turn),
  finished: (turn, info) => _feed.finished(turn, info),
});

/**
 * The Overseer sees the Reflect chat (weblab voice-reflect-to-overseer, voice-reflect-feed.js): each
 * exchange that ends on a call goes to the Overseer's model as a background note that starts no turn.
 */
const _feed = createReflectFeed({
  mode: () => _feedLab,
  live: () => !!_session,
  // Arm T2: a Reflect reply waits in the turn queue for a pause, like a track update.
  queue: (item) => _queue.enqueue(item),
  send: (text) => { if (!_session) return false; _session.send_context(text); return true; },
  seen: (ids) => {
    fetch('/voice/reflect/feed-seen', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids }) }).catch(() => {});
  },
  pending: async () => {
    const r = await fetch('/voice/reflect/feed-pending');
    const data = r && r.ok ? await r.json() : null;
    return data && Array.isArray(data.turns) ? data.turns : [];
  },
});

/**
 * Reflect's replies read aloud (voice-reflect-speech.js): a line spoken on a
 * call that Reflect answered with a SPOKEN: line. Plays apart from the call's
 * audio; the mic is off while it plays; the Overseer speaking stops it.
 */
const _reflectSpeech = createReflectSpeaker({
  setMic: (on) => {
    const s = _session;
    if (!s) return;
    if (on && _muted) return;   // the originator's own mute stays
    s.set_mic(on);
  },
  overseerSpeaking: () => _state === 'speaking',
  inputLevel: () => { try { return _session ? _session.input_level() : 0; } catch (_) { return 0; } },
  log: (rec) => _logSpoken(rec),
  onState: (turnId, state, arm) => {
    _reflect.setVoice(turnId, state);
    // T2 keeps the mic on so the originator can cut Reflect off; the call's model may then hear Reflect's own
    // voice back. Tell it so it does not answer it.
    if (state === 'speaking' && arm === 'T2' && _session) {
      try {
        _session.send_context("[reflect is reading its answer aloud on this call. Speech you hear now may be "
          + "reflect's own voice coming back through the microphone, not the originator. Do not answer it.]");
      } catch (_) { /* ignore */ }
    }
  },
});

/** The Retry button on a typed line that was not sent to reflect. */
export function retryReflectLine(seq) { return _reflect.retry(seq); }

/** The Convert to ask button on a running Reflect row: '' or why it did not move. */
export function convertReflectTurn(turn) { return _reflect.convert(turn); }

/** The Stop button on a Reflect row that is being read aloud. */
export function stopReflectSpeech() { _reflectSpeech.stop(); }

/**
 * Spoken "at reflect" (weblab voice-spoken-reflect, voice-spoken-reflect.js):
 * the page routes the line, mutes the Overseer for that turn and plays the
 * cached "Acknowledged." clip. Nothing here asks the Overseer's model.
 */
const _spoken = createSpokenReflect({
  mode: () => _spokenLab,
  ackOn: () => _reflectAck,
  provider: () => _providerName || '',
  send: (text, opts) => _reflect.send(text, opts),
  mute: (on) => { _routeMuted = !!on; _applyOutput(); },
  context: (text) => { try { if (_session) _session.send_context(text); } catch (_) { /* ignore */ } },
  playAck: () => _playAck(),
  log: (rec) => _logSpoken(rec),
  // The server's ask tools refuse while a routed line is open (reflect_voice.py).
  routed: (on) => _postRouted(on),
});

/** Tell the server a routed line of this call is open (on) or over (off); never throws. */
function _postRouted(on) {
  try {
    if (!_serverSessionId) return;
    const sent = fetch('/voice/reflect/routed', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ voice_session_id: _serverSessionId, on: !!on }),
    });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  } catch (_) { /* the page tools still refuse */ }
}

/** One measurement line for the spoken routing log; never throws. */
function _logSpoken(rec) {
  try {
    const sent = fetch('/voice/reflect/spoken-log', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(rec),
    });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  } catch (_) { /* not logged */ }
}

/** Make the clip's audio element at the call's start, while the tap is fresh. */
function _prepareAck() {
  _ackAudio = null;
  // The clip belongs to arms T1, T2 and T3; C routes the line and says nothing.
  if (!['T1', 'T2', 'T3'].includes(_spokenLab) || !_reflectAck || typeof Audio === 'undefined') return;
  try {
    const a = new Audio('/voice/reflect/ack.mp3');
    a.preload = 'auto';
    _ackAudio = a;
  } catch (_) { _ackAudio = null; }
}

/** Play "Acknowledged." once, with the mic off while it plays so the clip is not heard as speech. */
function _playAck() {
  const a = _ackAudio;
  if (!a) return Promise.reject(new Error('no clip'));
  const micOff = !!_session && !_muted;
  if (micOff) { try { _session.set_mic(false); } catch (_) { /* ignore */ } }
  _ackPlaying = true;
  return new Promise((resolve, reject) => {
    let over = false;
    const finish = (err) => {
      if (over) return;
      over = true;
      clearTimeout(guard);
      _ackPlaying = false;
      _ackEndedAt = _now();
      if (micOff && _session && !_muted) { try { _session.set_mic(true); } catch (_) { /* ignore */ } }
      if (err) reject(err); else resolve();
    };
    const guard = setTimeout(() => finish(null), 6000);
    a.onended = () => finish(null);
    a.onerror = () => finish(new Error('the clip did not load'));
    try {
      a.currentTime = 0;
      const p = a.play();
      if (p && typeof p.catch === 'function') p.catch((err) => finish(err));
    } catch (err) { finish(err); }
  });
}

/** The To chip: where a typed line goes when it has no @reflect. */
export function setTo(to) {
  const next = to === 'reflect' ? 'reflect' : 'overseer';
  if (next === _to) return;
  _to = next;
  _emit();
}

/**
 * A reply still being spoken: draw it now as a tentative row and grow
 * that row as more text arrives (the provider sends the whole text so
 * far each time).
 */
function _partialRow(id, role, text) {
  const seq = _partialRows.get(id);
  if (seq !== undefined) {
    const old = _transcript.find(e => e.seq === seq);
    if (old && old.text === text) return;
    if (_replaceRow(seq, { seq, kind: 'row', role, text, partial: true })) return;
  }
  const entry = { seq: ++_seq, kind: 'row', role, text, partial: true };
  _partialRows.set(id, entry.seq);
  _transcript = [..._transcript, Object.freeze(entry)];
  _emit();
}

/**
 * The final text of a row: it takes the place of the tentative row of
 * the same line, if there is one, so the row does not move below rows
 * that arrived while it was spoken. Otherwise a new row.
 */
function _finalRow(id, role, text, shown) {
  const hasId = id !== undefined && id !== null;
  if (hasId && typeof shown === 'string' && shown !== text) {
    _revealing.set(id, text);
    if (shown) {
      _partialRow(id, role, shown);
      if (role === 'overseer') _agentWordsReporter.report(shown);
    }
    return;
  }
  if (hasId) _revealing.delete(id);
  // The words the other panes grow the row from end at the whole text.
  if (role === 'overseer') _agentWordsReporter.report(text);
  const seq = hasId ? _partialRows.get(id) : undefined;
  if (seq !== undefined) {
    _partialRows.delete(id);
    if (_replaceRow(seq, { seq, kind: 'row', role, text })) {
      _noteLineRow(id, seq);
      if (role === 'overseer') _noteOverseerFinal();
      return;
    }
  }
  _row(role, text);
  if (hasId) _noteLineRow(id, _seq);
  if (role === 'overseer') _noteOverseerFinal();
}

/**
 * Links the Overseer posted (post_link). They sit under its answer, so a
 * row of links waits for the next final Overseer row and is drawn after
 * it. When no answer comes, it is drawn after LINKS_WAIT_MS anyway.
 */
const LINKS_WAIT_MS = 12000;
/** A pane that only follows the record waits less: the answer's row is already written. */
const MIRROR_LINKS_WAIT_MS = 5000;
let _heldLinks = [];
let _heldLinksTimer = null;
// How many final Overseer rows this page has drawn, and when the last one was. A link row that arrives after its
// answer was already drawn has nothing to wait for (bug 9b5d141f: the link showed 8 to 17 seconds late).
let _overseerFinals = 0;
let _lastOverseerFinalMs = 0;
const ANSWER_JUST_DRAWN_MS = 1500;
function _noteOverseerFinal() {
  _overseerFinals += 1;
  _lastOverseerFinalMs = Date.now();
  // The reply's tool steps sit right under it, above any links.
  _steps.flush(true);
  if (_heldLinks.length) _flushLinks();
}
function _queueLinks(text, waitMs = LINKS_WAIT_MS) {
  if (typeof text !== 'string' || !text.trim()) return;
  _heldLinks.push(text);
  if (waitMs <= 0) { _flushLinks(); return; }
  if (_heldLinksTimer === null) _heldLinksTimer = setTimeout(_flushLinks, waitMs);
}
function _flushLinks() {
  if (_heldLinksTimer !== null) { clearTimeout(_heldLinksTimer); _heldLinksTimer = null; }
  const rows = _heldLinks;
  _heldLinks = [];
  for (const text of rows) {
    _addEntry({ kind: 'row', role: 'links', text, at: new Date().toISOString() });
  }
}

function _noteLineRow(id, seq) {
  _lineRows.set(id, seq);
  if (_lineRows.size > 50) _lineRows.delete(_lineRows.keys().next().value);
}

/**
 * The reply of line `id` was cut short: its row shows the corrected
 * text, what was spoken before the cut. A tentative row of the line
 * becomes final with that text.
 */
function _correctRow(id, text) {
  if (id === undefined || id === null || !text) return;
  _revealing.delete(id);
  let seq = _lineRows.get(id);
  if (seq === undefined && _partialRows.has(id)) {
    seq = _partialRows.get(id);
    _partialRows.delete(id);
    _noteLineRow(id, seq);
  }
  if (seq === undefined) return;
  const old = _transcript.find(e => e.seq === seq);
  if (!old || (old.text === text && !old.partial)) return;
  _replaceRow(seq, { seq, kind: 'row', role: old.role, text });
}

/** The call ended mid-reply: what was drawn stays, as a finished row. */
function _settlePartialRows() {
  for (const seq of _partialRows.values()) {
    const old = _transcript.find(e => e.seq === seq);
    if (old) {
      _replaceRow(seq, { seq, kind: 'row', role: old.role, text: old.text });
      // The other panes close the reply's row at what was said.
      if (old.role === 'overseer' && old.text) _agentWordsReporter.report(old.text, true);
    }
  }
  _partialRows.clear();
  _revealing.clear();
}

// ── Live words: the originator's row while they speak ────────────────
// The provider sends the user's words once, when the turn ends. During a
// call the browser's own recognizer (voice-live-words.js) draws them as
// a tentative "you" row first; the provider's final words replace that
// row in place, so a turn shows once (originator request 50254e6d).

/** A live row with no new words for this long, and no final words from
 *  the provider, was speech the provider did not take: it goes. */
const LIVE_ROW_TTL_MS = 8000;
let _liveTurn = 0;
let _liveTimer = null;
/** The page's choice for live words: 'on', 'off' or 'auto' (desktop
 *  Chromium only). The view sets it (setLiveWords). */
let _liveWordsPref = 'auto';
const _liveWords = new LiveWords({
  onWords: (text) => _onLiveWords(text),
  isEcho: (seg) => _isEcho(seg),
  log: (kind, data) => turnLogEvent(kind, data),
  verbose: () => _hold.isHeld(),
});

// Phone live words (weblab voice-multi-pane, unit LW1): where the browser
// recognizer is off (iPhone, Android), the call's own mic stream goes to
// realtime Scribe and its phrases come back as the same live words. The
// server mints the token (the API key stays there) and charges one block
// of ten minutes per token against the day's cap; a refusal turns it off.
let _scribeTerms = [];   // the shared voice vocabulary, sent with each token
async function _scribeToken() {
  try {
    const r = await fetch('/voice/scribe/token', { method: 'POST',
      headers: { 'Content-Type': 'application/json' }, body: '{}' });
    // 4xx (not in the weblab, the day's cap reached) is a refusal: null,
    // and live words stay off for the call. A 5xx or a network failure
    // throws, and the words try again after a backoff.
    if (r.status >= 500) throw new Error('scribe token ' + r.status);
    if (!r.ok) return null;
    const d = await r.json();
    _scribeTerms = d && Array.isArray(d.keyterms) ? d.keyterms : [];
    return d && typeof d.token === 'string' && d.token ? d.token : null;
  } catch (e) { throw e || new Error('scribe token failed'); }
}
const _scribe = new ScribeWords({
  getToken: () => _scribeToken(),
  getKeyterms: () => _scribeTerms,
  openSocket: (url) => new WebSocket(url),
  onWords: (text) => _onLiveWords(text),
  isEcho: (seg) => _isEcho(seg),
  log: (kind, data) => turnLogEvent(kind, data),
});

/** Scribe words run on a call of the weblab where the browser's own
 *  recognizer does not (desktop Chromium keeps its free recognizer). */
function _scribeAllowed() {
  return _multiPaneLab === 'T1' && !liveWordsAllowed(_liveWordsPref);
}
function _scribeStart() {
  if (_live && _scribeAllowed() && !_scribe.on) _scribe.start();
}

/** The provider's final words, or the end of a live row: the next turn
 *  starts empty in both word sources. */
function _wordsTurnDone() {
  _liveWords.turnDone();
  _scribe.turnDone();
}

function _liveKey() { return 'you-live-' + _liveTurn; }

// ── Echo: the Overseer heard through the speakers ───────────────────
// The browser's recognizer listens to the raw microphone, with none of
// the call's echo cancellation, so on speakers it hears the Overseer
// (bug 633941b8, 2026-12-20: a "You" row held her greeting and her next
// reply). Every line she says is kept here for ECHO_WINDOW_MS, in full,
// as soon as its text arrives: a row's shown text can lag her audio, and
// her last two rows were not enough when a turn ran over several lines.

/** How long a line the Overseer said counts as what the mic may hear. */
export const ECHO_WINDOW_MS = 90000;
/** After she stops, the recognizer's late results still count as hers. */
export const ECHO_TAIL_MS = 2500;
/** id -> {text, at}; a line without an id gets its own key. */
const _overseerSaid = new Map();
let _saidSeq = 0;
let _speakingUntil = 0;

/** The Overseer said (or is saying) `text` on line `id`. */
function _noteSaid(id, text) {
  if (!text) return;
  const key = (id === undefined || id === null) ? 'said-' + (++_saidSeq) : 'line-' + id;
  const old = _overseerSaid.get(key);
  // Parts grow a line; a correction cuts it. Keep the longest seen.
  const keep = old && old.text.length > text.length ? old.text : text;
  _overseerSaid.delete(key);
  _overseerSaid.set(key, { text: keep, at: _now() });
}

/** What the Overseer has said within ECHO_WINDOW_MS, joined. */
function _overseerRecent() {
  const since = _now() - ECHO_WINDOW_MS;
  const out = [];
  for (const [key, line] of _overseerSaid) {
    if (line.at < since) _overseerSaid.delete(key);
    else out.push(line.text);
  }
  return out.join(' ');
}

/** True while she speaks, and for ECHO_TAIL_MS after. */
function _overseerSpeaking() {
  return _state === 'speaking' || _now() < _speakingUntil;
}

function _isEcho(seg) {
  return _isAckClip(seg) || echoOf(seg, _overseerRecent(), _overseerSpeaking());
}

// ── The "Acknowledged." clip heard through the speakers ─────────────
// _playAck() turns the call's mic off while the clip plays, but the
// browser's recognizer has its own microphone stream and hears the clip
// like any sound. Its "Acknowledged" was drawn as a live "you" row that
// went away 8 seconds later, when no final words followed (originator bug
// 2026-12-22). A line that is only that word, while the clip plays and
// for ACK_TAIL_MS after, is the clip: no row, live or final. Any other
// words are the originator's and are drawn.

/** After the clip ends, the recognizer's late results still count as the clip. */
export const ACK_TAIL_MS = 3000;
let _ackPlaying = false;
let _ackEndedAt = 0;

function _inAckWindow() {
  return _ackPlaying || (_ackEndedAt > 0 && _now() - _ackEndedAt < ACK_TAIL_MS);
}

/** True when `text` is only the clip's word, heard while the clip plays or just after. */
function _isAckClip(text) {
  if (!_inAckWindow()) return false;
  const words = String(text == null ? '' : text).toLowerCase().match(/[a-z0-9']+/g) || [];
  return words.length > 0 && words.every(w => w === 'acknowledged' || w === 'acknowledge');
}

function _onLiveWords(text) {
  if (!_live || _muted || !_session) return;
  // Every segment of the turn was the Overseer's own voice: no row.
  if (!text) { _dropLiveRow(); return; }
  _wordsReporter.report(text);
  // Words that already start with "at reflect" are drawn as "@reflect ..."
  // while the originator is still talking (only when the weblab routes).
  _partialRow(_liveKey(), 'you', _spokenOn() ? spokenDisplay(text) : text);
  clearTimeout(_liveTimer);
  _liveTimer = setTimeout(() => { _dropLiveRow(); _wordsTurnDone(); }, LIVE_ROW_TTL_MS);
}

/** Take the live row away, if there is one; the next turn gets a new one. */
function _dropLiveRow() {
  clearTimeout(_liveTimer);
  _liveTimer = null;
  _wordsReporter.report('');
  const key = _liveKey();
  const seq = _partialRows.get(key);
  _liveTurn++;
  if (seq === undefined) return;
  _partialRows.delete(key);
  const next = _transcript.filter(e => e.seq !== seq);
  if (next.length === _transcript.length) return;
  _transcript = next;
  _emit();
}

/**
 * The provider's final words of the originator's turn: they take the
 * place of the live row. False when there was no live row to take.
 */
function _takeLiveRow(text) {
  clearTimeout(_liveTimer);
  _liveTimer = null;
  const key = _liveKey();
  const seq = _partialRows.get(key);
  _liveTurn++;
  _wordsTurnDone();
  if (seq === undefined) return false;
  _partialRows.delete(key);
  return _replaceRow(seq, { seq, kind: 'row', role: 'you', text, at: new Date().toISOString() });
}

/**
 * A spoken line for Reflect: its live row (if any) becomes the line
 * without "at reflect", marked as sent to Reflect. False when there was
 * no live row, so the Reflect chat draws the row.
 */
function _takeLiveRowAsReflect(text) {
  clearTimeout(_liveTimer);
  _liveTimer = null;
  const key = _liveKey();
  const seq = _partialRows.get(key);
  _liveTurn++;
  _wordsTurnDone();
  if (seq === undefined) return false;
  _partialRows.delete(key);
  const m = matchSpoken(text);
  return _replaceRow(seq, { seq, kind: 'row', role: 'you', text: m ? atReflect(m.text) : text, at: new Date().toISOString() });
}

/** Set the page's choice for live words, for the next call. */
export function setLiveWords(pref) {
  _liveWordsPref = pref === 'on' || pref === 'off' ? pref : 'auto';
}

/** The call ended: stop listening and drop the live row. */
function _stopLiveWords() {
  _liveWords.stop();
  _scribe.stop();
  _dropLiveRow();
}

function _landed(items, meta) {
  if (!items || items.length === 0) return;
  _transcript = [..._transcript, Object.freeze({ seq: ++_seq, kind: 'landed', items, meta })];
  _emit();
}

/** An error for the view to show; durationMs 0 keeps it up. */
function _showError(msg, durationMs = 6000) {
  _error = Object.freeze({ seq: ++_seq, message: msg, durationMs });
  _emit();
}

/** A note for the view to show in the error's place, drawn as plain
 *  status, not as a failure (tone 'note'). */
function _showNote(msg, durationMs = 8000) {
  _error = Object.freeze({ seq: ++_seq, message: msg, durationMs, tone: 'note' });
  _emit();
}

/** What a page says when the user started a call on another page and
 *  the server took the call over (one session per user, question 287). */
export const MOVED_NOTE = 'This call moved to another device or tab.';

/** The id of the ask a job belongs to: its own, or its parent's. */
function _askIdOf(jobId) {
  const entry = _jobLedger.get(jobId);
  return (entry && entry.parent) || jobId;
}

/** Rebuild the chip of one ask from its parts, or drop it. */
function _rebuildChip(askId) {
  const parts = _chipParts.get(askId);
  if (!parts || parts.size === 0) {
    _chipParts.delete(askId);
    _chips.delete(askId);
  } else {
    const all = Array.from(parts.values());
    const running = all.filter(p => p.status === 'running');
    const ask = _jobLedger.get(askId);
    const own = parts.get(askId);
    const sample = _jobLedger.get(parts.keys().next().value);
    const text = (ask && ask.request) || (own && own.text) ||
      (sample && sample.parentText) || all[0].text;
    let elapsed = null;
    for (const p of running) {
      if (typeof p.elapsed === 'number') elapsed = Math.max(elapsed ?? 0, p.elapsed);
    }
    let addenda = 0;
    for (const j of _jobLedger.values()) if (j.parent === askId) addenda += 1;
    // The fork runs one job at a time: the ask, then each addendum. What
    // the chip opens is the running job's update, or the last job's.
    const shown = running.length ? running[running.length - 1] : all[all.length - 1];
    // The chip shows the ask's own title (an addendum's chip part has
    // none of its own worth showing), else the first line of its words.
    const title = (own && own.title) || '';
    _chips.set(askId, Object.freeze({
      id: askId,
      title,
      text: text.slice(0, 60),
      request: text,
      status: running.length ? 'running' : all[all.length - 1].status,
      elapsed,
      addenda,
      steps: shown.steps || 0,
      update: shown.update || null,
    }));
  }
  _jobsList = Object.freeze(Array.from(_chips.values()));
  _emit();
}

/** What a job poll shows, routed into engine state (voice-jobs.js sink). */
const _jobSink = {
  job(id, text, status, elapsed, more) {
    const askId = _askIdOf(id);
    let parts = _chipParts.get(askId);
    if (!parts) { parts = new Map(); _chipParts.set(askId, parts); }
    // A poll of a finished job carries no update: keep the last one seen.
    const before = parts.get(id);
    const steps = more ? (more.steps || 0) : ((before && before.steps) || 0);
    const update = more ? (more.update || null) : ((before && before.update) || null);
    // Re-insert so the part reported last is last.
    parts.delete(id);
    // The title Haiku wrote for the ask arrives after the first polls:
    // a later poll without one keeps the title already seen.
    const title = (more && more.title) || (before && before.title) || '';
    parts.set(id, { text, status, elapsed: elapsed ?? null, steps, update, title });
    // The ledger line of a running ask gives its latest update.
    const entry = _jobLedger.get(id);
    if (entry && update) entry.update = update.text || '';
    _rebuildChip(askId);
    // A running ask this call made may be spoken (voice-progress.js). An
    // addendum shares its ask's fork, so only the ask itself is spoken.
    if (status === 'running' && more && _session && entry && !entry.parent
        && _askedThisCall.has(id)) {
      _progress.onPoll(id, { request: entry.request, elapsedS: elapsed,
                             steps, update });
    }
  },
  clear(id) {
    const askId = _askIdOf(id);
    const parts = _chipParts.get(askId);
    if (!parts || !parts.delete(id)) return;
    _rebuildChip(askId);
  },
  row: _row,
};

// ── Music: optional, injected by the page ───────────────────────────
//
// Music is not part of the engine (design.dashboard-react-migration-
// music-exclusion). The legacy page passes voice-music.js through
// useMusic(); without it the music tools answer 'unavailable', since the
// Overseer agent declares them for every page.

const _unavailable = () => ({
  status: 'unavailable',
  message: 'Music is not available in this view. Say so in one sentence.',
});
const _NO_MUSIC = Object.freeze({
  attachFloor() {},
  play: _unavailable,
  pause: _unavailable,
  resume: _unavailable,
  stop: _unavailable,
  nowPlaying: _unavailable,
  setMusicLevel: _unavailable,
  onUserText() {},
  onInterruption() {},
  onSessionEnd() {},
  log() {},
  isPlaying: () => false,
  holdPause() {},
  holdResume() {},
  setDuck() {},
});
let _music = _NO_MUSIC;

/** Plug in music. Call once, before the first call starts. */
/** The named music's state, read by the page (a held Overseer may not call now_playing). */
export function musicState() {
  try { return _music.nowPlaying().state; } catch (_) { return null; }
}

/** The user's treatment of weblab voice-music-react: 'C' or 'T1'. */
export function musicLab() { return _musicLab; }

/** The user's treatment of weblab voice-music-duck: 'C' or 'T1'. */
export function musicDuckLab() { return _musicDuckLab; }

// ── Go to a page (weblab voice-go-to) ─────────────────────────────────
// The page gives the engine a navigator with useGoTo(): the pages it can
// open ({key, label, names}) and open(key, rest), which changes the page
// the way a tap in the nav bar does and returns {label}, or null when it
// cannot. The call, mic, music and transcript are the engine's and the
// app root's, so a page change touches none of them. Two ways in: the
// listener below (a spoken line that starts "go to <page>" opens the
// page at once; the Overseer is told in its prompt to stay silent) and
// the go_to_page tool (looser words, the Overseer says "Opening X").
// `rest` is whatever the originator said after the page name; no page
// action reads it yet, so it is passed to open() and the tool's say text
// names it as not done (unappliedSentence).
let _goTo = null;
// Weblab voice-page-actions (Threads MVP T4): under T1 the words after a
// page name, and the verbs show, filter, clear, open, close, next and
// previous, change the page in view through the navigator's act().
let _pageActionsLab = 'C';
// The last command the listener ran, so the page_do tool the Overseer
// calls for the same words returns it instead of running it again
// ("go next" must turn one page, not two).
let _lastGo = null;

/** The user's treatment of weblab voice-go-to: 'C' or 'T1'. */
export function goToLab() { return _goToLab; }

/** The user's treatment of weblab voice-page-actions: 'C' or 'T1'. */
export function pageActionsLab() { return _pageActionsLab; }

function _actsOn() {
  return _goToLab === 'T1' && _pageActionsLab === 'T1'
    && !!_goTo && typeof _goTo.act === 'function';
}

/** Plug in the navigator. Pass null to take it out. */
export function useGoTo(adapter) { _goTo = adapter || null; }

function _applySpoken(data) {
  const arm = data.voice_spoken_reflect;
  _spokenLab = arm === 'C' || arm === 'T1' || arm === 'T2' || arm === 'T3' ? arm : 'off';
  _reflectAck = data.reflect_ack !== false;
}

function _applyGoTo(data) {
  const before = _goToLab + _pageActionsLab;
  _goToLab = data.voice_go_to === 'T1' ? 'T1' : 'C';
  _pageActionsLab = data.voice_page_actions === 'T1' ? 'T1' : 'C';
  if (before !== _goToLab + _pageActionsLab) _emit();
}

/** Run one go command through the navigator and remember it for page_do. */
function _runGo(verb, rest, how) {
  let out = null;
  // `typed` and `call` let the shell refuse a reload that would end the call.
  try {
    out = _goTo.act({ verb, rest: rest || '', typed: how === 'typed' || how === 'chip', call: _state !== 'off' });
  } catch (_) { out = null; }
  if (!out) return { status: 'failed', say: "I couldn't do that." };
  // Not a go command after all ("go to the store"): the line goes on to the Overseer.
  if (out.status === 'pass') return { status: 'failed', say: '' };
  _lastGo = { key: verb + '|' + plainWords(rest || ''), out, at: Date.now() };
  turnLogEvent('page_do', { verb, rest: rest || '', how, status: out.status });
  return out;
}

/** Open a page by its key. Returns the tool's answer. */
function _openPage(key, rest, how) {
  if (_goToLab !== 'T1' || !_goTo) return { status: 'unavailable' };
  const page = (_goTo.pages || []).find((p) => p.key === key);
  if (!page) {
    return { status: 'unknown_page',
      pages: (_goTo.pages || []).map((p) => p.label) };
  }
  // Words after the page name that the page's descriptor can read are
  // applied in the one navigation, and the Overseer says what was done.
  const said = String(rest || '').trim();
  if (said && _actsOn()) {
    let out = null;
    try { out = _goTo.act({ verb: 'to', page: key, rest: said }); } catch (_) { out = null; }
    if (out && out.handled) {
      turnLogEvent('go_to_page', { page: key, how, rest: said, status: out.status });
      return { status: out.status === 'ok' ? 'opened' : out.status, page: page.label,
        say: out.say || ('Opening ' + page.label), applied: out.applied, dropped: out.dropped };
    }
  }
  let done = null;
  try { done = _goTo.open(key, rest || ''); } catch (_) { done = null; }
  if (!done) return { status: 'failed', page: page.label };
  turnLogEvent('go_to_page', { page: key, how, rest: rest || '' });
  const label = done.label || page.label;
  const left = String(rest || '').trim();
  // Words after the page name that no page action applies yet are said
  // out loud, never dropped (originator bug 63a15f22, 2026-12-21). The
  // page-action resolver (Threads MVP T4) will apply them and clear this.
  if (left) {
    return { status: 'opened', page: label, unapplied: left,
      say: 'Opening ' + label + '. ' + unappliedSentence(left) };
  }
  return { status: 'opened', page: label, say: 'Opening ' + label };
}

/** The sentence that says an asked-for page action was not done. */
export function unappliedSentence(rest) {
  return /\b(filter|only|just|show|sort)\b/i.test(rest)
    ? "I can't filter by voice yet."
    : "I can't do the rest of that by voice yet.";
}

/** A line the originator spoke: "go to <page>" opens the page. */
function _goToFromSpeech(message) {
  if (_goToLab !== 'T1' || !_goTo) return false;
  if (_actsOn()) {
    // "go to the instances tab": the word "tab" picks the tab of the page in view, never a page.
    const t = matchGoTab(message);
    if (t && t.explicit) return _runGo('tab', t.name, 'phrase').status !== 'failed';
    // The other verbs run here, in the page, with no model call.
    const g = matchGo(message, _goTo.pages);
    if (g && g.verb !== 'to') return _runGo(g.verb, g.rest, 'phrase').status !== 'failed';
  }
  const m = matchGoTo(message, _goTo.pages);
  if (!m) {
    // "go to instances": no page has that name, so it is a tab of the page in view when it has one.
    const t = _actsOn() ? matchGoTab(message) : null;
    return !!t && _runGo('to', t.name, 'phrase').status !== 'failed';
  }
  return _openPage(m.page, m.rest, 'phrase').status === 'opened';
}

/**
 * A line the originator typed: the same go commands as speech (go to,
 * show, filter, clear, open, next, back, forward) run here, in the page,
 * with no model. True when one ran and did what was asked; then the line
 * is not sent on. False leaves the line to the Overseer as before, so a
 * line that is no go command, or one that could not be done, is answered.
 * Weblab gating is the spoken path's: nothing runs unless voice_go_to
 * is T1 for the user (the lab is read when the page loads).
 */
function _goFromTyped(words, how = 'typed') {
  if (_goToLab !== 'T1' || !_goTo) return false;
  // A typed line is a new turn: "go back" typed twice steps twice.
  _userTurn += 1;
  try {
    const view = _viewFromWords(words, how);
    if (view && view.status !== 'unavailable') {
      // Nothing to see when it did nothing: the page says so in the chat.
      if (!['opened', 'closed', 'scrolled', 'paged'].includes(view.status)) _row('overseer', String(view.say));
      return true;
    }
    if (_goBackFromSpeech(words)) return true;
    if (_goForwardFromSpeech(words)) return true;
    let out = null;
    const tab = _actsOn() ? matchGoTab(words) : null;
    const g = _actsOn() ? matchGo(words, _goTo.pages) : null;
    if (tab && tab.explicit) {
      out = _runGo('tab', tab.name, how);
    } else if (g && g.verb !== 'to') {
      out = _runGo(g.verb, g.rest, how);
    } else {
      const m = matchGoTo(words, _goTo.pages);
      if (!m && !tab) return false;
      out = m ? _openPage(m.page, m.rest, how) : _runGo('to', tab.name, how);
    }
    if (!out || out.status === 'failed') return false;
    // The command was understood but the page could not do all of it
    // (no such filter, several matches): the page says so in the chat,
    // in the words the Overseer would have said.
    if (out.status !== 'ok' && out.status !== 'opened' && out.say) {
      _row('overseer', String(out.say));
    }
    return true;
  } catch (err) {
    console.warn('[voice] typed go command failed', err);
    return false;
  }
}

/**
 * A suggestion chip's line (design R11a, C1 to C6): the page runs the
 * chip's go command before the To chip routes the line, with a call and
 * with none. One "you" row holds the line as it was sent. False when the
 * command cannot be run here; the row is then taken back and the line
 * goes on as a typed line.
 */
function _chipTyped(words, go) {
  if (!_actsOn()) return false;
  const seq = _seq + 1;
  _row('you', words, '', '', { typed: true });
  if (_goFromTyped('go ' + go, 'chip')) return true;
  _dropRow(seq);
  return false;
}

/** The line that clears Reflect's chat (reflect_chat.py CLEAR_COMMAND). */
const _CLEAR_LINE = '/clear';

/** Log a slash line that matched no command, so we can see how speech-to-text writes "slash". */
function _logSlashMiss(text, how) {
  turnLogEvent('slash_unmatched', { text: String(text || '').slice(0, 200), how });
}

/** The note for a slash command that is not one: the available commands. */
function _slashNote(slash, say) {
  return say || slashHelp(slash.name && !slash.known ? slash.name : '');
}

/**
 * A slash command typed in the chat. "/go <words>" runs as "go <words>",
 * "/clear" starts Reflect fresh (no page filters change), anything else
 * shows a note naming the commands. Never an ask. True: the line was taken.
 */
async function _slashTyped(words, slash) {
  _userTurn += 1;
  if (slash.known && slash.name === 'clear' && !slash.rest) {
    return _reflect.send(_CLEAR_LINE);
  }
  _row('you', words, '', '', { typed: true });
  if (slash.known && slash.name === 'go' && slash.rest) {
    if (_goFromTyped('go ' + slash.rest)) return true;
    _logSlashMiss(words, 'typed');
    _row('overseer', _slashNote(slash, "I couldn't do that /go command. Try /go to inbox."));
    return true;
  }
  _logSlashMiss(words, 'typed');
  _row('overseer', slash.known && slash.name === 'clear'
    ? '/clear takes no words. It starts reflect fresh; "go clear" clears page filters.'
    : _slashNote(slash));
  return true;
}

/**
 * A slash command said on a call ("slash clear", "slash go to inbox").
 * Returns the line to run as a go command ("go to inbox") for /go, true
 * when the page handled the line itself and the Overseer is muted for it,
 * or null when the line is not a slash command. Every slash line that
 * matched no command is logged.
 */
function _slashFromSpeech(message) {
  const slash = matchSlash(message);
  if (!slash) return null;
  if (slash.known && slash.name === 'go' && slash.rest) return { go: 'go ' + slash.rest };
  floor.noteUserTranscript();
  cleanTrack.cutTurn(message);
  _toolCalledThisTurn = false;
  _musicToolThisTurn = false;
  _userTurn += 1;
  _relayTurn = false;
  if (slash.known && slash.name === 'clear' && !slash.rest) {
    const had = _takeLiveRowAsReflect(message);
    _spoken.handleSlash(() => _reflect.send(_CLEAR_LINE, { via: 'voice', drawYou: !had }))
      .catch((err) => console.warn('[voice] spoken /clear failed', err));
    return { handled: true };
  }
  _logSlashMiss(message, 'spoken');
  if (!_takeLiveRow(message)) _row('you', message);
  _spoken.handleSlash(async () => { _row('overseer', _slashNote(slash)); return true; })
    .catch(() => {});
  return { handled: true };
}

/** The go_to_page tool: the page (any wording) and the rest of the request. */
function _goToTool(params) {
  const p = params || {};
  if (_goToLab !== 'T1' || !_goTo) return { status: 'unavailable' };
  const said = String(p.page || '');
  // The Overseer passes the page as the originator said it: match it
  // as a "go to" line so every name and article rule is the same.
  const m = matchGoTo('go to ' + said, _goTo.pages);
  if (!m) {
    // Not a page name: a track ("reflect-worker"), or a track and a tab,
    // is still a go-to line the resolver reads (bug 99c90577).
    const ran = _goToWords(said + ' ' + String(p.request || ''));
    if (ran) return ran;
    return { status: 'unknown_page',
      pages: (_goTo.pages || []).map((x) => x.label) };
  }
  return _openPage(m.page, String(p.request || '') || m.rest, 'tool');
}

/**
 * Words that name no page, run as a "go to <words>" line through the
 * page-action resolver ("reflect-worker", "reflect worker instances
 * tab"). Returns the tool's answer when the resolver took the words and
 * did something with them (the Overseer says what it did, never a
 * refusal for something that worked), or null when it did not.
 */
function _goToWords(words) {
  if (!_actsOn()) return null;
  const rest = String(words || '').replace(/[-_]+/g, ' ').replace(/\s+/g, ' ').trim();
  if (!rest) return null;
  const out = _runGo('to', rest, 'tool');
  if (!out || out.status === 'failed' || !out.handled) return null;
  const opened = out.status === 'ok';
  const label = out.opened && out.opened.label;
  const say = out.say || (opened
    ? 'Opening ' + (label || (out.applied && out.applied[0]) || 'it')
    : '');
  return { ...out, status: opened ? 'opened' : out.status, say };
}

const _WEB_ADDRESS = /https?:\/\/[^\s"'<>]+/i;

/**
 * page_do given a web address (the originator asked for a link to a
 * page on the web): it does not search the page for the address. It
 * posts the link under the answer the way post_link does, and its say
 * text tells the Overseer whether that worked.
 */
async function _pageDoWebLink(rest) {
  const url = String(rest).match(_WEB_ADDRESS)[0].replace(/[.,;)]+$/, '');
  let out = null;
  try {
    out = await postLinkTool({ links: [url] }, _queueLinks, _pageId);
  } catch (_) {
    out = null;
  }
  const ok = !!out && out.status === 'ok';
  const say = ok
    ? String((out && out.say) || "I've put the link under my answer.")
    : 'That link could not be posted.';
  return { ...(out || {}), status: ok ? 'ok' : 'none', say };
}

/**
 * The page_do tool: the same {verb, rest} the listener takes, for words
 * the exact phrase did not catch ("take me to the blocked ones"). When
 * the listener already ran these very words it returns that result.
 */
function _pageDoTool(params) {
  const p = params || {};
  const verb = plainWords(p.verb || '').replace(/^go /, '');
  const rest = String(p.rest || '');
  // A web address is no item of the page: post it as post_link does.
  if (/^(open|show|select|to)$/.test(verb) && _WEB_ADDRESS.test(rest)) return _pageDoWebLink(rest);
  if (!_actsOn()) return { status: 'unavailable' };
  // A "scroll ..." line never pages, whatever verb the model picked for it.
  if (verb === 'next' || verb === 'previous') {
    const ran = _ranThisTurn('scroll_page:') || _ranThisTurn('paging:');
    if (ran) return ran;
  }
  if (verb === 'to') {
    const m = matchGoTo('go to ' + String(p.page || '') + ' ' + rest, _goTo.pages);
    if (!m) {
      const ran = _goToWords(String(p.page || '') + ' ' + rest);
      if (ran) return ran;
      return { status: 'unknown_page', pages: (_goTo.pages || []).map((x) => x.label) };
    }
    return _openPage(m.page, m.rest, 'tool');
  }
  const key = verb + '|' + plainWords(rest);
  if (_lastGo && _lastGo.key === key && Date.now() - _lastGo.at < 30000) {
    const out = _lastGo.out;
    _lastGo = null;
    return out;
  }
  return _runGo(verb, rest, 'tool');
}

// ── Page state (Threads MVP T3, design.page-action-language-threads-mvp)
// The app gives the engine a reader: a function that returns the page in
// view's state record, already trimmed for the model (labels cut to 60
// characters, 30 items at most). The record lives in the page, never in
// the model's context; the page_state tool pulls it when asked.
let _pageState = null;

/** Plug in the page state reader. Pass null to take it out. */
export function usePageStateReader(reader) { _pageState = reader || null; }

/** The page_state tool: what the page in view shows right now. */
function _pageStateTool() {
  if (!_pageState) return { status: 'unavailable' };
  try { return _pageState(); } catch (_) { return { status: 'unavailable' }; }
}

// ── Go back (weblab voice-go-to) ──────────────────────────────────────
// "Go back" steps to the page before the current one, the way the page
// head's Back control does (the navigator's back()). Stepping back is not
// repeatable the way opening a page is, so one spoken turn steps once: the
// listener below steps at once and records the answer for that turn, and
// the go_back tool, which the Overseer calls to say what happened, returns
// that answer instead of stepping again. A new line of the originator
// starts a new turn, so "go back" said twice steps twice.
// (Originator bug cbcb3172, 2026-12-21: "go back" did nothing.)
let _userTurn = 0;
let _backAnswer = null;   // {turn, answer} of the step taken this turn

function _goBack(how) {
  if (_goToLab !== 'T1' || !_goTo) return { status: 'unavailable' };
  // "Previous page" turned a list's page: the Overseer's go_back says so and steps nowhere.
  const turned = _ranThisTurn('paging:');
  if (turned) return turned;
  if (_backAnswer && _backAnswer.turn === _userTurn) return _backAnswer.answer;
  let done = null;
  try { done = typeof _goTo.back === 'function' ? _goTo.back() : null; } catch (_) { done = null; }
  const answer = done
    ? { status: 'went_back', page: done.label || '', say: 'Going back' }
    : { status: 'no_previous_page',
        say: "There's no earlier page to go back to." };
  turnLogEvent('go_back', { how, status: answer.status });
  _backAnswer = { turn: _userTurn, answer };
  return answer;
}

// ── Go forward (weblab voice-go-to) ───────────────────────────────────
// "Go forward" undoes the latest "go back": the navigator's forward() goes
// ahead as many history entries as that back step crossed, so it lands on
// the page the step left. One spoken turn steps once, as with go back: the
// listener steps at once and the go_forward tool returns that answer.
// (Originator request 02791152, 2026-12-21.)
let _forwardAnswer = null;   // {turn, answer} of the step taken this turn

function _goForward(how) {
  if (_goToLab !== 'T1' || !_goTo) return { status: 'unavailable' };
  const turned = _ranThisTurn('paging:');
  if (turned) return turned;
  if (_forwardAnswer && _forwardAnswer.turn === _userTurn) return _forwardAnswer.answer;
  let done = null;
  try { done = typeof _goTo.forward === 'function' ? _goTo.forward() : null; } catch (_) { done = null; }
  const answer = done
    ? { status: 'went_forward', page: done.label || '', say: 'Going forward' }
    : { status: 'no_later_page',
        say: "There's no later page to go forward to." };
  turnLogEvent('go_forward', { how, status: answer.status });
  _forwardAnswer = { turn: _userTurn, answer };
  return answer;
}

/** A line the originator spoke: "go forward" steps forward one page. */
function _goForwardFromSpeech(message) {
  if (_goToLab !== 'T1' || !_goTo) return false;
  if (!matchGoForward(message)) return false;
  return _goForward('phrase').status === 'went_forward';
}

/** A line the originator spoke: "go back" steps back one page. */
function _goBackFromSpeech(message) {
  if (_goToLab !== 'T1' || !_goTo) return false;
  if (!matchGoBack(message)) return false;
  return _goBack('phrase').status === 'went_back';
}

// ── The chat and the scroll (weblab voice-go-to) ──────────────────────
// "Open chat" / "close chat" open and fold the Overseer drawer. A line
// that starts with "scroll" scrolls the page in view, or its list, content
// or outline, never the drawer, and never pages. "Next page", "older" and
// their pairs turn a list's page where the page has pages. As with go back, one spoken turn acts once: the listener acts at
// once and records the answer, and the chat_panel or scroll_page tool,
// which the Overseer calls to say what happened, returns that answer. A
// line the page took this way is never also sent to reflect.
// (Originator requests e33d2124 and 8b24aa6e, 2026-12-30.)
let _viewAnswer = null;   // {turn, key, answer} of the step taken this turn
const _PANEL_SAY = {
  opened: 'Opened the chat.', closed: 'Closed the chat.',
  already_open: 'The chat is already open.', already_closed: 'The chat is already closed.',
};
const _SCROLL_DONE = { down: 'down', up: 'up', top: 'to the top', bottom: 'to the bottom' };
const _SCROLL_AREAS = ['page', 'list', 'content', 'outline'];

function _viewStep(key, how, run) {
  if (_goToLab !== 'T1' || !_goTo) return { status: 'unavailable' };
  if (_viewAnswer && _viewAnswer.turn === _userTurn && _viewAnswer.key === key) return _viewAnswer.answer;
  let answer = null;
  try { answer = run(); } catch (_) { answer = null; }
  if (!answer) return { status: 'unavailable' };
  turnLogEvent(key.split(':')[0], { how, to: key.split(':')[1], status: answer.status });
  _viewAnswer = { turn: _userTurn, key, answer };
  return answer;
}

function _panel(action, how) {
  if (action !== 'open' && action !== 'close') return { status: 'failed', say: 'Say open or close.' };
  return _viewStep(`chat_panel:${action}`, how, () => {
    const done = typeof _goTo.panel === 'function' ? _goTo.panel(action === 'open') : null;
    if (!done) return null;
    const status = action === 'open'
      ? (done.changed ? 'opened' : 'already_open') : (done.changed ? 'closed' : 'already_closed');
    return { status, say: _PANEL_SAY[status] };
  });
}

function _scroll(to, area, how) {
  if (!Object.prototype.hasOwnProperty.call(_SCROLL_DONE, to) || !_SCROLL_AREAS.includes(area)) {
    return { status: 'failed', say: 'Say down, up, top or bottom.' };
  }
  return _viewStep(`scroll_page:${area}:${to}`, how, () => {
    const done = typeof _goTo.scroll === 'function' ? _goTo.scroll(to, area) : null;
    if (!done) return null;
    if (done.missing) return { status: 'no_area', say: `There's no ${area} to scroll on this page.` };
    const named = area === 'page' ? '' : `the ${area} `;
    if (done.moved) return { status: 'scrolled', say: `Scrolled ${named}${_SCROLL_DONE[to]}.` };
    const end = to === 'down' || to === 'bottom' ? 'bottom' : 'top';
    return { status: `at_${end}`, say: `Already at the ${end}${area === 'page' ? '' : ` of the ${area}`}.` };
  });
}

/** "Next page", "older": turn the list's page. Null when the page has no
 *  pages to turn, so the line keeps what it meant before. */
function _turnPage(verb, how) {
  if (!_actsOn() || !_goTo) return null;
  const key = `paging:${verb}`;
  if (_viewAnswer && _viewAnswer.turn === _userTurn && _viewAnswer.key === key) return _viewAnswer.answer;
  const out = _runGo(verb, '', how);
  if (!out || out.status === 'unsupported' || out.status === 'unavailable') return null;
  const answer = { status: out.status === 'ok' ? 'paged' : out.status,
    say: out.say || (verb === 'next' ? 'Next page.' : 'Previous page.') };
  turnLogEvent('paging', { how, to: verb, status: answer.status });
  _viewAnswer = { turn: _userTurn, key, answer };
  return answer;
}

/** This turn's line already turned a page or scrolled: its answer, else null. */
function _ranThisTurn(prefix) {
  return _viewAnswer && _viewAnswer.turn === _userTurn && _viewAnswer.key.startsWith(prefix)
    ? _viewAnswer.answer : null;
}

/** A line the originator spoke or typed that opens or folds the chat, or
 *  scrolls the page: run it. The answer, or null when the line is neither. */
function _viewFromWords(words, how) {
  if (_goToLab !== 'T1' || !_goTo) return null;
  const action = matchPanel(words);
  if (action) return _panel(action, how);
  const scroll = matchScroll(words);
  if (scroll) return _scroll(scroll.to, scroll.area, how);
  // "go next" is a go verb and has run already (_goToFromSpeech, _goFromTyped).
  const turn = matchGo(words, _goTo.pages) ? null : matchPaging(words);
  return turn ? _turnPage(turn, how) : null;
}

function _applyMusicDuck(data) {
  _musicDuckLab = data.voice_music_duck === 'T1' ? 'T1' : 'C';
  try { _music.setDuck(_musicDuckLab === 'T1'); } catch (_) { /* a player must not break a call */ }
}

export function useMusic(adapter) {
  _music = { ..._NO_MUSIC, ...(adapter || {}) };
  _music.setDuck(_musicDuckLab === 'T1');  // init() may have read the lab first
  // Music follows the floor (design.voice-named-music M3): it pauses while
  // anyone is talking and resumes at QUIET. Subscribed after the queue
  // (created when this module loads) so a queue release runs first in the
  // same tick.
  _music.attachFloor(floor);
}

// vad_score events (speech probability of the originator's mic) arrive
// many times a second once the agent's client_events lists vad_score.
// Log the first one per session so the live page proves they reach it;
// the music pause and the turn queue consume them (design.voice-named-music
// unit M0).
let _vadSeen = false;
// The server's answer to this call's connect: record the user's turns
// (voice-clean-track.js) when their "Record my voice" setting is on.
let _recordAudio = false;

// The provider adapter (voice-adapter.js). Every call to the provider
// goes through it.
let _adapter = _defaultAdapter;
// The live call's connection (the adapter's connect() result), or null.
let _session = null;
let _controlSessionId = null;
// Track active job for cancel support
let _activeJobId = null;
// True while startSession() is in progress (token fetch → call connect).
// Guards against double-tap starting a second session before _session is set.
let _connecting = false;
// The start under way: {abort, timer, dropped}. cancelStart() and the
// timeout drop it; a dropped start changes nothing more, and a call it
// still connects is ended at once. Null when no start is under way.
let _start = null;
// How long a start may take before the engine gives it up (ms). The
// server can send another value (start_timeout_s). 45 s: a normal start
// waits up to 20 s for another session of the user to end and then
// connects in a few seconds, and the server ends a session that is
// still connecting after 60 s (voice_sessions.CONNECT_TTL_S).
let _startTimeoutMs = 45000;
// This page, named to the server with each connect request, so the
// server can end a session record this page began and then gave up
// before the token request answered.
const _pageId = Math.random().toString(36).slice(2) + Date.now().toString(36);

// ── Multi-pane: this pane follows the conversation other panes write ──
// Weblab voice-multi-pane (design overseer-multi-pane-call-sync, M2).
// voice-mirror.js polls GET /voice/live while the chat is open and hands
// back the rows another pane wrote; this pane draws them marked
// `mirrored`. A pane that holds a call runs the poll but takes no rows.
// The calling pane also posts the originator's words as they speak.
let _multiPaneLab = 'C';
/** Provider conversation ids this page load hosted: their rows are its own. */
const _hostedConvs = new Set();
const _MIRROR_LIVE_KEY = 'mirror-live';
const _MIRROR_LIVE_AGENT_KEY = 'mirror-live-agent';
/** The page glue's way to open a WebSocket on its own host (this module
 *  has no DOM access): useSocketHost((path) => new WebSocket(...)). With
 *  none, the mirror polls GET /voice/live as it always did. */
let _socketHost = null;
export function useSocketHost(factory) { _socketHost = typeof factory === 'function' ? factory : null; }
const _mirror = createMirror({
  pageId: _pageId,
  wsFactory: (path) => (_socketHost ? _socketHost(path) : null),
  isCaller: () => !!_session || _connecting || !!_start,
  hosted: () => _hostedConvs,
  draw: (row) => _mirrorDraw(row),
  drawLive: (text) => _mirrorLive(text),
  drawLiveAgent: (text) => _mirrorLiveAgent(text),
  holdForGrowth: () => _replyGrows(),
  onReset: () => _mirrorReset(),
  onCall: (call) => _mirrorCall(call),
  onCommands: (cmds) => _applyCommands(cmds),
});
const _wordsReporter = createWordsReporter({ pageId: _pageId });
// The Overseer's reply while it is spoken goes the same way, in its own slot.
const _agentWordsReporter = createWordsReporter({ pageId: _pageId, role: 'overseer' });

/**
 * How the Overseer's reply shows (the per-user setting voice.reply_display,
 * not a weblab): 'streaming' grows the row as the reply is spoken; 'full'
 * grows it the same way until the page has the reply's whole text, then
 * puts the whole text in that row. The server
 * sends it in every /voice/session answer, so every pane agrees.
 */
let _replyDisplay = 'streaming';
export function setReplyDisplay(mode) { _replyDisplay = mode === 'full' ? 'full' : 'streaming'; }
export function replyDisplay() { return _replyDisplay; }
function _replyGrows() { return _replyDisplay !== 'full'; }

function _applyMultiPane(data) {
  if (data && typeof data.reply_display === 'string') setReplyDisplay(data.reply_display);
  _multiPaneLab = data && data.voice_multi_pane === 'T1' ? 'T1' : 'C';
  _mirror.setEnabled(_multiPaneLab === 'T1');
  _wordsReporter.setEnabled(_multiPaneLab === 'T1');
  _agentWordsReporter.setEnabled(_multiPaneLab === 'T1');
  setFastFlush(_multiPaneLab === 'T1');
  _scribeStart();
}

/** The weblab voice-multi-pane arm: 'T1' follows the other panes. */
export function multiPaneLab() { return _multiPaneLab; }

/** What the poll says of the call. The pane that holds it ends it within one
 *  poll when another pane hung up (the server turned the record to ending),
 *  instead of waiting for the 10-second heartbeat. */
function _mirrorCall(call) {
  _setRemote(call && !call.mine ? call : null);
  if (!call || !call.mine || !_session) return;
  if (call.state === 'ending' || call.state === 'ended') _endedByServer(false);
}

/** The call another pane holds, for this pane's snapshot: what the pill and
 *  the lens show there. Null when this pane has a call or a start of its
 *  own, when there is no call, or after "Call ended" has shown for 4 s. */
function _remoteView() {
  const c = _remote;
  if (!c || _session || _connecting || _start) return null;
  if (c.state === 'ended' && _remoteDismissed === c.session_id) return null;
  return {
    sessionId: c.session_id,
    state: c.state,
    // The calling pane has not reported yet: it is just starting.
    shown: c.shown || 'connecting',
    phase: c.phase || '',
    speaking: c.speaking === true,
    muted: c.muted === true,
    held: c.held === true,
    heldReason: c.held_reason || '',
    lost: c.lost === true,
    label: c.label || '',
    soundMuted: c.sound_muted === true,
    can: { mute: false, hold: false, sound: false, hangup: true, ...(c.can || {}) },
    pending: { mute: false, hold: false, sound: false, ...(c.pending || {}) },
    // A press of this pane (or the server's pending list) waits for the
    // calling pane to report; hangup waits until the record is ending.
    waiting: {
      mute: !!_cmdWait.mute || !!(c.pending && c.pending.mute),
      hold: !!_cmdWait.hold || !!(c.pending && c.pending.hold),
      sound: !!_cmdWait.sound || !!(c.pending && c.pending.sound),
      hangup: _hangWait !== null || c.state === 'ending',
    },
  };
}

// ── Controls from a pane that is not on the call (design
// overseer-multi-pane-call-sync, sections 6.1 and 6.3, unit M6) ──────
/** How long a press waits for the calling pane to report before it says so. */
export const COMMAND_WAIT_MS = 4000;
/** Per axis: {value, timer} while a press of this pane has not been reported. */
const _cmdWait = { mute: null, hold: null, sound: null };
let _hangWait = null;
const _CMD_NOTES = {
  no_call: 'The call is over.',
  ending: 'The call is already ending.',
  not_supported: 'The call page cannot do that from here.',
  lost: 'The call page is not responding. You can still hang up.',
};

function _cmdDone(axis) {
  const w = _cmdWait[axis];
  if (w) clearTimeout(w.timer);
  _cmdWait[axis] = null;
}

/** A press settles when the reported state shows the value pressed, or the call is gone. */
function _cmdSettle(call) {
  if (!call || call.state === 'ending' || call.state === 'ended') {
    _cmdDone('mute'); _cmdDone('hold'); _cmdDone('sound');
    if (_hangWait !== null) { clearTimeout(_hangWait); _hangWait = null; }
    return;
  }
  if (_cmdWait.mute && (call.muted === true) === _cmdWait.mute.value) _cmdDone('mute');
  if (_cmdWait.hold && (call.held === true) === _cmdWait.hold.value) _cmdDone('hold');
  if (_cmdWait.sound && (call.sound_muted === true) === _cmdWait.sound.value) _cmdDone('sound');
}

/**
 * Mute the mic, mute the sound, hold or hang up the call another pane holds. `value` is the
 * value to set (never a toggle), so two panes pressing at once agree.
 * Nothing is painted from the press: every pane shows the state the
 * calling pane reports. Without an answer in COMMAND_WAIT_MS the pane
 * says so and the button comes back. Weblab voice-multi-pane only.
 */
export async function sendCommand(cmd, value) {
  const c = _remote;
  if (_multiPaneLab !== 'T1' || !c || _session || _connecting || _start) return false;
  if (c.state !== 'live' && c.state !== 'connecting') return false;
  const axis = cmd === 'mute' || cmd === 'hold' || cmd === 'sound' ? cmd : null;
  if (axis) {
    if (_cmdWait[axis]) return false;
    _cmdWait[axis] = {
      value: !!value,
      timer: setTimeout(() => {
        _cmdWait[axis] = null;
        _showError('The call did not respond.');
        _emit();
      }, COMMAND_WAIT_MS),
    };
  } else if (cmd === 'hangup') {
    if (_hangWait !== null) return false;
    _hangWait = setTimeout(() => {
      _hangWait = null;
      _showError('The call did not respond.');
      _emit();
    }, COMMAND_WAIT_MS);
  } else {
    return false;
  }
  _emit();
  let ok = false;
  try {
    const r = await fetch('/voice/session/command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: c.session_id, cmd, value: cmd === 'hangup' ? undefined : !!value, page: _pageId }),
    });
    if (r.ok) ok = true;
    else {
      let why = '';
      try { why = (await r.json()).reason || ''; } catch (_) { /* no body */ }
      _showError(_CMD_NOTES[why] || 'The call did not take that.');
    }
  } catch (_) {
    _showError('Could not reach the server.');
  }
  if (!ok) {
    if (axis) _cmdDone(axis);
    else if (_hangWait !== null) { clearTimeout(_hangWait); _hangWait = null; }
  }
  _emit();
  return ok;
}

function _setRemote(call) {
  const key = call ? JSON.stringify(call) : '';
  if (key === _remoteKey) return;
  _remoteKey = key;
  _remote = call;
  _cmdSettle(call);
  if (call && call.state === 'ended' && _remoteDismissed !== call.session_id) {
    if (_remoteEndTimer === null) {
      _remoteEndTimer = setTimeout(() => {
        _remoteEndTimer = null;
        _remoteDismissed = call.session_id;
        _emit();
      }, REMOTE_ENDED_MS);
    }
  } else if (_remoteEndTimer !== null && (!call || call.state !== 'ended')) {
    clearTimeout(_remoteEndTimer);
    _remoteEndTimer = null;
  }
  _emit();
}

/** Mute or hold sent from another pane (design section 6.2): applied through
 *  the functions the buttons use, then the new state is reported (setMuted
 *  and the hold call _emit, which notes the reporter). */
function _applyCommand(c) {
  if (!_session || !c) return;
  if (c.cmd === 'mute') {
    if (_muted !== !!c.value) setMuted(!!c.value);
  } else if (c.cmd === 'hold' && _holdLab === 'T1') {
    if (c.value) { if (!_holdView().held) _hold.start({ reason: 'asked from another pane' }); }
    else if (_holdView().held) _hold.wake();
  } else if (c.cmd === 'sound') {
    // The Overseer's audio on this device, the same call the sound button makes.
    if (_soundMuted !== !!c.value) muteSound(!!c.value);
  }
}

function _applyCommands(cmds) {
  for (const c of cmds) {
    try { _applyCommand(c); } catch (err) { console.warn('[voice] command failed', err); }
  }
  _emit();
}

/** Draw a row another pane wrote, as a final row; it takes the place of the live words. */
function _mirrorDraw(row) {
  // Links wait for the Overseer's answer they sit under.
  if (row.role === 'links') { _queueLinks(row.text, MIRROR_LINKS_WAIT_MS); return; }
  if ((row.role === 'reflect' || row.role === 'addendum')
      && _pairCopy(row.role, row.text, false)) return;
  // A line typed to reflect carries its reflect turn's id. A page that follows that turn drew the
  // line itself when it sent it, so the record's copy is skipped, even when the row names no origin.
  if (row.role === 'you' && typeof row.turn === 'string' && row.turn && _reflect.follows(row.turn)) return;
  // The record's copy can beat the send's reply. It names this page and is skipped by the mirror;
  // one that names no page is known by its words.
  if (row.role === 'you' && row.turn && !row.origin && _reflect.sending(row.text)) return;
  const shown = row.role === 'you' && !row.typed ? spokenDisplay(row.text) : row.text;
  const entry = { kind: 'row', role: row.role, text: shown, at: row.at, mirrored: true };
  if (typeof row.ref === 'string' && row.ref) entry.ref = row.ref;
  if (typeof row.ask === 'string' && row.ask) entry.ask = row.ask;
  if (typeof row.ask_id === 'string' && row.ask_id) entry.askId = row.ask_id;
  if (row.typed) entry.typed = true;
  if (row.role === STEPS_ROLE) { entry.text = ''; entry.steps = parseSteps(row.text); }
  if (typeof row.ts === 'number') { entry.ts = row.ts; entry.clock = clockOf(row); }
  const liveKey = row.role === 'you' ? _MIRROR_LIVE_KEY
    : row.role === 'overseer' ? _MIRROR_LIVE_AGENT_KEY : '';
  const seq = liveKey ? _partialRows.get(liveKey) : undefined;
  if (seq !== undefined) {
    _partialRows.delete(liveKey);
    if (_replaceRow(seq, { ...entry, seq })) return;
  }
  // The record stores a line when it is final, and a reply is final before
  // the line that prompted it: the row goes where it was spoken.
  _insertEntryAt(spokenOrderIndex(_transcript, row, _partialRows.get(_MIRROR_LIVE_AGENT_KEY)), entry);
  if (row.role === 'overseer') _noteOverseerFinal();
  // A line another pane typed to Reflect: this pane follows the turn too, so the answer, its tool
  // steps and its status show here as they do on the pane that sent it.
  if (row.role === 'you' && typeof row.turn === 'string' && row.turn) _reflect.follow(row.turn).catch(() => {});
}

/** The originator's words so far on another pane, as one tentative row; null drops it. */
function _mirrorLive(text) {
  if (text) { _partialRow(_MIRROR_LIVE_KEY, 'you', _spokenOn() ? spokenDisplay(text) : text); return; }
  const seq = _partialRows.get(_MIRROR_LIVE_KEY);
  if (seq === undefined) return;
  _partialRows.delete(_MIRROR_LIVE_KEY);
  const next = _transcript.filter(e => e.seq !== seq);
  if (next.length === _transcript.length) return;
  _transcript = next;
  _emit();
}

/** The Overseer's reply so far on another pane, as one tentative row; null drops it. */
function _mirrorLiveAgent(text) {
  if (text) { _partialRow(_MIRROR_LIVE_AGENT_KEY, 'overseer', text); return; }
  const seq = _partialRows.get(_MIRROR_LIVE_AGENT_KEY);
  if (seq === undefined) return;
  _partialRows.delete(_MIRROR_LIVE_AGENT_KEY);
  const next = _transcript.filter(e => e.seq !== seq);
  if (next.length === _transcript.length) return;
  _transcript = next;
  _emit();
}

const _CHAT_ROLES = new Set(['you', 'overseer', 'handoff', 'reflect', 'addendum', 'correction', 'links', 'steps']);

/** The record was archived (New conversation): clear the chat and draw what is there now. */
function _mirrorReset() {
  _mirrorLive(null);
  _mirrorLiveAgent(null);
  _transcript = _transcript.filter(e => !((e.kind === 'row' && _CHAT_ROLES.has(e.role))
    || e.kind === 'divider'));
  _emit();
  _restoredOnce = false;
  _restoreTranscript().catch(() => {});
}
// Jobs this page has queued for the live Overseer (cleared for unsent ones
// when the session ends), and jobs whose result row is already in the
// transcript, so poll, reattach and feed never repeat one.
const _deliveredJobIds = new Set();
// Asks this call made (the page's ask_reflect, or the server tool for
// this call's session). Only these speak progress (unit 2 of
// design.voice-ask-progress-updates); cleared when the call ends.
const _askedThisCall = new Set();
const _shownJobIds = new Set();
// The originator's own spoken lines of this call, sent with an ask the
// Overseer makes in the page so reflect has their words whatever the
// Overseer wrote (voice-said.js, directive a32b4e86).
const _said = createSaid();

// Defense-in-depth: detect false handoff claims.
// Set true when _askReflect is called (tool fired), reset to false on next
// user turn. If the Overseer says "I passed that to reflect" without
// having called ask_reflect this turn, we inject a correction.
let _toolCalledThisTurn = false;
const _HANDOFF_CLAIM_RE = /\b(passed|sent|handed|forwarded|given)\s+(it|that|your|this|the\s+request|the\s+task)?\s*(to\s+reflect|off\s+to\s+reflect|along\s+to\s+reflect)/i;
// True from the moment the page sends the Overseer a [REFLECT RESULT],
// progress or [REPORT NOTICE] message until the originator next speaks
// or types. The Overseer's turns in that span relay what reflect did:
// they describe handoffs that were made, so the false-handoff check
// does not run on them (bug 4dfd38a4, 2026-12-18: a relay turn that
// quoted the label 'Sent to reflect' was corrected 24 s after a real
// handoff).
let _relayTurn = false;
// A quoted span: a label or a name, not a claim. The opening quote
// starts the text or follows a space or bracket and the closing quote
// ends it or comes before a space or punctuation, so the apostrophe in
// "I've" or "it's" never opens or closes one.
const _QUOTED_SPAN_RE = /(^|[\s([{\u2014-])('[^'\n]{1,80}'|\u2018[^\u2019\n]{1,80}\u2019|"[^"\n]{1,80}"|\u201c[^\u201d\n]{1,80}\u201d)(?=$|[\s.,;:!?)\]}\u2014\u2026-])/g;

/**
 * True when an Overseer turn claims a handoff to reflect that no tool
 * call in the turn backs. Quoted spans are left out first, and a relay
 * turn never counts. Exported for tests.
 */
export function claimsUnbackedHandoff(message, { toolCalled = false, relay = false } = {}) {
  if (toolCalled || relay || typeof message !== 'string') return false;
  return _HANDOFF_CLAIM_RE.test(message.replace(_QUOTED_SPAN_RE, '$1'));
}

// Same guard for music (design.voice-named-music M2): the Overseer may
// say music is starting, playing, paused or stopped only after a music
// tool ran in the same turn. Otherwise a correction goes to the Overseer
// as background context and a music_false_claim event is logged.
let _musicToolThisTurn = false;
const _MUSIC_CLAIM_RE = /\b(now playing|starting|playing|paused|pausing|stopped|stopping|resum(?:ed|ing))\b[^.!?]{0,80}\b(music|piece|recording|concerto|symphony|sonata|suite|nocturne|prelude|quartet|overture|requiem|soundtrack|movement)\b|\b(music|piece|recording)\b[^.!?]{0,20}\b(playing|paused|stopped|starting)\b/i;

/** Wrap a music client tool so a call marks this turn as backed. */
function _musicTool(fn) {
  return (params) => {
    _musicToolThisTurn = true;
    return fn(params || {});
  };
}

/**
 * Job ledger: Map<job_id, {id, request, status, result, startedAt,
 * finishedAt, parent, parentText}>
 *
 * Records every ask_reflect job in this session, and every addendum
 * (add_to_reflect_ask): an addendum is an entry of its own whose
 * `parent` is the id of the ask it was added to. Persists for the full
 * session lifetime. The Overseer can query it via the list_reflect_asks
 * client tool to answer "has anything come back?" accurately. Everything
 * the Overseer reads from here calls the unit an "ask", never a "job"
 * (design.voice-jobs-naming Q1): it speaks what it reads.
 *
 * Statuses: 'pending' | 'done' | 'error' | 'timeout' | 'turn_limit'
 *           | 'cancelled'
 */
const _jobLedger = new Map();

/** Cut text to n characters, the last three being dots. */
function _short(text, n = 80) {
  const t = String(text || '').replace(/\s+/g, ' ').trim();
  return t.length > n ? t.slice(0, n - 3) + '...' : t;
}

/** "40 seconds", "1 minute", "2 minutes": how long an ask has run. */
function _runningFor(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  if (s < 60) return s === 1 ? '1 second' : `${s} seconds`;
  return s < 120 ? '1 minute' : `${Math.floor(s / 60)} minutes`;
}

const _UPDATE_MAX = 300;

/**
 * The ledger words for a running ask. With an update: "still running,
 * 2 minutes in. Done so far: <...>. Found so far: <...>." An update
 * without the two labels follows "Latest: ". The same text as _running()
 * in voice_server_tools.py; change both together.
 */
export function runningWords(j, now = Date.now()) {
  let update = String(j.update || '').replace(/\s+/g, ' ').trim();
  if (!update) return 'still running';
  // Read the label before the cut: a long update loses it to the cut.
  const labelled = update.toLowerCase().includes('found so far:');
  if (update.length > _UPDATE_MAX) update = update.slice(0, _UPDATE_MAX - 3) + '...';
  const started = Date.parse(j.startedAt || '');
  const age = (now - started) / 1000;
  let out = 'still running';
  if (started && age >= 0) out += `, ${_runningFor(age)} in`;
  return `${out}. ${labelled ? update : 'Latest: ' + update}`;
}

/** The words after "->" on a ledger line, for an ask or an addendum. */
function _outcome(j) {
  if (j.status === 'done') return `done: ${j.result || '(no reply)'}`;
  if (j.status === 'pending') return runningWords(j);
  if (j.status === 'cancelled') return 'cancelled';
  if (j.status === 'timeout') {
    return `stopped after 90 minutes${j.result ? ': ' + j.result : ''}`;
  }
  if (j.status === 'turn_limit') {
    return `stopped at the turn limit, not finished${j.result ? ': ' + j.result : ''}`;
  }
  if (j.status === 'error') return `error: ${j.result || '(unknown)'}`;
  return `${j.status}`;
}

/**
 * The ledger as the Overseer reads it: one entry per ask, with the
 * addenda made to it under `addenda` (FR33). An addendum whose ask this
 * page does not hold is listed on its own, its request saying what it
 * was added to.
 */
function _ledgerAsks() {
  const all = Array.from(_jobLedger.values());
  const pub = j => {
    const out = {
      id: j.id,
      request: j.request,
      status: j.status,
      result: j.result,
      startedAt: j.startedAt,
      finishedAt: j.finishedAt,
    };
    // A running ask that has written an update carries its latest one.
    if (j.status === 'pending' && j.update) out.update = j.update;
    return out;
  };
  const asks = [];
  for (const j of all) {
    if (j.parent && _jobLedger.has(j.parent)) continue;
    const entry = pub(j);
    if (j.parent) {
      entry.request =
        `Addendum to the earlier ask "${_short(j.parentText)}": ${j.request}`;
    }
    const added = all.filter(a => a.parent === j.id).map(pub);
    if (added.length) entry.addenda = added;
    asks.push(entry);
  }
  return asks;
}

/** "(unread) " or "(read) " before a finished ask's request, "" for a
 *  running one. The same text as _read_words() in voice_server_tools.py;
 *  change both together. */
function _readWords(a) {
  return a.readState === 'unread' || a.readState === 'read'
    ? `(${a.readState}) ` : '';
}

/**
 * Build a human-readable ledger summary: one line per ask, and under it
 * one indented line per addendum. The same text as ledger_summary() in
 * voice_server_tools.py; change both together.
 */
function _ledgerSummary(asks = _ledgerAsks()) {
  if (asks.length === 0) {
    return 'No asks in this session.';
  }
  const cut = req => (req.length > 80 ? req.slice(0, 77) + '...' : req);
  const lines = [];
  for (const a of asks) {
    lines.push(`[${a.id}] ${_readWords(a)}"${cut(a.request)}" -> ${_outcome(a)}`);
    for (const ad of (a.addenda || [])) {
      lines.push(`  addendum [${ad.id}] "${cut(ad.request)}" -> ${_outcome(ad)}`);
    }
  }
  return lines.join('\n');
}

/** list_reflect_asks client tool: the ledger, cut to a size the provider
 *  accepts (voice-ledger-cap.js; a long call's whole ledger was refused). */
async function _listReflectAsks(params) {
  const all = _ledgerAsks();
  await _withReadState(all);
  await _withCurrentQuestions(all);
  const out = capLedger(all, params, {
    summary: a => _ledgerSummary(a),
    readWords: _readWords,
    cut: s => (s.length > 80 ? s.slice(0, 77) + '...' : s),
  });
  const asks = out.asks;
  _toldByList(asks);
  // The finished results in the answer, whole, are read once the reply
  // that follows has been spoken to the end. A cut result is not given.
  const given = givenIds(asks);
  if (given.length) {
    _queue.watchReply(() => _postRead({ via: 'spoken', jobs: given }));
  }
  return out;
}

/**
 * Rewrite the results of a ledger so that a question answered since a
 * result was written reads as answered. A failed check leaves them.
 */
async function _withCurrentQuestions(asks) {
  const rows = asks.concat(...asks.map(a => a.addenda || []))
    .filter(a => holdsQuestion(a.result));
  if (!rows.length) return;
  try {
    const texts = await currentQuestionTexts(rows.map(a => a.result));
    rows.forEach((a, n) => { a.result = texts[n]; });
  } catch (err) {
    console.warn('[voice] questions not checked', err);
  }
}

/**
 * Put the server's read state on each ask of a ledger: readState
 * ("unread" or "read") and readAt, for a finished ask (GET /voice/asks).
 * A failed read leaves the asks without it.
 */
async function _withReadState(asks) {
  try {
    const r = await fetch('/voice/asks?limit=100');
    if (!r || !r.ok) return;
    const rows = (await r.json()).asks || [];
    const by = new Map(rows.map(row => [row.job_id, row]));
    for (const a of asks) {
      const row = by.get(a.id);
      if (row && (row.read_state === 'unread' || row.read_state === 'read')) {
        a.readState = row.read_state;
        a.readAt = row.read_at || null;
      }
    }
  } catch (err) {
    console.warn('[voice] read state not read', err);
  }
}

/**
 * The answer of list_reflect_asks gives the Overseer every finished
 * result in it: those results are told. A queued one leaves the queue,
 * and one not yet queued is never queued (bug 8f0b6a1c, case 1). The
 * server tool does the same on the server (voice_server_tools.told_ids).
 */
function _toldByList(asks) {
  const told = new Set();
  for (const a of asks) {
    for (const e of [a, ...(a.addenda || [])]) {
      if (e.status !== 'pending' && e.result && !e.resultTruncated) told.add(e.id);
    }
  }
  if (!told.size) return;
  const gone = _queue.dropWhere(i => i.source === 'job' && told.has(i.jobId));
  for (const id of told) {
    if (_deliveredJobIds.has(id) && !gone.some(i => i.jobId === id)) continue;
    _deliveredJobIds.add(id);
    _ackDelivered(id);
  }
  if (gone.length) {
    turnLogEvent('delivery_dropped', {
      why: 'list_reflect_asks', jobs: gone.map(i => i.jobId), reports: [],
    });
  }
}

/**
 * Plug in the provider adapter. Call before the first call starts; a
 * call that is up keeps the adapter it was started with.
 */
export function useAdapter(adapter) {
  if (adapter && typeof adapter.connect === 'function') _adapter = adapter;
}

/** Plug in a loader for the provider's client module: a function
 *  returning the module (a promise). The legacy page lets the adapter
 *  import the copy served beside this file; a bundled view passes its
 *  own. Call before the first call starts. */
export function useSdk(loader) {
  if (typeof _adapter.useClient === 'function') _adapter.useClient(loader);
}

/** Plug in a loader for the Gemini Live adapter module: a function
 *  returning the module (a promise). As useSdk, for the second provider. */
export function useGeminiLoader(loader) {
  if (typeof loader === 'function') _geminiLoader = loader;
}

/** The page's audio host for the provider adapter: {root, Media}, the
 *  node its client appends <audio> to and the media element class. The
 *  engine names no DOM global; the page hands these in (mute_output on
 *  iOS holds each element's `muted`, bug 16d71f26). */
export function useAudioHost(host) {
  if (typeof _adapter.useAudioHost === 'function') _adapter.useAudioHost(host);
}

/** Load the provider's client module ahead of the first tap. A failure
 *  is not shown here: the start that needs the module reports it. */
export function preloadSdk() {
  // On iOS the client module, once evaluated, arms a document-wide tap
  // handler that makes an AudioContext and plays a silent buffer, which
  // takes the phone's audio session from the car radio or Spotify. No
  // audio before a call: the call's own start loads it (adapter.preload
  // in the start path), inside the tap.
  if (_isIosDevice()) return;
  _adapter.preload().catch(() => {});
}

/** True on iPhone, iPad and iPod, including an iPad that reports as a Mac. */
function _isIosDevice() {
  try {
    const n = typeof navigator !== 'undefined' ? navigator : null;
    if (!n) return false;
    if (/^(iPad|iPhone|iPod)/.test(n.platform || '')) return true;
    return /Mac/.test(n.userAgent || '') && (n.maxTouchPoints || 0) > 1;
  } catch (_) { return false; }
}

/**
 * Tell the server that this page's call is connected. The server makes
 * the session live; if an end was asked for while the call connected,
 * it says so and the call ends here.
 */
async function _registerSession(conversationId, controlSessionId) {
  _conversationId = conversationId;
  const run = ++_registerRun;
  _registerBusy = true;
  try {
    for (let n = 0; ; n++) {
      const data = await _registerOnce(conversationId, controlSessionId);
      // A later call of this function, or the end of the call, took over.
      if (run !== _registerRun) return;
      if (data) {
        if (data.session_id) _serverSessionId = _lastSessionId = data.session_id;
        if (data.heartbeat_s > 0) _heartbeatS = data.heartbeat_s;
        _registeredNoId = !_serverSessionId;
        _emit(); // the snapshot's sessionId
        if (data.ok === false) { _endedByServer(data.moved === true); return; }
        break;
      }
      // The report did not arrive (no answer, or a 5xx). Heartbeats
      // start now, so the server sees a page on the record while the
      // report is tried again.
      if (_session && _serverSessionId) _startHeartbeat();
      if (n >= _REGISTER_RETRY_MS.length) break;
      await new Promise((res) => setTimeout(res, _REGISTER_RETRY_MS[n]));
      if (run !== _registerRun) return;
      if (!_session || _conversationId !== conversationId) return;
    }
  } finally {
    if (run === _registerRun) _registerBusy = false;
  }
  if (_session && _serverSessionId) _startHeartbeat();
}

// How long to wait before each further try of a "connected" report
// that did not arrive. A dashboard restart takes about 9 s; what these
// tries miss, the heartbeat's "connecting" answer catches (_heartbeat).
const _REGISTER_RETRY_MS = [1000, 2000, 4000];
// One try of the report gives up after this long without an answer.
const _REGISTER_TIMEOUT_MS = 8000;
// Counts the calls of _registerSession; an older call stops when it
// sees a newer number.
let _registerRun = 0;
// True while a "connected" report or its retries are running.
let _registerBusy = false;

/** One POST /voice/session/register. Returns the answer, or null when
 *  none arrived: a network error, no answer in _REGISTER_TIMEOUT_MS, a
 *  5xx, or a body that is not JSON. */
async function _registerOnce(conversationId, controlSessionId) {
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), _REGISTER_TIMEOUT_MS);
  try {
    const r = await fetch('/voice/session/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: abort.signal,
      body: JSON.stringify({
        conversation_id: conversationId,
        control_session_id: controlSessionId,
        session_id: _serverSessionId || '',
      }),
    });
    if (r.status >= 500) throw new Error('HTTP ' + r.status);
    return await r.json();
  } catch (err) {
    console.warn('[voice] could not register session on server:', err);
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Tell the server this page's call has ended.
 * Called from endSession() and the disconnected handler; the second call finds no
 * id and does nothing.
 */
async function _unregisterSession(detail = null) {
  _stopHeartbeat();
  _callReporter.reset();
  // A "connected" report still on its way belongs to the call that is
  // ending: its answer is dropped and its retries stop.
  _registerRun += 1;
  _registerBusy = false;
  const id = _serverSessionId;
  const noId = _registeredNoId;
  _serverSessionId = null;
  _conversationId = null;
  _registeredNoId = false;
  if (!id && !noId) return;
  try {
    // keepalive: a call that ends on a framed page loads that page next
    // (voice shell), and the request must outlive this document.
    if (id) {
      await fetch('/voice/session/ended', {
        method: 'POST',
        keepalive: true,
        headers: { 'Content-Type': 'application/json' },
        // detail (endDetail): why the call ended, when the page did
        // not end it; the server keeps it on the session's log line.
        body: JSON.stringify(detail ? { session_id: id, detail } : { session_id: id }),
      });
    } else {
      await fetch('/voice/session', { method: 'DELETE', keepalive: true });
    }
  } catch (err) {
    console.warn('[voice] could not report the session end to the server:', err);
  }
}

// ── Call state report (weblab voice-multi-pane) ──────────────────────

/** Where this page runs, for the caption a mirror pane shows. */
function _callLabel() {
  try {
    const cap = globalThis.Capacitor || (globalThis.top && globalThis.top.Capacitor);
    if (cap && typeof cap.isNativePlatform === 'function' && cap.isNativePlatform()) {
      return 'iPhone app';
    }
  } catch (_) { /* a framed page: not the app */ }
  return 'another tab';
}

/** What this pane's pill shows, for the other panes: the same pill state
 *  the React page draws (hold, muted, else the engine state), with
 *  speaking as its own flag (the pill reads Listening while she speaks). */
function _callReport() {
  if (!_session && !_connecting) return null;
  const onHold = _holdLab === 'T1' && _live && _holdView().held;
  const speaking = _state === 'speaking';
  const shown = onHold ? 'hold' : _shownState();
  return {
    shown: shown === 'speaking' ? 'listening' : shown,
    phase: _connecting ? (_connectPhase || '') : '',
    speaking,
    muted: _muted,
    held: _holdView().held,
    held_reason: _holdView().reason || '',
    sound_muted: _soundMuted,
    can: { mute: !!_session, hold: _holdLab === 'T1' && !!_session, sound: !!_session, hangup: true },
    label: _callLabel(),
    // The last command applied: the server clears what that command
    // left pending, whichever of the report and the poll's ack came first.
    cmd: _mirror.lastCommand(),
  };
}

_callReporter = createCallReporter({
  read: _callReport,
  sessionId: () => _serverSessionId,
  enabled: () => _multiPaneLab === 'T1',
});

// ── Heartbeat: the server's handle on this page's call ───────────────
// Every _heartbeatS seconds the page reports in and reads the session's
// state back. "ending" or "ended" means the call was ended elsewhere
// (most often: the user started a call on another page, which took
// this one over; the answer then says moved): the call ends here. "unknown" means the server lost the record, and "connecting"
// means it never got this call's "connected" report: register again.

/** Start the heartbeat. One that already runs at _heartbeatS is left
 *  alone, so a report that is sent again does not put off the next
 *  heartbeat. */
function _startHeartbeat() {
  if (_heartbeatTimer && _heartbeatTimerS === _heartbeatS) return;
  _stopHeartbeat();
  _heartbeatTimerS = _heartbeatS;
  _heartbeatTimer = setInterval(_heartbeat, _heartbeatS * 1000);
}

function _stopHeartbeat() {
  if (_heartbeatTimer) clearInterval(_heartbeatTimer);
  _heartbeatTimer = null;
}

async function _heartbeat() {
  const id = _serverSessionId;
  if (!_session || !id) return;
  // Weblab voice-multi-pane: the state goes with every heartbeat, so the
  // server's copy is back within one heartbeat of a dashboard restart.
  _callReporter.beat();
  let state, asks, moved;
  try {
    const r = await fetch('/voice/session/heartbeat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: id }),
    });
    if (!r.ok) return;
    ({ state, asks, moved } = await r.json());
  } catch (_) {
    return; // offline for a moment: the call itself may be fine
  }
  if (!_session || _serverSessionId !== id) return;
  // The backstop for a tool-response event that never arrived: the
  // server counted an ask this page has not picked up yet.
  if (typeof asks === 'number' && asks !== _serverAsksSeen) {
    _serverAsksSeen = asks;
    _pickUpServerAsks();
  }
  if (state === 'ending' || state === 'ended') {
    _endedByServer(moved === true);
  } else if (_registerBusy || !_conversationId) {
    // A "connected" report is on its way, or there is no call to report.
  } else if (state === 'unknown') {
    _serverSessionId = null;
    _registerSession(_conversationId, _controlSessionId);
  } else if (state === 'connecting') {
    // The server never got this call's "connected" report (it was sent
    // while the dashboard restarted): send it again for the same record.
    turnLogEvent('register_again', { session_id: id });
    _registerSession(_conversationId, _controlSessionId);
  }
}

/** The server asked for this page's call to end. moved: the user
 *  started a call on another page, which took this one over. */
async function _endedByServer(moved = false) {
  if (!_session) return;
  turnLogEvent('server_end', { session_id: _serverSessionId || '', moved });
  if (moved) _showNote(MOVED_NOTE);
  else _showError('This call was ended from the dashboard.', 8000);
  await endSession();
}

/**
 * The turn queue (design.voice-turn-queue U1). Ask results wait here
 * until nobody holds the floor, then go out together as one user
 * message (send_user_text), which starts an Overseer turn. Each is acked when
 * sent. Release gates (the Overseer hold, the reconnect recap) plug in
 * with _queue.addGate / hold / holdForTurn.
 */
/**
 * Spoken progress of running asks (voice-progress.js): the schedule
 * decides, the turn queue says it. An update's words are the ledger's
 * words for a running ask (runningWords).
 */
const _progress = new ProgressSpeaker({
  enqueue: (item) => _queue.enqueue(item),
  running: (elapsedS, update) => runningWords({
    status: 'pending',
    startedAt: new Date(Date.now() - elapsedS * 1000).toISOString(),
    update: update.text || '',
  }),
});

const _queue = new TurnQueue({
  floor,
  send: (text) => {
    if (!_session) return false;
    // What the Overseer says next relays this message (see _relayTurn).
    _relayTurn = true;
    _session.send_user_text(text);
    return true;
  },
  onSent: (item) => {
    if (item.source === 'progress') { _progress.onSent(item); return; }
    if (item.source === 'track') { _ackTrackSpoken(item.updateId); return; }
    if (item.source === 'reflect') { _feed.sent(item); return; }
    if (item.jobId) _ackDelivered(item.jobId);
  },
  claim: _claimDelivery,
  revise: (texts) => currentQuestionTexts(texts),
  // The Overseer finished speaking the reply to a release: those results
  // and track updates are read (voice_read_state.py). The sound being off
  // (muted, on hold) means the reply was not heard.
  onSpoken: (items) => _postRead({
    via: 'spoken',
    jobs: items.filter(i => i.source === 'job' && i.jobId).map(i => i.jobId),
    updates: items.filter(i => i.source === 'track' && i.updateId)
      .map(i => i.updateId),
  }),
  canHear: () => !_soundMuted && !_holdMuted,
  onDropped: (items, why) => {
    // Told already: by another page, by list_reflect_asks, or by the
    // part of a reply said before a cut. Never said again on this page.
    for (const item of items) {
      if (!item.jobId || item.source === 'progress') continue;
      // The call that made the ask is up and tells it; if that call ends
      // first, the feed offers the result here again.
      if (item.refused === 'owner_live') _deliveredJobIds.delete(item.jobId);
      else _deliveredJobIds.add(item.jobId);
    }
    // droppedLogFields names each kind of item apart: a track update has
    // no job id, and a progress line carries its ask's.
    turnLogEvent('delivery_dropped', { why, ...droppedLogFields(items) });
  },
});

/**
 * Ask the server which queued items this page may tell (POST
 * /voice/deliver/claim, voice_delivery.py). An ask's result goes to the
 * call that made the ask while that call is up, else to the first page
 * that claims it; a result read out through list_reflect_asks is
 * refused; a report notice is told once per user. Returns the won
 * claimKey()s; throws when the server gave no answer.
 */
async function _claimDelivery(items) {
  const sid = _serverSessionId || '';
  const jobs = items.filter(i => i.source !== 'report' && i.jobId).map(i => i.jobId);
  const reports = items.filter(i => i.source === 'report' && i.reportId).map(i => i.reportId);
  const updates = items.filter(i => i.source === 'track' && i.updateId).map(i => i.updateId);
  const r = await fetch('/voice/deliver/claim', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ jobs, reports, updates, session_id: sid }),
  });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  const data = await r.json();
  // Only an item the server names in `refused` is held back; anything
  // else goes out (a repeat is better than a lost result).
  const refused = (data && data.refused) || {};
  const won = new Set();
  for (const item of items) {
    item.claimedBy = sid;
    const key = item.source === 'report' ? item.reportId
      : item.source === 'track' ? item.updateId : item.jobId;
    if (key && refused[key]) item.refused = refused[key];
    else won.add(claimKey(item));
  }
  return won;
}

/** The call ended before these claimed items were sent: give the
 *  claims back so the next live call tells them. */
function _unclaimDelivery(items) {
  const bySession = new Map();
  for (const item of items) {
    if (!item.claimed || item.sent) continue;
    const sid = item.claimedBy || '';
    if (!bySession.has(sid)) bySession.set(sid, { jobs: [], reports: [], updates: [] });
    const b = bySession.get(sid);
    if (item.source === 'report') { if (item.reportId) b.reports.push(item.reportId); }
    else if (item.source === 'track') { if (item.updateId) b.updates.push(item.updateId); }
    else if (item.jobId) b.jobs.push(item.jobId);
  }
  for (const [sid, b] of bySession) {
    fetch('/voice/deliver/unclaim', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...b, session_id: sid }),
    }).catch((err) => console.warn('[voice] could not give back claims', err));
  }
}

/** A reply to a release was cut: its items are dropped (voice-queue.js noteCut). */
function _noteCut() {
  const { dropped } = _queue.noteCut();
  _progress.onCut(dropped);
  // The cut item stays unread (never dropped for good): the count line
  // is owed again (weblab voice-unread-reminder).
  if (_unread) _unread.noteCut();
}

/** Start this call's unread reminder (weblab voice-unread-reminder). */
function _startUnread() {
  _stopUnread();
  if (_unreadLab === 'C' || !_session) return;
  _unread = new UnreadReminder({
    mode: _unreadLab,
    floor,
    fetchCounts: async () => {
      const r = await fetch('/voice/unread');
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    },
    sendContext: (text) => { try { if (_session) _session.send_context(text); } catch (_) { /* ignore */ } },
    enqueue: (item) => _queue.enqueue(item),
  });
  _unread.start();
}

function _stopUnread() {
  if (_unread) _unread.stop();
  _unread = null;
}

/**
 * The originator talked over a reply the page sent (a result, progress
 * line, track update or report notice) and the provider sent no
 * interruption: the page cuts it itself (voice-barge-in.js). The audio
 * is muted, the reply's items are dropped like any cut, and the mute is
 * given back when the old audio is over.
 */
const _bargeGuard = new BargeInGuard({
  canBarge: () => _providerName !== 'gemini_live' && _queue.replyInFlight(),
  micLevel: () => (_session && _session.input_level ? _session.input_level() : 0),
  outputLevel: () => (_session && _session.output_level ? _session.output_level() : 0),
  onBarge: () => {
    _bargeMuted = true;
    _applyOutput();
    turnLogEvent('barge_in_client', {
      floor: floor.snapshot(), meter: _bargeGuard.micFrozen ? 'frozen' : 'live',
    });
    _music.onInterruption({ source: 'client_vad', event: null });
    _noteCut();
  },
  onRelease: () => {
    _bargeMuted = false;
    _applyOutput();
    turnLogEvent('barge_in_release', {});
  },
  onMicMeter: (m) => turnLogEvent('meter', m),
});

/**
 * Release-gate hook. Nothing queued is sent while any gate's predicate
 * returns false, even when the floor is QUIET. The Overseer hold
 * (design.voice-overseer-hold) plugs in here as one gate.
 */
export function addReleaseGate(name, predicate) { _queue.addGate(name, predicate); }
export function removeReleaseGate(name) { _queue.removeGate(name); }

/**
 * The Overseer hold (design.voice-overseer-hold H2): hold(reason) mutes
 * Overseer audio, closes the 'overseer-hold' release gate and pauses
 * music until a resume word or resume(). It lasts one conversation.
 */
const _hold = new OverseerHold({
  getSession: () => _session,
  addGate: addReleaseGate,
  removeGate: removeReleaseGate,
  // The hold's mute and the originator's Mute sound share mute_output:
  // the audio plays only when neither holds it, so a hold's resume never
  // unmutes a call the originator muted.
  muteOutput: (on) => { _holdMuted = !!on; _applyOutput(); },
  pauseMusic: () => _music.holdPause(),
  resumeMusic: () => _music.holdResume(),
  log: turnLogEvent,
  // The mic to the provider stays on during a hold (originator,
  // 2026-12-20): held speech is heard, transcribed and logged.
  onBack: () => _sendHoldEnded(),
  onChange: () => { _scribe.setHeld(_hold.isHeld()); _emit(); },
});

/**
 * The mic watch (originator bug 47e0f598, 2026-12-20). A mic that reads
 * flat for 5 s in a call raises the "Your mic isn't being heard" strip,
 * restarts the input once and holds read-outs until sound comes back.
 * The browser taking the mic is not a stall; see voice-mic-watch.js.
 */
const MIC_GATE = 'mic-stall';
const MIC_RESTART_GAP_MS = 400;

/** One restart of the input: off, a short gap, on. */
async function _restartMic() {
  const s = _session;
  if (!s) return;
  s.set_mic(false);
  await new Promise((r) => setTimeout(r, MIC_RESTART_GAP_MS));
  // Still the same call, and the originator has not muted it meanwhile.
  if (_session === s && !_muted) s.set_mic(true);
}

/** Where the call's audio goes (CarPlay, Bluetooth, the phone). */
const _routeLog = createRouteLog({ log: (kind, data) => turnLogEvent(kind, data) });

const _micWatch = createMicWatch({
  inputLevel: () => { try { return _session ? _session.input_level() : 0; } catch (_) { return 0; } },
  expectMic: () => !!_session && !_muted,
  restart: _restartMic,
  onStall: () => {
    _micStall = true;
    addReleaseGate(MIC_GATE, () => false);
    _emit();
  },
  onRecover: () => {
    _micStall = false;
    removeReleaseGate(MIC_GATE);
    _emit();
  },
  log: (kind, data) => turnLogEvent(kind, data),
});

/** getUserMedia wrappers stack: the start's timing wrapper and the
 *  call-long mic tap are both on it, and they come off in either order.
 *  A wrapper that is not on top when it comes off goes dead (it passes
 *  calls straight through); when the wrapper above it comes off too,
 *  every dead one under it is taken off with it, so the browser's own
 *  function is back once both are done. */
const _gumLayers = [];
function _gumPush(md, make) {
  const layer = { md, orig: md.getUserMedia, wrapped: null, dead: false };
  layer.wrapped = make(layer.orig, layer);
  try { md.getUserMedia = layer.wrapped; } catch (_) { return null; }
  _gumLayers.push(layer);
  return layer;
}
function _gumPop(layer) {
  if (!layer) return;
  layer.dead = true;
  for (let top = _gumLayers[_gumLayers.length - 1]; top && top.dead;
       top = _gumLayers[_gumLayers.length - 1]) {
    try { if (top.md.getUserMedia === top.wrapped) top.md.getUserMedia = top.orig; } catch (_) { /* ignore */ }
    _gumLayers.pop();
  }
}

/** Streams the provider's client opens during the call (it restarts a
 *  mic the browser took) reach the watch through a getUserMedia wrapper
 *  that lasts as long as the call. */
let _micTapOff = null;
function _micTapOn() {
  if (_micTapOff) return;
  const md = (typeof navigator !== 'undefined') ? navigator.mediaDevices : null;
  if (!md || typeof md.getUserMedia !== 'function') return;
  const layer = _gumPush(md, (orig, self) => function (...args) {
    const asked = orig.apply(md, args);
    if (!self.dead) {
      Promise.resolve(asked).then((stream) => {
        if (!self.dead) {
          try { _micWatch.noteStream(stream); } catch (_) { /* ignore */ }
          try { _scribe.noteStream(stream); } catch (_) { /* ignore */ }
          try { _routeLog.noteStream(stream); } catch (_) { /* ignore */ }
        }
      }, () => {});
    }
    return asked;
  });
  if (!layer) return;
  _micTapOff = () => {
    _micTapOff = null;
    _gumPop(layer);
  };
}

/** The call is over: stop watching and clear the strip and the gate. */
function _micWatchEnd() {
  try { _micWatch.stop(); } catch (_) { /* ignore */ }
  try { _routeLog.stop(); } catch (_) { /* ignore */ }
  if (_micTapOff) _micTapOff();
  if (_micStall) {
    _micStall = false;
    removeReleaseGate(MIC_GATE);
    _emit();
  }
}

/** True while the Overseer is on hold (tests, H3 indicator). */
export function isHeld() { return _hold.isHeld(); }

/**
 * The live mic as `n` voice-band levels 0..1 (the call bar's Listening
 * icon). Null when no level can be read: no call, the mic closed, or no
 * analyser. Reads the dead-mic watch's analyser; opens nothing.
 */
export function getInputBands(n) {
  if (!_live) return null;
  try { return _micWatch.readBands(n); } catch (_) { return null; }
}

/** Ms the mic input has read flat (exactly zero), 0 when it is not; see the mic watch's flatMs. */
export function getInputFlatMs() {
  if (!_live) return 0;
  try { return _micWatch.flatMs(); } catch (_) { return 0; }
}

/** Tap to wake: ends a hold by hand (the hold indicator). */
export function wakeHold() { return _hold.wake(); }

/** Hold the live call from a control of the page's own (the iPhone lock
 *  screen's Pause): the same hold as the spoken word, silent at once.
 *  False with no live call. */
export function holdCall(reason) {
  if (!_live || !_session) return false;
  _hold.start({ reason }, { muteNow: true });
  return true;
}

/** A hold ended with no words to answer: the Overseer says it is back. */
function _sendHoldEnded() {
  if (!_live || !_session) return;
  floor.expectReply();
  try { _session.send_user_text(HOLD_ENDED_TEXT); } catch (err) {
    console.warn('[voice] hold ended note failed', err);
  }
}

/** Session over: empty the queue; unsent asks stay undelivered. */
function _dropQueue() {
  // A hold lasts only for its conversation and is never restored.
  _hold.clear('session_end');
  _holdMuted = false;
  _stopUnread();
  _bargeGuard.reset();
  _bargeMuted = false;
  floor.stop();
  // Tool calls with no reply left to wait for are drawn now.
  _steps.reset();
  const unsent = _queue.clear();
  for (const item of unsent) {
    if (item.jobId && item.source !== 'progress') _deliveredJobIds.delete(item.jobId);
  }
  _unclaimDelivery(unsent);
  _progress.reset();
  _askedThisCall.clear();
  _trackSeen.clear();
  _said.reset();
}

/**
 * Page tool wrapper: a tool return makes the Overseer reply, so the
 * floor expects one. A sync tool stays sync; an async one is awaited.
 */
function _tool(fn) {
  return (params) => {
    let out;
    try {
      out = fn(params);
    } catch (err) {
      floor.expectReply();
      throw err;
    }
    if (out && typeof out.then === 'function') {
      return out.finally(() => floor.expectReply());
    }
    floor.expectReply();
    return out;
  };
}

// ── Typed lines (typed input on /voice, 2026-12-18) ──────────────────
// The originator types to the Overseer. During a call the line is a
// user turn marked [TYPED] (voice-queue.js TYPED_PREFIX), sent at once.
// With no call our server answers it as text (POST /voice/text,
// voice_text.py): no voice provider, nothing spoken (originator
// directive 030e5934, 2026-12-19). The server keeps the line and the
// reply in the context window, so a later call continues from them.

/** How long a line typed before the call was up waits for the
 *  Overseer's opening line before it is sent anyway (ms). */
export const TYPED_WAIT_MS = 4000;
/** The row drawn while the server writes a typed reply. */
export const TYPED_PENDING_TEXT = '…';

/** Send one typed line on the live conversation. */
function _sendTyped(words) {
  // A typed line is a new turn of the originator's, not a relay.
  _userTurn += 1;
  _toolCalledThisTurn = false;
  _musicToolThisTurn = false;
  _relayTurn = false;
  // It is always meant for the Overseer: it ends a hold.
  _hold.onTyped(words);
  // A reply follows; queued results wait for the end of it.
  floor.expectReply();
  _queue.holdForTurn('typed');
  try {
    _session.send_user_text(TYPED_PREFIX + words);
  } catch (err) {
    _row('correction', 'Not sent: ' + ((err && err.message) || err));
    return false;
  }
  return true;
}

/** The opening line is over (or TYPED_WAIT_MS passed): send what waits. */
function _flushTyped() {
  clearTimeout(_typedTimer);
  _typedTimer = null;
  _awaitOpening = false;
  if (!_session) {
    // connected fired before connect() returned the connection.
    if (_live) _typedTimer = setTimeout(_flushTyped, 100);
    return;
  }
  for (const words of _typedWaiting.splice(0)) {
    const note = _typedNotes.get(words);
    if (note && _typedNotes.delete(words)) _session.send_context(note);
    _sendTyped(words);
  }
}

// ── Typed lines with images (weblab voice-look-at-page) ──────────────
// The Overseer gets the description before the line that carries the
// image, so the line waits for it, and later lines wait behind that one.
let _imageChain = Promise.resolve();
let _imageWaits = 0;
const _typedNotes = new Map();   // line -> its note, sent just before it

/** Describe a sent message's images and tell a live call of them. */
export async function noteAttachedImages(text) {
  if (!hasAttachedImage(text)) return;
  const note = await imageNote(text);
  try { if (note && _session) _session.send_context(note); } catch (_) { /* ignore */ }
}

function _sendAfterImages(words) {
  _imageWaits += 1;
  _imageChain = _imageChain.then(async () => {
    const note = hasAttachedImage(words) ? await imageNote(words) : '';
    _imageWaits -= 1;
    if (!_session && !_connecting) {
      _row('correction', 'Your typed line was not sent: the call ended.');
    } else if (_session && !_awaitOpening) {
      if (note) _session.send_context(note);
      _sendTyped(words);
    } else {
      if (note) _typedNotes.set(words, note);
      _typedWaiting.push(words);
    }
  }).catch((err) => console.warn('[voice] typed line with an image not sent', err));
}

/** The conversation is over or never started: lines still waiting were
 *  not sent, and a row under them says why (a phrase). */
function _textReset(why) {
  clearTimeout(_typedTimer);
  _typedTimer = null;
  _awaitOpening = false;
  const lost = _typedWaiting.splice(0);
  if (lost.length) {
    _row('correction', (lost.length === 1 ? 'Your typed line was not sent: '
      : 'Your ' + lost.length + ' typed lines were not sent: ') + why + '.');
  }
}

/** Drop the entry with this seq from the transcript. */
function _dropRow(seq) {
  const next = _transcript.filter(e => e.seq !== seq);
  if (next.length === _transcript.length) return;
  _transcript = next;
  _emit();
}

/**
 * A line typed with no call: our server answers it (POST /voice/text)
 * and the reply is drawn as an Overseer row; nothing is spoken and no
 * voice provider is reached. A tentative row shows while it writes. An
 * ask the reply started gets its handoff row and chip, as in a call.
 */
async function _sendNoCall(words) {
  const pendingId = 'typed-' + (++_seq);
  _textPending += 1;
  _partialRow(pendingId, 'overseer', TYPED_PENDING_TEXT);
  let data = null;
  let problem = '';
  try {
    const r = await fetch('/voice/text', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: words, page: _pageId }),
    });
    try { data = await r.json(); } catch (_) { data = null; }
    if (!r.ok || !data || typeof data.reply !== 'string') {
      problem = (data && data.error) || ('the server answered ' + r.status);
    }
  } catch (err) {
    problem = (err && err.message) || String(err);
  }
  _textPending -= 1;
  const seq = _partialRows.get(pendingId);
  _partialRows.delete(pendingId);
  if (seq !== undefined) _dropRow(seq);
  if (data && data.control_session_id) setControlSession(data.control_session_id);
  const asks = (data && Array.isArray(data.asks)) ? data.asks : [];
  if (asks.length) await reattachJobs(new Set(asks));
  if (problem) {
    _row('correction', 'The Overseer did not answer your typed line: ' + problem);
    return false;
  }
  _row('overseer', data.reply);
  const steps = Array.isArray(data.steps) ? data.steps : [];
  if (steps.length) {
    const at = Date.now();
    _addEntry({ kind: 'row', role: STEPS_ROLE, text: '', at: new Date(at).toISOString(), steps });
    _recordSteps(steps, at);
  }
  return true;
}

/**
 * The originator typed a line. During a call it goes out at once as a
 * [TYPED] user turn (after the opening line while the call connects).
 * With no call our server answers it as text (_sendNoCall). Its row is
 * drawn now. False when nothing was taken (empty).
 * @param {string} text
 * `opts.chip` is the label of the suggestion chip the line began with
 * and `opts.go` that chip's go command (absent when the added words are
 * not part of one command).
 * @param {string} text
 * @param {{tapAt?: number, page?: string, chip?: string, go?: string}} [opts]
 */
export async function sendTyped(text, opts) {
  const words = String(text == null ? '' : text).trim();
  if (!words) return false;
  // A line addressed to Reflect (@reflect, or the To chip) goes to its
  // own session, with a call and with none, and skips the go matcher and
  // the Overseer. Only typed lines get here; speech never does.
  // A typed slash command ("/go ...", "/clear") is the page's own and never
  // goes to the Overseer or becomes an ask, whatever the To chip says.
  const slash = matchSlash(words, { typed: true });
  if (slash) return _slashTyped(words, slash);
  if (opts && opts.chip) {
    if (opts.go && _chipTyped(words, opts.go)) return true;
    // A chip's line the page did not run: counted, with where it went.
    turnLogEvent('chip_passed', { label: opts.chip, call: _state !== 'off', to: _to });
  }
  // `to` is where the chip pointed when a queued line was sent.
  const route = parseTarget(words, (opts && opts.to) || _to);
  if (route.target === 'reflect') {
    if (!route.text) return false;
    noteAttachedImages(route.text).catch(() => {});
    return _reflect.send(route.text);
  }
  _row('you', words, '', '', { typed: true });
  // A go command typed is run by the page, as a spoken one is, with a
  // call and with none: it never reaches the Overseer or /voice/text
  // (originator, 2026-12-21: "How come go type messages don't do go to?").
  if (_goFromTyped(words)) return true;
  // With a call the line goes to the voice provider only, so the server
  // keeps a copy for the originator's other devices (no call: POST
  // /voice/text keeps it).
  if (_session || _connecting) _recordTypedLine(words);
  if ((_session || _connecting) && (_imageWaits || hasAttachedImage(words))) {
    _sendAfterImages(words);
    return true;
  }
  if (_session && !_awaitOpening) return _sendTyped(words);
  if (_session || _connecting) {
    _typedWaiting.push(words);
    return true;
  }
  // Not waited for: the box clears now and the reply is drawn when it
  // comes.
  _sendNoCall(words).catch((err) => console.warn('[voice] typed reply failed', err));
  return true;
}

// Track updates this page has queued, by id: the feed offers an update
// again until the server hears it was said.
const _trackSeen = new Set();

/**
 * Feed callback: lines a worker posted on an ask (reflect ask update)
 * that no Overseer has said. One that belongs to this page's control
 * session waits in the turn queue for the next pause, then goes out as a
 * [TRACK UPDATE] message, even when its ask finished long ago.
 */
function _onTrackUpdates(updates) {
  if (!_session) return;
  const fresh = [];
  for (const u of updates) {
    if (!u || !u.id || _trackSeen.has(u.id)) continue;
    if (!_ours({ control_session_id: u.control_session_id })) continue;
    _trackSeen.add(u.id);
    fresh.push({
      source: 'track',
      updateId: u.id,
      text: `${u.track || 'A track'} on the ask "${_short(u.ask_text || '', 80)}": ` +
        `${u.text || ''}`,
    });
  }
  if (fresh.length) _queue.enqueueAll(fresh);
}

/** Tell the Overseer of each alarm at once. On hold it waits for the next
 *  poll after the hold ends (the phone has already had the push). */
const _alarmsSaid = new Set();
function _onAlarms(alarms) {
  if (!_session || !_live || _holdView().held) return;
  for (const a of alarms) {
    if (!a || !a.id || _alarmsSaid.has(a.id)) continue;
    try {
      _session.send_user_text(ALARM_PREFIX + (a.text || ''));
    } catch (err) {
      console.warn('[voice] alarm not told', err);
      continue;   // the next poll offers it again
    }
    _alarmsSaid.add(a.id);
    floor.expectReply();
    fetch(`/voice/alarm/${encodeURIComponent(a.id)}/spoken`, { method: 'POST' })
      .catch((err) => console.warn('[voice] could not ack alarm', a.id, err));
  }
}

/** Tell the server the Overseer was given this track update. */
async function _ackTrackSpoken(updateId) {
  try {
    await fetch(`/voice/track-update/${encodeURIComponent(updateId)}/spoken`,
                { method: 'POST' });
  } catch (err) {
    console.warn('[voice] could not ack track update', updateId, err);
  }
}

/** Ask the server which ledger answer a list_reflect_asks response event
 *  is about: its token, '' when there is none, null when it cannot say. */
async function _claimPulled(sid) {
  try {
    const r = await fetch('/voice/asks/pulled-claim', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session: sid }),
    });
    // null: the server has no such route (an older server); the read is
    // then posted for the whole session, as before.
    if (!r || !r.ok) return null;
    return String((await r.json()).token || '');
  } catch (err) {
    console.warn('[voice] could not claim the ledger answer', err);
    return null;
  }
}

/**
 * Tell the server results were read: {via: 'spoken' | 'shown', jobs,
 * updates} or {via: 'spoken', pulled_session, pulled_token} (POST
 * /voice/asks/read).
 * It records state only; a failure is logged and the result stays unread.
 */
async function _postRead(body) {
  const empty = !(body.jobs && body.jobs.length) &&
    !(body.updates && body.updates.length) && !body.pulled_session;
  if (empty) return;
  try {
    await fetch('/voice/asks/read', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch (err) {
    console.warn('[voice] could not record read state', err);
  }
}

// Results drawn into the chat while no call was up and the chat was not
// on screen: read (via 'shown') once it is.
const _unseen = new Set();
let _chatShown = false;

/** The page says whether the Overseer chat is on screen (its transcript
 *  is mounted). Results that landed while it was not count as seen once
 *  it is, if the tab is visible. */
export function setChatShown(on) {
  _chatShown = !!on;
  _mocks.setShown(_chatShown);
  _mirror.setShown(_chatShown);
  _flushSeen();
}

/** The page says whether its tab is visible (it owns the DOM, this module
 *  does not). Results that landed while the tab was hidden count as seen
 *  once it is visible again, if the chat is on screen. */
let _pageVisible = true;
export function setPageVisible(on) {
  _pageVisible = !!on;
  _mocks.setVisible(_pageVisible);
  _mirror.setVisible(_pageVisible);
  _flushSeen();
}

function _flushSeen() {
  if (!_unseen.size || !_chatShown || !_pageVisible || _session) return;
  const jobs = Array.from(_unseen);
  _unseen.clear();
  _postRead({ via: 'shown', jobs });
}

/** Tell the server this job's result reached the Overseer. */
async function _ackDelivered(jobId) {
  try {
    await fetch(`/voice/job/${encodeURIComponent(jobId)}/delivered`,
                { method: 'POST' });
  } catch (err) {
    console.warn('[voice] could not ack delivery of', jobId, err);
  }
}

/** Add or refresh a ledger entry from a server job record. */
function _ledgerFromServer(job) {
  let entry = _jobLedger.get(job.job_id);
  if (!entry) {
    entry = {
      id: job.job_id,
      request: job.text || '',
      status: 'pending',
      result: null,
      startedAt: job.started_at || new Date().toISOString(),
      finishedAt: null,
      // An addendum: the ask it was added to, and that ask's words.
      parent: job.parent || '',
      parentText: job.parent_text || '',
    };
    _jobLedger.set(job.job_id, entry);
  }
  return entry;
}

/** The words of the ask a job was made for ('' when unknown). */
function _askOf(jobId) {
  const entry = _jobLedger.get(jobId);
  return entry ? entry.request || '' : '';
}

/** The line above an addendum's reply row: what it answers. */
function _replyRef(jobId) {
  const entry = _jobLedger.get(jobId);
  if (!entry || !entry.parent) return '';
  return 'Answer to the addendum: ' + _short(entry.request, 60);
}

// Seqs of restored result rows a late result has already matched.
const _matchedRestored = new Set();

/**
 * The result row of a job that finished while this page was away. The
 * restored chat (the display record) may already show it: then nothing is
 * drawn. Otherwise it is drawn at its finish time, in time order among the
 * restored rows, not at the bottom with the time of this load. Recorded
 * once in the display record either way (the server keeps one copy).
 */
function _lateResultRow(jobId, text, finishedAt) {
  const ref = _replyRef(jobId);
  const ask = _askOf(jobId);
  const askId = _askIdOf(jobId);
  const have = _transcript.find(e => e.kind === 'row' && e.restored
    && e.role === 'reflect' && e.text === text && !_matchedRestored.has(e.seq));
  if (have) { _matchedRestored.add(have.seq); return; }
  const when = Date.parse(finishedAt || '');
  const divider = _transcript.find(e => e.kind === 'divider');
  const edge = divider ? Date.parse(divider.at) : NaN;
  if (!Number.isNaN(when) && !Number.isNaN(edge) && when <= edge) {
    const entry = { kind: 'row', role: 'reflect', text, at: finishedAt, askId };
    if (ref) entry.ref = ref;
    if (ask) entry.ask = ask;
    const [seq] = _insertRestored([entry]);
    _matchedRestored.add(seq);
    _recordDisplay('reflect', text, ref, ask, askId);
    return;
  }
  _row('reflect', text, ref, ask, { askId, at: Number.isNaN(when) ? '' : finishedAt });
}

/**
 * One way out for every finished job, whichever path saw it end (this
 * page's poll, reattach, or the feed's late `jobs`). Updates the ledger,
 * shows the result once, and queues it for the Overseer if a session is
 * live; the queue acks it when it is sent. Without a live session (or if
 * the session ends before it is sent) the job stays undelivered on the
 * server and the feed offers it again once the page is live.
 *
 * @param {string} jobId
 * @param {string} status  final status
 * @param {string} text    describeResult() text
 * @param {Object} opts    {late: bool, request: string, shown: bool}
 */
function _finishJob(jobId, status, text, opts = {}) {
  const entry = _jobLedger.get(jobId);
  if (entry && entry.status === 'pending') {
    entry.status = status;
    entry.result = text;
    entry.finishedAt = new Date().toISOString();
  }
  if (_activeJobId === jobId) _activeJobId = null;
  if (status === 'cancelled') return;
  if (opts.shown) _shownJobIds.add(jobId);
  if (!_shownJobIds.has(jobId)) {
    _shownJobIds.add(jobId);
    if (opts.late) _lateResultRow(jobId, text || '(no reply)', opts.finishedAt);
    else _row('reflect', text || '(no reply)', _replyRef(jobId), _askOf(jobId), { askId: _askIdOf(jobId) });
  }
  // The result is in the chat in full, drawn by the poll or just above.
  // With no call up, it is read once the chat is on screen (typed chat;
  // its read state is "shown"). On a call it is read when the Overseer
  // has said it (_queue onSpoken).
  if (!_session && text) {
    _unseen.add(jobId);
    _flushSeen();
  }
  if (!_session || _deliveredJobIds.has(jobId)) return;
  _deliveredJobIds.add(jobId);
  if (!text) { _ackDelivered(jobId); return; }
  const req = opts.request || (entry && entry.request) || '';
  let said = text;
  if (entry && entry.parent) {
    // The reply to an addendum is marked as such, so the Overseer gives
    // it as the answer to that addition and not as a new ask (FR33).
    const lead = `Answer to the addendum "${_short(entry.request)}"` +
      (entry.parentText
        ? `, which was added to the ask "${_short(entry.parentText)}"` : '');
    said = opts.late
      ? `${lead}. It finished while the page was away: ${text}`
      : `${lead}: ${text}`;
  } else if (opts.late && req) {
    said = `Result of the earlier ask "${req}", which finished while the ` +
      `page was away: ${text}`;
  }
  // An update of this ask was spoken and not cut off: the Overseer says
  // what the result adds, not those findings again.
  const already = _progress.alreadySaidLine(jobId);
  _progress.forget(jobId);
  if (already) said = `${already}\n${said}`;
  _queue.enqueue({ source: 'job', jobId, text: said });
}

/**
 * Feed items (design.voice-turn-queue U2). Every batch still shows as
 * silent rows at once (D7) and reaches the Overseer as a [SUBSTRATE
 * REPORTS] background note (voice-feed.js). Items that landed during the
 * session also wait in the turn queue for a spoken [REPORT NOTICE] at the
 * next pause. The seed batch is restored context, never a notice. All
 * landed items qualify until the report notice setting (U5).
 */
function _onFeedItems(items, meta = {}) {
  _landed(items, meta);
  if (meta.isSeed || !_session) return;
  // One enqueue for the batch: a poll that brings two reports gives one
  // "2 new reports" notice, not two notices back to back.
  _queue.enqueueAll(items.map(it => ({
    source: 'report',
    reportId: it.id,
    track: it.track || '',
    kind: it.kind || 'report',
    subject: it.subject || '',
    summary: it.summary || '',
    needsOriginator: !!it.needs_originator,
  })));
}

/** Poll a job; its end goes through _finishJob. */
function _pollJob(jobId) {
  startPoll(jobId, (finalStatus, result) => {
    _finishJob(jobId, finalStatus, result, { shown: true });
  }, {
    ..._jobSink,
    // The poll shows the reply row itself; an addendum's reply says so.
    row: (role, text) => _row(role, text, _replyRef(jobId), _askOf(jobId), { askId: _askIdOf(jobId) }),
  });
}

/**
 * Show an addendum this call just made (by the page's tool, or by the
 * server's): the "Added to ask" row naming the ask, a ledger entry and a poll. The ask's chip counts it.
 */
function _adoptAddendum(job) {
  _ledgerFromServer(job);
  _row('addendum', job.text || '', _short(job.parent_text || '', 80), '', { askId: job.parent });
  if (job.status === 'running') {
    _activeJobId = job.job_id;
    if (!isPolling(job.job_id)) _pollJob(job.job_id);
  }
}

/**
 * True if a server job belongs to this page's control session. Jobs of
 * another conversation (an earlier one, before "New conversation", or a
 * test session) are never shown or spoken here.
 */
function _ours(job) {
  return !_controlSessionId || !job.control_session_id ||
    job.control_session_id === _controlSessionId;
}

/** Set the control session this page shows (boot, new conversation). */
export function setControlSession(id) {
  if (id) _controlSessionId = id;
}

/** Feed callback: finished jobs no live page has delivered yet. */
async function _onLateJobs(jobs) {
  // The restored chat shows the results it already holds; wait for it.
  if (_restorePromise) { try { await _restorePromise; } catch (_) { /* ignore */ } }
  for (const job of jobs) {
    if (!_ours(job)) continue;
    if (isPolling(job.job_id)) continue;  // its poll will finish it
    _ledgerFromServer(job);
    _finishJob(job.job_id, job.status,
               describeResult(job.status, job.result),
               { late: true, request: job.text, finishedAt: job.finished_at });
  }
}

/**
 * Pick up jobs after page load, page shown again, back online, or
 * session connect: resume polling running jobs, finish the others.
 */
export async function reattachJobs(typedAsks) {
  let data;
  try {
    const r = await fetch('/voice/jobs');
    if (!r.ok) return 0;
    data = await r.json();
  } catch (err) {
    console.warn('[voice] reattach failed:', err);
    return 0;
  }
  const late = [];
  let announced = 0;
  for (const job of (data.jobs || [])) {
    if (!_ours(job)) continue;
    // An ask the Overseer's server tool started for this page's call,
    // seen here for the first time: show the handoff as _askReflect does.
    // Or one a typed line with no call started (typedAsks, the ids POST
    // /voice/text answered).
    const typed = !!(typedAsks && typedAsks.has(job.job_id));
    if (((job.via === 'server_tool' && _session && _serverSessionId
          && job.voice_session_id === _serverSessionId) || typed)
        && !_jobLedger.has(job.job_id)) {
      announced += 1;
      // _serverAskAt, not _toolCalledThisTurn, tells the false-handoff
      // check about this ask: this code runs after an await, when the
      // turn the ask belongs to may already be over.
      if (!typed) {
        _serverAskAt = Date.now();
        _askedThisCall.add(job.job_id);
      }
      if (job.parent) {
        _adoptAddendum(job);
      } else {
        _row('handoff', job.text || '', '', '', { askId: job.job_id });
        if (job.status === 'running' && !typed) _activeJobId = job.job_id;
      }
    }
    _ledgerFromServer(job);
    if (job.status === 'running') {
      if (!isPolling(job.job_id)) _pollJob(job.job_id);
    } else if (TERMINAL.includes(job.status)) {
      late.push(job);
    }
  }
  if (late.length) await _onLateJobs(late);
  return announced;
}

/**
 * Pick up asks the server started for this call (ask_reflect as a
 * server tool): handoff row, ledger entry and poll, the
 * same things _askReflect does when the tool runs here. Returns how
 * many asks were new to this page. Called when the tool's response
 * event arrives and, as a backstop, when the heartbeat's count grows.
 */
function _pickUpServerAsks() {
  return reattachJobs();
}

/**
 * A tool the provider ran itself (a webhook tool, or skip_turn) has
 * answered. Its return makes the Overseer reply, as a client tool's
 * does, so the floor expects that reply.
 */
function _onProviderTool(evt) {
  const name = evt && evt.name;
  if (!_serverTools) return;
  if (name !== 'ask_reflect' && name !== 'list_reflect_asks'
      && name !== 'add_to_reflect_ask' && name !== 'list_activity'
      && name !== 'read' && name !== 'mark_read'
      && name !== 'dashboard_help' && name !== 'now' && name !== 'channel_info' && name !== 'track_config' && name !== 'look_at_image' && name !== 'claude_limits' && name !== 'box_status' && name !== 'hypermock' && name !== 'wake_brief' && name !== 'running_wakes' && name !== 'list_open_questions' && name !== 'show_question' && name !== 'answer_question' && name !== 'withdraw_question' && name !== 'check_already_answered' && name !== 'scry_sql' && name !== 'query'
      && name !== 'find_document' && name !== 'post_link') return;
  // The page's own tool calls are logged by the tool wrapper; a server
  // tool's only trace on the page is this event.
  turnLogEvent('server_tool', { tool: name, is_error: !!evt.is_error });
  _steps.server(name, !!evt.is_error);
  if (name === 'hypermock') _mocks.poke();
  floor.expectReply();
  if (name === 'post_link') {
    // The server wrote the row; this page draws it under the reply.
    if (!evt.is_error) {
      const seen = _overseerFinals;
      pendingLinkRows().then(rows => rows.forEach((r) => {
        // The answer was drawn while the row was fetched, or just before the tool event: draw the link now.
        const answered = _overseerFinals > seen || Date.now() - _lastOverseerFinalMs < ANSWER_JUST_DRAWN_MS;
        _queueLinks(r.text, answered ? 0 : LINKS_WAIT_MS);
      }));
    }
    return;
  }
  if (name === 'ask_reflect') {
    // The tool ran this turn, whatever it answered: the Overseer is not
    // claiming a handoff it never tried.
    _toolCalledThisTurn = true;
    if (evt.is_error) {
      // The same words the page shows when its own ask_reflect fails.
      _showError('ask_reflect failed: the server did not start the ask.');
    } else {
      _pickUpServerAsks();
    }
  } else if (name === 'add_to_reflect_ask') {
    _toolCalledThisTurn = true;
    if (evt.is_error) {
      _showError('add_to_reflect_ask failed: the server did not add it.');
    } else {
      // A refusal (added: false) made no job, so this finds nothing new.
      _pickUpServerAsks();
    }
  } else if (name === 'list_reflect_asks' && !evt.is_error && _serverSessionId) {
    // The server gave the Overseer its ledger and noted which finished
    // results were in this answer: they are read once the reply that
    // follows has been spoken to the end. The answer is told apart from
    // the ones before and after it (a read-through calls this tool once
    // per ask) by the token the server gives for it.
    const sid = _serverSessionId;
    const claim = _claimPulled(sid);
    _queue.watchReply(async () => {
      const token = await claim;
      if (token === '') return;     // the server gave no results in this answer
      _postRead(token === null
        ? { via: 'spoken', pulled_session: sid }
        : { via: 'spoken', pulled_session: sid, pulled_token: token });
    });
  }
}

/**
 * The Overseer said it handed a request to reflect and this page saw no
 * ask_reflect call in the turn. With server tools the ask is made on
 * the server, so look there before telling the Overseer it was not.
 */
async function _correctFalseHandoff() {
  if (_serverTools) {
    if (Date.now() - _serverAskAt < 15000) return;
    if (await _pickUpServerAsks()) return;
  }
  console.warn('[voice] false-handoff detected — injecting correction');
  _row('correction', '[Correction: No handoff was made — ask_reflect was not called]');
  if (_session) {
    _session.send_context(
      'SYSTEM CORRECTION: You just said you passed a request to ' +
      'reflect, but ask_reflect was not called in this turn. ' +
      'That was a false claim. If the originator wants something ' +
      'done, call ask_reflect(text) now.'
    );
  }
}

/**
 * ask_reflect page tool handler.
 * Called when the Overseer decides to send work to reflect
 * and the tool runs in the page (no server tools for this call).
 */
async function _askReflect({ text }, fromOverseer = false) {
  // The originator's last line went to Reflect ("at reflect"): no ask.
  if (_spoken.routedOpen()) return { routed_to_reflect: true, reason: ROUTED_REFUSAL };
  // Nor for a line the page ran itself ("scroll down", "close chat").
  if (fromOverseer && _viewAnswer && _viewAnswer.turn === _userTurn && _viewAnswer.answer.status !== 'unavailable') {
    return { status: 'not_sent', reason: 'The page ran that line itself; nothing was sent to reflect.',
      say: _viewAnswer.answer.say };
  }
  // What the originator said before the Overseer wrote this ask. An ask
  // the page makes for them (ask(), a typed line) was not written by the
  // Overseer and carries none.
  const said = fromOverseer ? _said.forAsk() : [];
  // Mark that the tool was actually called this turn — used by the
  // false-handoff detection in the agent_text handler.
  _toolCalledThisTurn = true;

  const sentSeq = _row('handoff', text);

  try {
    const r = await fetch('/voice/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      // voice_session_id: the result goes to this call while it is up.
      body: JSON.stringify({ text, control_session_id: _controlSessionId,
                             voice_session_id: _serverSessionId || '',
                             ...(said.length ? { said } : {}) }),
    });
    const data = await r.json();
    if (data.error) throw new Error(data.error);
    const jobId = data.job_id;
    _setAskId(sentSeq, jobId);
    _activeJobId = jobId;
    _askedThisCall.add(jobId);

    // Register in ledger
    _jobLedger.set(jobId, {
      id: jobId,
      request: text,
      status: 'pending',
      result: null,
      startedAt: new Date().toISOString(),
      finishedAt: null,
    });

    // Poll for result. _finishJob delivers it as a user message (which
    // triggers an agent turn) and not as context (which only provides
    // background and does not start a turn — causing the Overseer to
    // stay silent).
    _pollJob(jobId);

    // Return ask_id plus confirmation text. The system prompt instructs
    // the Overseer to speak this confirmation verbatim and add nothing
    // after it, binding "Handed to reflect." to an actual tool call.
    // The key is ask_id, not job_id: the Overseer reads it back.
    // The server words a read-back request's confirmation (FR39).
    return {
      ask_id: jobId,
      confirmation: data.confirmation || "Handed to reflect.",
    };
  } catch (err) {
    _showError('ask_reflect failed: ' + err.message);
    _setState('listening');
    // Throw so the tool's answer goes to the Overseer as an error
    // (tool_result with is_error). Returning {error:...} is sent as a
    // success regardless of content, making failures look like success
    // to the agent.
    throw err;
  }
}

/**
 * add_to_reflect_ask page tool handler: add `text` to the ask `ask_id`
 * (FR33). Runs here when the call has no server tools. A refusal (no
 * such ask, a cancelled ask) is returned to the Overseer as {added:
 * false, reason}; only a failed request throws.
 */
async function _addToReflectAsk({ ask_id, text, originator_asked_to_add }, fromOverseer = false) {
  if (_spoken.routedOpen()) return { added: false, routed_to_reflect: true, reason: ROUTED_REFUSAL };
  _toolCalledThisTurn = true;
  const said = fromOverseer ? _said.forAsk() : [];
  const id = String(ask_id || '').trim().replace(/^\[|\]$/g, '') || '-';
  let data;
  try {
    const r = await fetch(`/voice/job/${encodeURIComponent(id)}/addendum`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        originator_asked_to_add:
          originator_asked_to_add === true || originator_asked_to_add === 'true',
        ...(said.length ? { said } : {}),
      }),
    });
    data = await r.json();
    if (data.error) throw new Error(data.error);
  } catch (err) {
    _showError('add_to_reflect_ask failed: ' + err.message);
    throw err;
  }
  // Held: the originator did not say to add it. Nothing was added and
  // no row is shown; the Overseer says the question.
  if (data.ask_first) {
    return { added: false, ask_first: true, question: data.question || '' };
  }
  if (!data.added) return { added: false, reason: data.reason || '' };
  _adoptAddendum(data.job);
  return {
    added: true,
    ask_id: data.ask_id,
    addendum_id: data.addendum_id,
    confirmation: data.confirmation,
  };
}

// ── Timing of a call start ───────────────────────────────────────────
// Each start is timed phase by phase and reported once, to the server's
// load-report log (POST /ui/load-report, kind voice_connect; the file
// agent/runtime/state/ui-load-reports.jsonl). Nothing here changes what
// a start does.

function _now() {
  return (typeof performance !== 'undefined' && performance.now)
    ? performance.now() : Date.now();
}

/** How often the start asks again while another call of the user ends,
 *  and for how long at most (ms). */
const ENDING_POLL_MS = 500;
const ENDING_WAIT_MS = 20000;
/** A microphone request still open after this long is a prompt the
 *  user has to answer: the pill says so (ms). */
const MIC_PROMPT_MS = 400;
/** A connected call whose agent has not spoken after this long is
 *  reported without a first-speech time (ms). */
const AUDIO_WAIT_MS = 8000;

function _newMarks(opts) {
  const t0 = _now();
  const tapAt = opts && opts.tapAt;
  return {
    t0,
    // The page the tap was made on (the view passes it; the engine
    // reads no page state itself).
    page: (opts && typeof opts.page === 'string') ? opts.page : '',
    tap: (typeof tapAt === 'number' && tapAt <= t0 && t0 - tapAt < 60000) ? tapAt : null,
    tokenStart: null, tokenEnd: null, waits: 0,
    sdkAhead: _adapter.ready(), sdkReady: _adapter.ready() ? t0 : null,
    micMs: 0, micSeen: false,
    connected: null, audio: null, srv: null, sent: false, audioTimer: null,
    conv: null,
  };
}

/**
 * Time the microphone request the provider's client makes, without
 * changing it: getUserMedia is wrapped for the length of the start and
 * put back by the returned function. A request that stays open (the
 * permission prompt) moves the pill to the 'mic' phase.
 */
function _watchMic(attempt) {
  const md = (typeof navigator !== 'undefined') ? navigator.mediaDevices : null;
  if (!md || typeof md.getUserMedia !== 'function') return () => {};
  const layer = _gumPush(md, (orig, self) => function (...args) {
    if (self.dead) return orig.apply(md, args);
    const began = _now();
    const marks = attempt.marks;
    marks.micSeen = true;
    const slow = setTimeout(() => {
      if (!attempt.dropped && _connecting && _start === attempt) _setConnectPhase('mic');
    }, MIC_PROMPT_MS);
    const done = () => {
      clearTimeout(slow);
      marks.micMs += _now() - began;
      if (!attempt.dropped && _start === attempt && _connectPhase === 'mic') _setConnectPhase('rtc');
    };
    const asked = orig.apply(md, args);
    // The clean-track recorder records this same stream (no second mic).
    Promise.resolve(asked).then((stream) => {
      done();
      try { cleanTrack.noteStream(stream); } catch (_) { /* never break the call */ }
      try { _micWatch.noteStream(stream); } catch (_) { /* never break the call */ }
      try { _routeLog.noteStream(stream); } catch (_) { /* never break the call */ }
      try { _scribe.noteStream(stream); } catch (_) { /* never break the call */ }
    }, done);
    return asked;
  });
  if (!layer) return () => {};
  return () => _gumPop(layer);
}

/** The agent is speaking: the first time after a connect ends the timing. */
function _noteFirstAudio(marks) {
  if (!marks || marks.audio !== null || marks.connected === null) return;
  marks.audio = _now();
  _sendConnectReport(marks, 'audio');
}

/** Send the start's timing once. outcome: 'audio' (the agent spoke),
 *  'connected' (connected, no speech seen), 'cancel', 'timeout',
 *  'error', 'busy', 'active' (another call of the user did not end in
 *  time) or 'superseded' (a later start of the user took over).
 *  err and stage: for a start that failed, the error and where. */
function _sendConnectReport(marks, outcome, err, stage) {
  if (!marks || marks.sent) return;
  marks.sent = true;
  clearTimeout(marks.audioTimer);
  const ms = (a, b) => (a === null || b === null ? undefined : Math.max(0, Math.round(b - a)));
  const begun = marks.tap !== null ? marks.tap : marks.t0;
  const ready = (marks.tokenEnd !== null && marks.sdkReady !== null)
    ? Math.max(marks.tokenEnd, marks.sdkReady) : null;
  const ev = {
    kind: 'voice_connect',
    outcome,
    session: _serverSessionId || _lastSessionId || '',
    load_ms: marks.tap !== null ? ms(marks.tap, marks.t0) : undefined,
    token_ms: ms(marks.tokenStart, marks.tokenEnd),
    waits: marks.waits,
    sdk_ms: ms(marks.t0, marks.sdkReady),
    sdk_ahead: marks.sdkAhead ? 1 : 0,
    mic_ms: marks.micSeen ? Math.round(marks.micMs) : undefined,
    rtc_ms: ms(ready, marks.connected),
    connect_ms: ms(marks.t0, marks.connected),
    audio_ms: ms(marks.connected, marks.audio),
    total_ms: ms(begun, marks.audio),
  };
  // A start that failed says where and why: stage (token, load, mic,
  // signaling, connect, or the phase a timeout stopped in), the error's
  // text with any detail the adapter added, and its code.
  if (stage) ev.stage = String(stage);
  if (err) {
    const msg = String((err && err.message) || err);
    ev.error = (err && err.detail ? msg + ' [' + err.detail + ']' : msg).slice(0, 500);
    const code = err && (err.code || err.httpStatus || err.name);
    if (code) ev.error_code = String(code).slice(0, 80);
    if (err && err.stage) ev.stage = String(err.stage);
  }
  const srv = marks.srv;
  if (srv && typeof srv === 'object') {
    ev.srv_upkeep_ms = srv.upkeep_ms;
    ev.srv_prepare_ms = srv.prepare_ms;
    ev.srv_token_ms = srv.token_ms;
    ev.srv_total_ms = srv.total_ms;
    ev.token_ahead = srv.token_ahead;
    ev.prepare_call = srv.prepare_call;
  }
  console.log('[voice] connect timing', JSON.stringify(ev));
  try {
    const sent = fetch('/ui/load-report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: marks.page, events: [ev] }),
      keepalive: true,
    });
    if (sent && typeof sent.catch === 'function') sent.catch(() => {});
  } catch (_) { /* a report never breaks a call */ }
}

/**
 * Start a voice session.
 * @param {string} controlSessionId — the /voice control session ID
 * @param {{tapAt?: number, page?: string}} [opts] — tapAt:
 *   performance.now() of the tap; page: the path the tap was made on.
 *   Both are for the timing report only.
 */
export async function startSession(controlSessionId, opts) {
  // Guard: ignore if already connected or in the middle of connecting.
  if (_session || _connecting) return;
  _connecting = true;
  _endAsked = false;
  _controlSessionId = controlSessionId;
  // After every wait below: a start that was dropped stops there.
  const marks = _newMarks(opts);
  const attempt = _start = {
    abort: new AbortController(), timer: null, dropped: false, marks, unwatch: null,
    // The connection once connect() returns, and tool answers made
    // before that.
    conn: null, early: [],
  };
  attempt.timer = setTimeout(() => _dropStart(attempt, true), _startTimeoutMs);

  _connectPhase = 'token';
  _setState('connecting');
  _setMicActive(false);

  // The client module loads while the server answers, not after it.
  // (init() began the load when the page loaded; this is then a no-op.)
  const adapter = _adapter;
  const sdkLoad = adapter.preload().then(
    () => { if (marks.sdkReady === null) marks.sdkReady = _now(); return {}; },
    (err) => ({ err }),
  );

  let token;
  // How to connect, from the server's provider module. Before the
  // provider registry the answer had only conversation_token.
  let connectInfo = null;
  try {
    let r, data;
    marks.tokenStart = _now();
    // A session of this user that was asked to end is over within one
    // heartbeat of the page that holds it; wait for that, up to 20 s.
    for (;;) {
      // tools=server: this page picks up an ask a server tool started.
      r = await fetch('/voice/session?intent=connect&tools=server&page=' + _pageId
        + (_lastSessionId ? '&mine=' + encodeURIComponent(_lastSessionId) : ''),
        { signal: attempt.abort.signal });
      data = await r.json();
      if (attempt.dropped) return;
      if (!(data.already_active && data.state === 'ending')
        || _now() - marks.tokenStart >= ENDING_WAIT_MS) break;
      marks.waits += 1;
      _setConnectPhase('waiting');
      await new Promise((res) => setTimeout(res, ENDING_POLL_MS));
      if (attempt.dropped) return;
    }
    marks.tokenEnd = _now();
    marks.srv = data.timing || null;
    if (r.status === 429 || data.busy) {
      _sendConnectReport(marks, 'busy');
      _finishStart(attempt);
      // Before the first emit below: the snapshot a view draws from
      // must say that no start is under way.
      _connecting = false;
      _setState('busy');
      _setMicActive(false);
      _showError(data.error || 'Voice is busy — try again in a few minutes.');
      return;
    }
    if (data.already_active || data.superseded) {
      // already_active: the user's call on another page did not end in
      // the time this start waits (the server ends it within
      // TAKEOVER_WAIT_S, so this is rare). superseded: a later start of
      // the user, on another page, took over while this one waited for
      // its token (one session per user, question 287).
      _sendConnectReport(marks, data.superseded ? 'superseded' : 'active');
      _finishStart(attempt);
      _connecting = false;
      _setState('off');
      _setMicActive(false);
      if (data.superseded) _showNote(MOVED_NOTE);
      else _showError('The other call has not ended yet. Try again in a moment.');
      return;
    }
    if (data.error) throw new Error(data.error);
    token = data.conversation_token;
    connectInfo = data.connect && data.connect.kind
      ? data.connect : { kind: 'el_conversation_token', token };
    _serverSessionId = data.session_id || null;
    if (_serverSessionId) _lastSessionId = _serverSessionId;
    _recordAudio = data.record_audio === true;
    if (data.heartbeat_s > 0) _heartbeatS = data.heartbeat_s;
    _serverTools = data.tools === 'server';
    // What this call remembers of the calls before it (design
    // voice-context-window): sent as background once the call is up.
    _holdLab = data.voice_hold === 'T1' ? 'T1' : 'C';
    _unreadLab = ['T1', 'T2', 'T3', 'T4'].includes(data.voice_unread_reminder)
      ? data.voice_unread_reminder : 'C';
    _applyMultiPane(data);
    _musicLab = data.voice_music_react === 'T1' ? 'T1' : 'C';
    _applyMusicDuck(data);
    _applyGoTo(data);
    _providerName = typeof data.provider === 'string' ? data.provider : '';
    _applySpoken(data);
    _feedLab = (data.voice_reflect_to_overseer === 'T1' || data.voice_reflect_to_overseer === 'T2')
      ? data.voice_reflect_to_overseer : 'off';
    _prepareAck();
    _restoreNote = data.restore && typeof data.restore.context === 'string'
      ? data.restore.context : null;
    _progress.setSettings(data.progress);
    _serverAsksSeen = 0;
    _serverAskAt = 0;
    // Update control session ID in case server picked a different one
    _controlSessionId = data.control_session_id || controlSessionId;
  } catch (err) {
    // A dropped start aborts its token request: that is not an error.
    if (attempt.dropped) return;
    _sendConnectReport(marks, 'error', err, 'token');
    _finishStart(attempt);
    _connecting = false;   // before the emits below, as above
    _showError('Failed to get session token: ' + err.message);
    _setState('off');
    return;
  }

  // The server names the way to connect. A call it answers with a
  // Gemini Live token runs on that adapter; a test's own adapter
  // (useAdapter) is kept whatever the server says.
  let callAdapter = adapter;
  let loaded = await sdkLoad;
  if (attempt.dropped) return;
  if (!loaded.err && connectInfo.kind === 'gemini_interaction_token'
      && adapter === _defaultAdapter) {
    loaded = await _geminiAdapter().then(
      (a) => { callAdapter = a; return a.preload().then(() => ({})); },
    ).catch((err) => ({ err }));
    if (attempt.dropped) return;
  }
  if (loaded.err) {
    _sendConnectReport(marks, 'error', loaded.err, 'load');
    _finishStart(attempt);
    _showError('Failed to load ' + callAdapter.client_name + ': ' + loaded.err.message);
    _connecting = false;
    _setState('off');
    _unregisterSession();
    return;
  }
  _setConnectPhase('rtc');
  attempt.unwatch = _watchMic(attempt);

  // Every tool return makes the Overseer reply, so each is wrapped in
  // _tool(): the floor expects that reply before the queue releases.
  // ask_reflect, list_reflect_asks, add_to_reflect_ask, dashboard_help, now,
  // list_activity, read and mark_read stay in the map: they run here whenever the
  // call has no server tools (_serverTools false).
  const tools = toolsWithSteps(toolsWithTurnLog({
    ask_reflect: _tool((params) => _askReflect(params, true)),
    list_reflect_asks: _tool(_listReflectAsks),
    add_to_reflect_ask: _tool((params) => _addToReflectAsk(params, true)),
    // Old tool name, kept so an agent whose config push failed still
    // gets its ledger. The pushed config only offers list_reflect_asks.
    list_reflect_jobs: _tool(_listReflectAsks),
    dashboard_help: _tool(() => dashboardHelpTool()),
    now: _tool(() => nowTool()),
    channel_info: _tool((params) => channelInfoTool(params)),
    track_config: _tool((params) => trackConfigTool(params)),
    claude_limits: _tool(() => claudeLimitsTool()),
    box_status: _tool((params) => boxStatusTool(params)),
    hypermock: _tool(async (params) => {
      const answer = await hypermockTool(params);
      _mocks.poke();
      return answer;
    }),
    wake_brief: _tool((params) => wakeBriefTool(params)),
    running_wakes: _tool((params) => runningWakesTool(params)),
    list_open_questions: _tool((params) => listOpenQuestionsTool(params)),
    show_question: _tool((params) => showQuestionTool(params)),
    answer_question: _tool((params) => answerQuestionTool(params)),
    withdraw_question: _tool((params) => withdrawQuestionTool(params)),
    check_already_answered: _tool((params) => checkAlreadyAnsweredTool(
      { ...(params || {}), conversation_id: marks.conv || undefined })),
    scry_sql: _tool((params) => scrySqlTool(params)),
    query: _tool((params) => queryTool(params)),
    find_document: _tool((params) => findDocumentTool(params)),
    post_link: _tool((params) => postLinkTool(params, _queueLinks, _pageId)),
    list_activity: _tool((params) => activityTool('list_activity', params)),
    read: _tool((params) => activityTool('read', params)),
    mark_read: _tool((params) => activityTool('mark_read', params)),
    play_music: _tool(_musicTool((p) => _music.play(p))),
    pause_music: _tool(_musicTool(() => _music.pause())),
    resume_music: _tool(_musicTool(() => _music.resume())),
    stop_music: _tool(_musicTool(() => _music.stop('tool'))),
    now_playing: _tool(_musicTool(() => _music.nowPlaying())),
    set_music_volume: _tool(_musicTool((p) => _music.setMusicLevel(p))),
    hold: _tool((params) => _hold.start(params || {})),
    resume: _tool(() => _hold.resumeTool()),
    web_search: _tool(webSearch),
    go_to_page: _tool(_goToTool),
    page_do: _tool(_pageDoTool),
    page_state: _tool(() => _pageStateTool()),
    look_at_page: _tool((params) => lookAtPageTool(params)),
    read_page: _tool(() => readPageTool()),
    look_at_image: _tool((params) => lookAtImageTool(params)),
    go_back: _tool(() => _goBack('tool')),
    go_forward: _tool(() => _goForward('tool')),
    chat_panel: _tool((params) => _panel(String((params || {}).action || ''), 'tool')),
    scroll_page: _tool((params) => {
      // The line the page already scrolled for wins over what the model passes.
      const ran = _ranThisTurn('scroll_page:');
      const p = params || {};
      return ran || _scroll(String(p.to || 'down'), String(p.area || 'page'), 'tool');
    }),
  }), (name, args, error) => _steps.add(name, args, error));

  // withTurnLog / attachTurnLog record turn signals for the FloorTracker
  // thresholds (design.voice-turn-queue U0); they only observe.
  const handlers = withTurnLog({
    connected: ({ provider_session_id: conversationId }) => {
      marks.connected = _now();
      marks.conv = conversationId || null;
      if (conversationId) _hostedConvs.add(conversationId);
      marks.audioTimer = setTimeout(
        () => _sendConnectReport(marks, 'connected'), AUDIO_WAIT_MS);
      _finishStart(attempt);
      _connecting = false;
      _vadSeen = false;
      // The floor starts REPLY_PENDING: the Overseer opens with its first
      // message (on reconnect, "Welcome back" and a recap, design
      // voice-context-window Q4). Nothing queued is sent until that
      // opening turn is over.
      floor.start(() => _session, { musicPlaying: () => _music.isPlaying() });
      _queue.holdForTurn('opening');
      // Lines typed before now wait for the Overseer's opening line.
      _awaitOpening = true;
      clearTimeout(_typedTimer);
      _typedTimer = setTimeout(_flushTyped, TYPED_WAIT_MS);
      _setState('listening');
      _setMicActive(true);
      // Live means connected (the voice shell shows its dock from here).
      _setLive(true);
      // The originator's words live while they speak, where the browser
      // can run its own recognizer alongside the call.
      const liveOn = liveWordsAllowed(_liveWordsPref);
      // Which client the call is on, so a miss can be matched to it.
      turnLogEvent('client', clientInfo(liveOn));
      if (liveOn) _liveWords.start();
      else _scribeStart();
      // Tell the server a live session is active so it can guard against
      // parallel sessions (e.g. from a reload before the user taps off).
      _registerSession(conversationId, _controlSessionId);
      // Record the user's own turns, one file each, when the setting is on.
      cleanTrack.start({ enabled: _recordAudio, conversationId,
        sessionId: _serverSessionId || '', page: marks.page });
      // Watch for a mic that goes flat (originator bug 47e0f598).
      _micWatch.start();
      _micTapOn();
      // The call's audio route, now and whenever it changes.
      _routeLog.start();
      // Keep the screen awake while the session is live.
      // acquireWakeLock() tries the native Screen Wake Lock API first,
      // then falls back to a muted looping video. Fails quietly.
      acquireWakeLock();
      // Start the landed-reports feed. Notes are delivered as background
      // context (send_context) at once; the spoken notice for each
      // landed item waits in the turn queue (_onFeedItems).
      startFeed(
        (text) => { if (_session) _session.send_context(text); },
        _onFeedItems, // silent rows at once + queued report notices
        _onLateJobs,  // results that landed while no session was live
        _onTrackUpdates, // workers' lines on asks of this call
        _onAlarms, // system failures, told at once
      );
      // A question answered or withdrawn during the call, told at once as
      // background context (no turn, no speech).
      startQuestionPush(
        (text) => { if (_session) _session.send_context(text); });
      reattachJobs();
      _startUnread();
      console.log('[voice] connected', conversationId);
    },
    disconnected: ({ reason, details }) => {
      // A call that ends before the agent has spoken, and that this page
      // did not end, failed to start: say so (below), never a silent
      // "Voice off". The provider may have refused it, e.g. ElevenLabs'
      // "The AI agent you are trying to reach is not available." (2026-12-15).
      const early = marks.audio === null && reason !== 'user' && !_endAsked;
      const why = early ? { sid: _serverSessionId, conv: marks.conv || null } : null;
      if (marks.connected !== null) _sendConnectReport(marks, 'connected');
      _finishStart(attempt);
      _stopLiveWords();
      _spoken.end();
      _routeMuted = false;
      _settlePartialRows();
      _connecting = false;
      _session = null;
      _activeJobId = null;
      _serverTools = false;
      _dropQueue();
      _textReset('the conversation ended first');
      _setState('off');
      _setMicActive(false);
      cleanTrack.end();
      _micWatchEnd();
      // Release the screen wake lock.
      releaseWakeLock();
      // Clear server-side session record on disconnect, with why it
      // ended when the page did not end it.
      _unregisterSession(reason === 'user' ? null : endDetail(reason, details));
      // Stop the landed-reports feed.
      stopFeed();
      stopQuestionPush();
      _stopUnread();
      _music.onSessionEnd();
      // Jobs keep running on the server; polls continue, and results
      // that land now are delivered once a session is live again.
      // Last: the voice shell may leave this page when the call ends.
      _setLive(false);
      console.log('[voice] disconnected', details);
      if (why) _explainEarlyEnd(why.sid, why.conv);
    },
    mode: ({ mode }) => {
      // A hint for the floor only: over WebRTC 'listening' flickers in
      // every pause between sentences, so it never releases the queue
      // by itself.
      floor.noteMode(mode);
      _bargeGuard.noteMode(mode);
      _spoken.onMode(mode);
      if (mode === 'interrupted') _music.onInterruption({ source: 'mode' });
      if (mode === 'listening') {
        _setState('listening');
      } else if (mode === 'speaking') {
        _noteFirstAudio(marks);
        _setState('speaking');
      } else if (mode === 'interrupted') {
        _setState('interrupted');
      }
    },
    user_text: ({ text: message }) => {
      // Suppress injected [REFLECT RESULT] / [REPORT NOTICE] messages:
      // the originator did not say these; the page sent them to start
      // an Overseer turn.
      if (isInjected(message)) { _relayTurn = true; return; }
      // The "Acknowledged." clip heard back by the provider: not their speech.
      if (_isAckClip(message)) { turnLogEvent('ack_clip_dropped', { final: true }); return; }
      // A typed line, as the provider echoes it: its row is drawn and
      // the floor told when it was sent (sendTyped). It is not speech,
      // so it cuts no recording and starts no hold mute.
      if (isTyped(message)) { _spoken.clearRouted(); _said.newTurn(); return; }
      // A spoken slash command ("slash clear", "slash go to inbox"). "slash
      // go ..." is a go command and carries on below as "go ...".
      const slashed = _slashFromSpeech(message);
      if (slashed && slashed.handled) return;
      const goLine = slashed && slashed.go ? slashed.go : message;
      // Spoken "at reflect" (weblab voice-spoken-reflect T1): the page
      // sends the line to Reflect and mutes the Overseer for this turn.
      if (_spoken.wants(message)) {
        floor.noteUserTranscript();
        cleanTrack.cutTurn(message);
        _toolCalledThisTurn = false;
        _musicToolThisTurn = false;
        _userTurn += 1;
        _relayTurn = false;
        const had = _takeLiveRowAsReflect(message);
        _spoken.handle(message, { drawYou: !had }).catch((err) => console.warn('[voice] spoken reflect failed', err));
        return;
      }
      // Under T1 every other line is checked too: it ends an earlier muted
      // turn and the log keeps lines whose first words say reflect.
      if (_spokenLab !== 'off') _spoken.handle(message).catch(() => {});
      // The provider committed the originator's turn: a reply is coming.
      floor.noteUserTranscript();
      _bargeGuard.noteUserTranscript();
      // The user's turn is over: cut its audio (does nothing when off).
      cleanTrack.cutTurn(message);
      if (_unread) _unread.noteUserText(message);
      // New user turn resets the tool-call flag: a tool call in a
      // prior turn does not excuse a false claim in the next one.
      _toolCalledThisTurn = false;
      _musicToolThisTurn = false;
      _userTurn += 1;
      // The originator spoke: what the Overseer says next answers them,
      // not a relayed result.
      _relayTurn = false;
      // Calls of the turn before are drawn above this line.
      _steps.flush();
      // The live row of this turn, if any, becomes the final words.
      if (!_takeLiveRow(message)) _row('you', message);
      // Their words, for the ask the Overseer may make from them.
      _said.note(message);
      _music.onUserText(message);
      // "Go to <page>": the page opens now, in a hold too (the line is
      // not a request to the Overseer, which stays silent).
      _goToFromSpeech(goLine);
      // A page turned by "next page" is not also a step through history.
      if (!_viewFromWords(message, 'phrase')) {
        _goBackFromSpeech(message);
        _goForwardFromSpeech(message);
      }
      // During a hold: a resume word restores volume now, before the
      // reply to this line starts; any other line starts the mute.
      // A line that is only "hold" (or "old", as Gemini's transcript has
      // it) or "be quiet" starts the hold here, whatever the model does.
      if (!_hold.isHeld() && isHoldLine(message)) {
        turnLogEvent('hold_word', { text: message });
        _hold.start({ reason: 'asked by voice' }, { muteNow: true });
      } else {
        _hold.onUserTranscript(message);
      }
    },
    agent_text: ({ text: message, final, id, shown }) => {
      // The reply so far, while it is spoken (Gemini sends it in parts):
      // only the row. The floor, the queue and the claim checks wait for
      // the final text, so their timing does not change.
      if (final === false) {
        // The Overseer's words for a line that went to Reflect are not shown.
        if (_spoken.hidesOverseer()) return;
        if (id === undefined || id === null || !message) return;
        _noteSaid(id, message);
        // A line whose row has ended takes no more parts: no second row.
        if (_lineRows.has(id) && !_partialRows.has(id)) return;
        if (_revealing.get(id) === message) _finalRow(id, 'overseer', message);
        else _partialRow(id, 'overseer', message);
        // The other panes draw it as it grows (weblab voice-multi-pane);
        // the final row, once the server has it, replaces it.
        _agentWordsReporter.report(message);
        return;
      }
      floor.noteAgentResponse();
      _bargeGuard.noteAgentResponse();
      _noteSaid(id, message);
      if (_awaitOpening) {
        // The opening line: now the typed lines that waited go out.
        _flushTyped();
      }
      // A reply that names a queued report's track already told the
      // originator about it: drop that notice (U2 dropping rule).
      _queue.noteOverseerReply(message);
      if (_unread) _unread.noteOverseerReply(message);
      // A reply to a line that went to Reflect: nothing is drawn or
      // checked, and the turn is over.
      if (_spoken.hidesOverseer()) { _spoken.overseerFinal(); return; }
      // Defense-in-depth: if Overseer claims to have handed off
      // without having called ask_reflect this turn, inject a
      // visible correction and a system update so the LLM knows.
      // Not on a turn that relays a result, and not on quoted words.
      if (claimsUnbackedHandoff(message,
          { toolCalled: _toolCalledThisTurn, relay: _relayTurn })) {
        _correctFalseHandoff();
      }
      if (!_musicToolThisTurn && _MUSIC_CLAIM_RE.test(message)) {
        console.warn('[voice] music claim without a music tool call');
        _music.log('music_false_claim', { text: message });
        if (_session) {
          _session.send_context(
            'SYSTEM CORRECTION: You just spoke about the music, but no ' +
            'music tool was called in this turn, so you do not know its ' +
            'state. Call now_playing before saying what is playing, and ' +
            'play_music, pause_music, resume_music, stop_music or set_music_volume to ' +
            'change it.'
          );
        }
      }
      _toolCalledThisTurn = false;
      _musicToolThisTurn = false;
      // Full: the whole text takes the place of the grown text in the
      // same row now; streaming keeps growing toward it as it is spoken.
      _finalRow(id, 'overseer', message, _replyGrows() ? shown : undefined);
    },
    user_vad: ({ score: vadScore }) => {
      floor.noteVad(vadScore);
      cleanTrack.noteVad(vadScore);
      _bargeGuard.noteVad(vadScore);
      if (_vadSeen) return;
      _vadSeen = true;
      console.log('[voice] first vad_score', vadScore);
      _music.log('vad_score_first', { vad_score: vadScore });
    },
    interrupted: ({ event }) => {
      _bargeGuard.noteInterruption();
      _music.onInterruption({ source: 'sdk', event: event || null });
      // A cut reply to a release drops its items: never said again.
      _noteCut();
    },
    provider_tool: _onProviderTool,
    agent_correction: ({ event, text, id }) => {
      // The Overseer's reply was cut short (it got interrupted): its row
      // keeps only what was spoken.
      _correctRow(id, text);
      // The other panes close the reply's row at what was spoken.
      if (text) _agentWordsReporter.report(text, true);
      _music.onInterruption({ source: 'response_correction', event: event || null });
      _noteCut();
    },
    error: ({ message: msg, context: ctx }) => {
      _showError('Voice error: ' + msg);
      console.error('[voice] error', msg, ctx);
    },
    // The provider's connection dropped and the adapter is opening a
    // new one to the same call (Gemini Live drains connections). The
    // pill reads Connecting until it is back; sends wait in the adapter.
    reconnecting: ({ attempt }) => {
      _setState('connecting');
      console.warn('[voice] reconnecting, try', attempt);
    },
    reconnected: ({ ms }) => {
      if (_state === 'connecting') _setState('listening');
      console.info('[voice] reconnected in', ms, 'ms');
    },
  });

  // A page tool was called: run it and answer with tool_result. A sync
  // tool answers in the same tick; an async one when it settles. A
  // throw is answered as an error, so the Overseer hears that the tool
  // failed.
  const answer = (id, result, isError) => {
    if (attempt.conn) attempt.conn.tool_result(id, result, isError);
    else attempt.early.push([id, result, isError]);
  };
  const onToolCall = ({ id, name, args }) => {
    let out;
    // Held speech is not a request: the Overseer may not act on it.
    if (_hold.isHeld() && !HOLD_TOOLS.has(name)) {
      turnLogEvent('hold_tool_refused', { name });
      answer(id, { status: 'held', note: 'The originator has you on hold. ' +
        'Do nothing and say nothing until they say Overseer.' }, false);
      return;
    }
    try {
      const fn = tools[name];
      if (typeof fn !== 'function') throw new Error('no such tool: ' + name);
      out = fn(args);
    } catch (err) {
      answer(id, err, true);
      return;
    }
    if (out && typeof out.then === 'function') {
      out.then((v) => answer(id, v, false), (err) => answer(id, err, true));
    } else {
      answer(id, out, false);
    }
  };

  // The adapter's events. Once the start is dropped each does nothing,
  // so nothing of a dropped start is shown or logged.
  const emit = (name, payload) => {
    if (name === 'tool_call') return onToolCall(payload || {});
    if (attempt.dropped) return undefined;
    const fn = handlers[name];
    return fn ? fn(payload || {}) : undefined;
  };

  try {
    const session = await callAdapter.connect(
      connectInfo,
      { emit, tools: Object.keys(tools), refreshToken: _refreshToken },
    );
    // Tool calls that were answered before connect() returned.
    attempt.conn = session;
    for (const [id, result, isError] of attempt.early.splice(0)) {
      session.tool_result(id, result, isError);
    }
    if (attempt.dropped) {
      // The call connected after the start was given up: no page shows
      // it, so it ends here. The server was told when the start was
      // dropped (_dropStart).
      try { await session.end(); } catch (_) { /* ignore */ }
      return;
    }
    _session = attachTurnLog(session,
      { musicPlaying: () => _music.isPlaying(), floorSnapshot: () => floor.snapshot() });
    // Sound muted before the call: the call starts silent.
    if (_soundMuted) _applyOutput();
    if (_restoreNote) {
      // Background, no turn: the Overseer's memory of the earlier calls.
      try { _session.send_context(_restoreNote); } catch (_) { /* ignore */ }
      _restoreNote = null;
    }
    // Weblab voice-reflect-to-overseer T1: the Reflect chat exchanges from before this call.
    _feed.reset();
    _feed.catchup().catch(() => {});
    if (_holdLab === 'T1') {
      // Weblab voice-hold T1: hold on its own when the originator turns
      // to someone else, not only when asked.
      try { _session.send_context(HOLD_AUTO_NOTE); } catch (_) { /* ignore */ }
    }
  } catch (err) {
    if (attempt.dropped) return;
    _sendConnectReport(marks, 'error', err, 'connect');
    _finishStart(attempt);
    console.error('[voice] session start failed', err && err.stage, err && err.code,
      err && err.message, err && err.detail);
    _showError('Session start failed: ' + err.message);
    _session = null;
    _connecting = false;
    _setState('off');
    _unregisterSession();
  }
}

/**
 * A fresh token for the live call's interaction, for an adapter that
 * reconnects after its first token aged out (Gemini Live: 30 minutes).
 * POST /voice/session/token {session_id} -> {connect: {token, ...}}.
 */
async function _refreshToken() {
  const id = _serverSessionId;
  if (!id) throw new Error('no session to refresh');
  const r = await fetch('/voice/session/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: id }),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok || !data.connect) throw new Error(data.error || ('token refresh: HTTP ' + r.status));
  return data.connect;
}

/** The start is over (connected, refused or failed): stop its timeout. */
function _finishStart(attempt) {
  clearTimeout(attempt.timer);
  if (attempt.unwatch) { attempt.unwatch(); attempt.unwatch = null; }
  if (_start === attempt) {
    _start = null;
    _connectPhase = null;
  }
}

/**
 * Give up a start that is under way: abort its token request, go back
 * to off and tell the server its session is over. timedOut says so to
 * the user; a cancel shows nothing.
 */
function _dropStart(attempt, timedOut) {
  if (attempt.dropped || _start !== attempt) return;
  attempt.dropped = true;
  _sendConnectReport(attempt.marks, timedOut ? 'timeout' : 'cancel', null,
    timedOut ? (_connectPhase || 'unknown') : null);
  _finishStart(attempt);
  attempt.abort.abort();
  turnLogEvent(timedOut ? 'start_timeout' : 'start_cancel', { session_id: _serverSessionId || '' });
  _micWatchEnd();
  _connecting = false;
  _serverTools = false;
  _setState('off');
  _setMicActive(false);
  _unregisterSession();
  if (timedOut) _showError('Voice did not connect. Try again.', 8000);
}

export const EARLY_END_TEXT = 'The voice call ended before it started.';
// The provider writes its record of a refused call a moment after it.
const WHY_DELAYS_MS = [1000, 2500];

/**
 * A call ended before the agent spoke and this page did not end it.
 * Show that at once, then ask the server for the provider's reason
 * (GET /voice/session/why) and show it in the same notice. Without a
 * reason the notice says to try again.
 */
async function _explainEarlyEnd(sid, conv) {
  turnLogEvent('early_end', { session_id: sid || '', conversation_id: conv || '' });
  _showError(EARLY_END_TEXT + ' Checking why...', 12000);
  let reason = '';
  if (sid && conv) {
    for (const ms of WHY_DELAYS_MS) {
      await new Promise((res) => setTimeout(res, ms));
      if (_session || _connecting) return;   // a new call is under way
      try {
        const r = await fetch('/voice/session/why?session_id=' + encodeURIComponent(sid)
          + '&conversation_id=' + encodeURIComponent(conv));
        if (!r.ok) break;
        const data = await r.json();
        // Only an error the provider recorded is a reason; a plain
        // termination ("Client disconnected: 1000") says nothing new.
        if (data && (data.status === 'failed' || data.code != null)) {
          reason = String(data.reason || '').trim();
        }
        if (reason || (data && ['failed', 'done'].includes(data.status))) break;
      } catch (_) { break; }
    }
  }
  if (_session || _connecting) return;
  _showError(reason
    ? EARLY_END_TEXT + ' The voice service said: ' + reason
    : EARLY_END_TEXT + ' Try again.', 12000);
}

/** Cancel a call start that is under way. Does nothing otherwise. */
export function cancelStart() {
  if (_start) _dropStart(_start, false);
}

/** End the voice session cleanly. */
export async function endSession() {
  if (!_session) return;
  _endAsked = true;
  // Jobs keep running on the server (ending voice is not cancelling the
  // work); their results are delivered at the next live session.
  _activeJobId = null;
  _dropQueue();
  _textReset('the conversation ended first');
  // Stop the landed-reports feed.
  stopFeed();
  stopQuestionPush();
  _music.onSessionEnd();
  cleanTrack.end();
  _micWatchEnd();
  _stopLiveWords();
  _spoken.end();
  _routeMuted = false;
  // Release the screen wake lock before ending the call.
  await releaseWakeLock();
  try {
    await _session.end();
  } catch (_) { /* ignore */ }
  _session = null;
  _connecting = false;
  _setState('off');
  _setMicActive(false);
  // Tell the server the session is gone. `disconnected` calls this too;
  // the second call finds no session id and does nothing.
  _unregisterSession();
  // Last: the voice shell may leave this page when the call ends.
  _setLive(false);
}

/**
 * Mute or unmute the mic during a live session. The call stays connected
 * (the provider's input track is muted, not stopped); the pill reads
 * "Muted" until unmuted. No-op without a session.
 */
export function setMuted(muted) {
  if (!_session) return;
  try { _session.set_mic(!muted); } catch (err) {
    _showError('Mute failed: ' + err.message);
    return;
  }
  _muted = !!muted;
  _logMute('mic_mute', _muted);
  // Muted, the recognizer stops too: the mic is the originator's to close.
  _liveWords.pause(_muted);
  _scribe.pause(_muted);
  if (_muted) _dropLiveRow();
  _emit();
}

/** Set the call's audio from the two mutes. No-op without a session. */
function _applyOutput() {
  if (!_session) return;
  try { _session.mute_output(_soundMuted || _holdMuted || _routeMuted || _bargeMuted); } catch (err) {
    console.warn('[voice] mute_output failed', err);
  }
}

/**
 * Mute or unmute the Overseer's audio (the sound menu's "Mute sound" and
 * "Unmute", voice spec FR40.2). Works with or without a call: with no
 * call it is remembered and applied when the next call connects. The
 * call and the mic are not touched.
 */
export function muteSound(on) {
  _soundMuted = !!on;
  if (_session) _logMute('sound_mute', _soundMuted);
  _applyOutput();
  _emit();
}

/** The turn log's row for a mute or an unmute, with the mic track's state,
 *  so a mute that did not take on a locked phone can be read from the log. */
function _logMute(kind, on) {
  turnLogEvent(kind, { on, track: _micWatch.state().track });
}

/** A button of the iPhone call's Live Activity reached the page. `visible`
 *  is the page's visibility state; the engine has no DOM to read it. */
export function noteCallControl(action, value, visible) {
  turnLogEvent('call_control', { action, value: value ?? null, visible: visible ?? null });
}

/** True while the mic is muted. */
export function isMuted() {
  return _muted;
}

/** Returns true if a session is active. */
export function isActive() {
  return _session !== null;
}

/** Returns true if a session is currently being established (connecting). */
export function isConnecting() {
  return _connecting;
}

/** Returns the full job ledger as an array of entries (snapshot). */
export function getJobLedger() {
  return Array.from(_jobLedger.values());
}

// ── Commands (the engine surface) ────────────────────────────────────

/**
 * Boot: ask the server for the session info without connecting. A call
 * of the user on another page changes nothing here: a start on this
 * page takes it over. Then pick up this conversation's jobs.
 */
export async function init(opts) {
  try {
    const r = await fetch('/voice/session?intent=info');
    const data = await r.json();
    if (data.error) throw new Error(data.error);
    _controlSessionId = data.control_session_id || _controlSessionId;
    _musicLab = data.voice_music_react === 'T1' ? 'T1' : 'C';
    _applyMusicDuck(data);
    _applyGoTo(data);
    _applySpoken(data);
    _applyMultiPane(data);
    if (data.start_timeout_s > 0) _startTimeoutMs = data.start_timeout_s * 1000;
  } catch (err) {
    _showError('Could not reach dashboard: ' + err.message, 0);
  }
  // The rows of the earlier calls, above a "Reconnected" divider (design
  // voice-context-window, question 5). Not waited for.
  // The reflect chat's turns are drawn after the record's rows, so a typed
  // line the record holds is not drawn twice.
  _restoreTranscript().catch(() => {}).then(() => _reflect.restore()).catch(() => {});
  // The provider's client module is fetched now, so the first tap does
  // not wait for it.
  preloadSdk();
  // Reattach once the control session is known, so only this
  // conversation's jobs are picked up. opts.jobs === 'later': the
  // caller does not wait for that request (a tap is waiting on init).
  const jobs = reattachJobs();
  if (opts && opts.jobs === 'later') jobs.catch(() => {});
  else await jobs;
}

/** Start a call. Ignored while connecting or live. opts.tapAt is the
 *  performance.now() of the tap and opts.page the path it was made on,
 *  both for the timing report. */
export async function start(opts) {
  if (_connecting) return;
  if (_session) return;
  await startSession(_controlSessionId, opts);
}

let _warmedAt = 0;
/** How often warm() may ask (ms). The server keeps a token ready for
 *  ten minutes and fetches a new one after five. */
const WARM_EVERY_MS = 60000;

/**
 * The page came back into view with no call up: let the server fetch a
 * token ahead of the next tap (voice_prewarm.py). Asks at most once a
 * minute; a failure changes nothing.
 */
export function warm() {
  if (_connecting || _session) return;
  const now = Date.now();
  if (now - _warmedAt < WARM_EVERY_MS) return;
  _warmedAt = now;
  try {
    const asked = fetch('/voice/session?intent=warm');
    // The answer carries the saved reply display, so a page that comes
    // back into view takes a change made on another device.
    if (asked && typeof asked.then === 'function') {
      asked.then(r => r.json()).then(d => {
        if (d && typeof d.reply_display === 'string') setReplyDisplay(d.reply_display);
      }).catch(() => {});
    } else if (asked && typeof asked.catch === 'function') asked.catch(() => {});
  } catch (_) { /* ignore */ }
}

/**
 * End this page's call, or cancel its start. A call on another page is
 * not this page's to end: starting a call here takes it over (the
 * server's one-session-per-user guard, question 287).
 */
export async function end() {
  if (_session) {
    await endSession();
    return;
  }
  // No call yet, only a start under way: ending it is cancelling it.
  if (_start) cancelStart();
}

/** Mute or unmute the mic during a call. */
export function mute(on) { setMuted(on); }

/** Send an ask to reflect, as the Overseer's ask_reflect tool does. */
export function ask(text) { return _askReflect({ text }); }

/** Add to an ask already sent, as add_to_reflect_ask does (FR33). */
export function addToAsk(askId, text) {
  return _addToReflectAsk({ ask_id: askId, text, originator_asked_to_add: true });
}
