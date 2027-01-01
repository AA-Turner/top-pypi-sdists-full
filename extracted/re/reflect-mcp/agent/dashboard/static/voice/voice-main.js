/**
 * voice-main.js — entry point for the /voice page
 *
 * The legacy view over the voice engine (voice-session.js). The engine
 * holds the call and its rules and has no DOM; this file and the view
 * modules (voice-bar, voice-transcript, voice-landed) draw it
 * (design.reflect-dashboard-react-migration 8.3, unit V1). The view uses
 * only the engine's surface: getSnapshot(), subscribe() and the commands
 * init, start, end, mute, plus reattachJobs when the page comes back.
 *
 * Music is not part of the engine: this page plugs voice-music.js in
 * with useMusic(). The page's wake-lock host (NoSleep video, page
 * listeners) is installed from voice-wake-video.js.
 *
 * Loaded as <script type="module"> from the page HTML.
 */

import {
  getSnapshot, subscribe, init, start, end, mute,
  isActive, isConnecting, isMuted, reattachJobs, useMusic, cancelStart,
  useAudioHost,
  useSocketHost,
} from './voice-session.js';
import {
  setState, setMicActive, setMutedUi, setLive, renderJobs, setStartGuard,
} from './voice-bar.js';
import { appendRow, updateRow } from './voice-transcript.js';
import { renderLanded } from './voice-landed.js';
import { installWakeLockHost } from './voice-wake-video.js';
import { installSessionsPanel } from './voice-sessions-panel.js';
import {
  primeMusic, playMusic, pauseMusic, resumeMusic, stopMusic, nowPlaying, setMusicVolume,
  musicOnUserText, musicOnInterruption, musicOnSessionEnd, musicLog,
  isMusicPlaying, musicHoldPause, musicHoldResume, attachMusicFloor, setMusicDuck,
} from './voice-music.js';

const micBtn    = document.getElementById('mic-btn');
const errBanner = document.getElementById('err-banner');

// ── Plug the page's music and wake-lock host into the engine ─────────
useMusic({
  attachFloor: attachMusicFloor,
  play: playMusic,
  pause: pauseMusic,
  resume: resumeMusic,
  stop: stopMusic,
  nowPlaying,
  setMusicLevel: setMusicVolume,
  onUserText: musicOnUserText,
  onInterruption: musicOnInterruption,
  onSessionEnd: musicOnSessionEnd,
  log: musicLog,
  isPlaying: isMusicPlaying,
  holdPause: musicHoldPause,
  holdResume: musicHoldResume,
  setDuck: setMusicDuck,
});
installWakeLockHost();
useAudioHost({ root: document.body, Media: HTMLMediaElement });
// The live transcript of a second pane arrives over this page's own WebSocket
// (weblab voice-multi-pane T1); a page without one polls.
useSocketHost((path) => (typeof WebSocket === 'undefined' ? null
  : new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + path)));

// ── Draw the engine's state ─────────────────────────────────────────
// The page HTML already shows the engine's starting state, so only
// changes are drawn. Live is applied last: the voice shell may leave
// this page when the call ends.
let _prev = getSnapshot();
let _lastSeq = 0;
// Rows whose text can still change (a reply being spoken, or cut short
// later): seq -> {handle, text, partial}. Bounded to the last 50.
const _liveRows = new Map();

function _showBanner(msg, durationMs) {
  if (!errBanner) return;
  errBanner.textContent = msg;
  errBanner.style.display = 'block';
  if (durationMs) setTimeout(() => { errBanner.style.display = 'none'; }, durationMs);
}

function _render(snap) {
  const p = _prev;
  _prev = snap;
  if (snap.muted !== p.muted) setMutedUi(snap.muted);
  if (snap.state !== p.state || snap.connectPhase !== p.connectPhase) {
    setState(snap.state, snap.connectPhase);
  }
  if (snap.micActive !== p.micActive) setMicActive(snap.micActive);
  if (snap.jobs !== p.jobs) renderJobs(snap.jobs);
  if (snap.transcript !== p.transcript) {
    for (const entry of snap.transcript) {
      if (entry.seq <= _lastSeq) {
        // An entry drawn earlier was replaced in place (same seq).
        const live = entry.kind === 'row' && _liveRows.get(entry.seq);
        if (live && (live.text !== entry.text || live.partial !== !!entry.partial)) {
          live.text = entry.text;
          live.partial = !!entry.partial;
          updateRow(live.handle, entry.text, live.partial);
        }
        continue;
      }
      _lastSeq = entry.seq;
      // The old page draws no tool steps (the React transcript does).
      if (entry.kind === 'row' && entry.role !== 'steps') {
        const handle = appendRow(entry.role, entry.text, entry.ref, !!entry.partial);
        if (entry.role === 'overseer') {
          _liveRows.set(entry.seq, { handle, text: entry.text, partial: !!entry.partial });
          if (_liveRows.size > 50) _liveRows.delete(_liveRows.keys().next().value);
        }
      }
      else if (entry.kind === 'landed') renderLanded(entry.items, entry.meta);
    }
  }
  if (snap.error && snap.error !== p.error) {
    _showBanner(snap.error.message, snap.error.durationMs);
  }
  if (snap.live !== p.live) setLive(snap.live);
}

subscribe(_render);

// ── Boot: fetch session info (don't connect yet), then reattach jobs ─
init();

// ── Reattach: jobs outlive the page ─────────────────────────────────
// iOS suspends the page on screen lock or app switch; when it comes
// back, resume polling jobs that are still running and show results
// that landed meanwhile.
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') reattachJobs();
});
window.addEventListener('pageshow', (e) => { if (e.persisted) reattachJobs(); });
window.addEventListener('online', () => reattachJobs());

// ── Mic button: toggle voice session ────────────────────────────────
// For START_GUARD_MS after the tap that starts a call, another tap does
// nothing: a second tap right after the first must not cancel the
// start. A start takes about a second; one still under way after the
// guard is slow, and the mic then cancels it.
const START_GUARD_MS = 3000;
let _startTapAt = 0;

micBtn.addEventListener('click', async () => {
  const tapAt = performance.now();
  // While connecting: after the guard the tap cancels the start. A
  // start also gives up by itself after the engine's timeout.
  if (isConnecting()) {
    if (Date.now() - _startTapAt < START_GUARD_MS) return;
    cancelStart();
    return;
  }

  if (isActive()) {
    // A live call ends. A call of the user on another page is taken
    // over by the start below (the server's one-session-per-user guard).
    await end();
  } else {
    // Unlock music audio while we are still inside the tap gesture
    // (iOS blocks AudioContext started later from a tool call).
    primeMusic();
    // The pill shows the start's phase at once; a tap after the guard
    // cancels the start (isConnecting() above).
    _startTapAt = Date.now();
    setStartGuard(true);
    setTimeout(() => setStartGuard(false), START_GUARD_MS);
    await start({ tapAt, page: location.pathname });
  }
});

// ── Mute and End (shown instead of the mic while a call is live) ────
// Mute keeps the call connected; End ends it, like the mic did.
const muteBtn = document.getElementById('mute-btn');
const endBtn  = document.getElementById('end-btn');
if (muteBtn) muteBtn.addEventListener('click', () => mute(!isMuted()));
if (endBtn) endBtn.addEventListener('click', async () => {
  if (isActive()) await end();
});

// ── Live-sessions control (the list button in the bar) ─────────────
installSessionsPanel({ getOwnId: () => getSnapshot().sessionId });

// ── Keyboard: Escape ends session ────────────────────────────────────
document.addEventListener('keydown', async (e) => {
  if (e.key !== 'Escape') return;
  // Over a framed dashboard page (voice shell) Escape closes the top-most
  // panel and never ends the call; on the voice page itself it ends it.
  if (document.documentElement.classList.contains('vs-framed')) return;
  await end();
});
