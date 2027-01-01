/* @scry.entry
id: code.voice-music~f3afe76f
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:music", "music", "scope:dashboard", "dashboard", "floor-tracker", "client-tools", "named-piece"]
summary: >
  Named-piece music player for /voice (design.voice-named-music M2, M3).
  The play_music, pause_music, resume_music, stop_music and now_playing
  client tools drive one persistent <audio> element through a Web Audio
  gain. Three separate pause flags: user (sticky pause_music), hold (the
  Overseer hold) and floor (the FloorTracker is not QUIET or OFF); music
  is heard only when all are clear. Floor pauses fade out over 150 ms and
  resume at QUIET with a 0.8 s fade-in at the same position. A piece
  starts at the next QUIET (8 s cap), or after 2 s with no live session.
  Floor pauses with no transcript and no Overseer audio in 4 s are false
  triggers; three in two minutes step the level 0.35 to 0.25 to 0.18.
  Also: voice-music.js, attachMusicFloor, paused_for_talk,
  music_pause_floor, music_resume_floor, music_false_pause,
  music_level_step, musicHoldPause, sticky pause, play through
  disconnect.
rationale: >
  The originator asked for a named piece to play while waiting and to
  pause while anyone talks; one module owns the player and how the user,
  hold and floor pauses combine.
applies: >
  changing /voice music behaviour, adding a music pause source, tuning
  music level or false-trigger rules, debugging music that does not
  pause or resume
seeded_questions:
  - "How does /voice music pause when someone talks?"
  - "voice music pause flags user hold floor"
  - "Why is now_playing paused_for_talk?"
  - "music false trigger level step"
depends_on: ["design.voice-named-music~02b3c082", "code.voice-turns-floor-tracker~a83d34da"]
@scry.entry.end */

/**
 * voice-music.js — named-piece music for /voice (design.voice-named-music, M2 + M3)
 *
 * The originator names a piece ("play Rachmaninoff Piano Concerto No. 2");
 * the Overseer calls play_music(query); the page asks
 * GET /voice/music/search, then plays the matched recording's tracks in
 * order through one persistent <audio> element, fetched through the
 * same-origin proxy GET /voice/music/stream/<id>.
 *
 * Exports (client tools return the shapes in the design's tool table):
 *   primeMusic()        — call inside a user gesture (mic tap); unlocks iOS audio
 *   playMusic({query})  — play_music: search, load, start after START_DELAY_MS
 *   pauseMusic()        — pause_music: sticky pause (only resume/play undo it)
 *   resumeMusic()       — resume_music: clears the sticky pause
 *   musicHoldPause() / musicHoldResume() — Overseer hold pause path (H2)
 *   attachMusicFloor(floor) — M3: pause while anyone talks, resume at QUIET
 *   stopMusic(reason)   — stop_music and the stop control: fade out, unload
 *   setMusicVolume({change|level}) — set_music_volume: the originator's level
 *   nowPlaying()        — now_playing: what is loaded, where it is, the level
 *   musicOnSessionEnd() — session ended: music keeps playing; with none
 *                         playing the audio session and context are handed
 *                         back (see _releaseAudio)
 *   musicOnUserText / musicOnInterruption / musicLog — instrumentation
 *   isMusicPlaying()
 *
 * Pauses (design.voice-named-music M3). Three separate flags; the music
 * is audible only when all three are clear:
 *   user  — pause_music, sticky until resume_music or a new play_music
 *   hold  — the Overseer hold (voice-hold.js)
 *   floor — the FloorTracker is in any state but QUIET or OFF. Fades out
 *           over 150 ms; resumes at QUIET with a 0.8 s fade-in at the
 *           same currentTime.
 *
 * Start: with a live floor the piece starts at the next change to QUIET,
 * so the Overseer's confirmation is not spoken over the first bars, or
 * after START_CAP_MS if QUIET never comes. With no live session (floor
 * OFF or not attached) it starts START_DELAY_MS after the call.
 *
 * Duck mode (weblab voice-music-duck T1, setMusicDuck(true)): the floor
 * never pauses the music. While anyone is talking the gain ramps down to
 * DUCK_RATIO of the level in 0.12 s, and back up over 0.6 s at QUIET. The
 * user and hold pauses are unchanged. An Overseer interruption while the
 * music plays is logged as barge_in_ducked_music; one with no user
 * transcript in BLEED_WAIT_MS counts as a sign the mic heard the music
 * (music_bleed_suspect) and steps the level down like a false pause.
 *
 * False triggers: a floor pause with no final user transcript and no
 * Overseer audio within FALSE_PAUSE_MS logs music_false_pause. Three in
 * FALSE_WINDOW_MS step the level down (LEVELS); it never steps back up
 * while the page is open.
 *
 * Volume goes through a Web Audio GainNode because iOS Safari ignores
 * HTMLAudioElement.volume. Events go to POST /voice/music/log.
 */

import { QUIET, OFF, OVERSEER, REPLY_PENDING } from './voice-turns.js';

const LEVELS = [0.35, 0.25, 0.18];
// The safe maximum gain is the first level: the loudest the player has
// ever run (the music log shows no gain above it) and already a level the
// mic hears on some devices (music_bleed_suspect), so a spoken "max"
// never goes past it. The originator's level is a percent of it.
const MAX_LEVEL = LEVELS[0];
const STEP_PERCENT = 25;       // "up" and "down" move the level this far
const MIN_STEP_PERCENT = 10;   // "down" stops here; only an exact 0 or "off" is silent
const LEVEL_WORDS = {
  off: 0, mute: 0, muted: 0, silent: 0, zero: 0,
  whisper: 10, barely: 10, faint: 10,
  quiet: 25, quieter: 25, low: 25, soft: 25, softly: 25, lower: 25,
  half: 50, medium: 50, middle: 50, mid: 50, normal: 50,
  'three quarters': 75, 'three-quarters': 75, loud: 75, louder: 75, high: 75,
  max: 100, maximum: 100, full: 100, loudest: 100, highest: 100,
};
const FADE_IN_S = 0.8;
const FADE_OUT_S = 1.0;
const FLOOR_FADE_OUT_S = 0.15;
const START_DELAY_MS = 2000;
const START_CAP_MS = 8000;
const FALSE_PAUSE_MS = 4000;
const FALSE_WINDOW_MS = 120000;
const FALSE_STEP_COUNT = 3;
const DUCK_RATIO = 0.4;        // lowered gain = level * 0.4 (0.35 -> 0.14, about -8 dB)
const DUCK_DOWN_S = 0.12;
const DUCK_UP_S = 0.6;
const BLEED_WAIT_MS = 3000;
const BLEED_STEP_COUNT = 2;
const SEARCH_TIMEOUT_MS = 25000;

let _audio = null;         // the one persistent HTMLAudioElement
let _ctx = null;           // AudioContext (null if Web Audio unavailable)
let _gain = null;          // GainNode
let _piece = null;         // search result being played (status "ok")
let _idx = 0;              // index into _piece.tracks
let _state = 'stopped';    // stopped | starting | playing | paused
let _startTimer = null;
let _stopTimer = null;
let _fadeTimer = null;     // floor pause: audio.pause() after the fade-out
let _searchAbort = null;
let _levelIdx = 0;         // index into LEVELS
let _userPercent = null;   // the originator's level, percent of MAX_LEVEL; null = automatic

let _userPaused = false;
let _holdPaused = false;
let _floorPaused = false;
let _floorOverride = false;  // started at the cap: ignore the floor until QUIET
let _floor = null;           // attached FloorTracker, or null
let _episode = null;         // {timer, transcript, overseer} of a floor pause
let _falseAt = [];           // times of recent false pauses
let _duck = false;           // duck mode: talk lowers the volume, never pauses
let _ducked = false;         // duck mode and anyone is talking right now
let _bleed = null;           // {timer, transcript} of an interruption while music plays
let _bleedAt = [];           // times of recent bleed suspects

// iOS recovery (only when primeMusic({resilient: true}) ran: the React page
// under weblab voice-music-react T1; the legacy page keeps its old path).
let _resilient = false;
let _analyser = null;        // taps the gain output so a probe can read the signal
let _probeTimers = [];
let _graphTries = 0;         // 0 = first graph, 1 = rebuilt once, 2 = direct element
let _direct = false;         // Web Audio abandoned: the element plays by itself
let _ourPause = 0;           // set while this module calls audio.pause()
let _savedSessionType = null; // navigator.audioSession.type before primeMusic changed it
let _releaseWhenDone = false; // the call ended while a piece was loaded: release at unload

function _now() { return new Date().toISOString(); }

/** Append one instrumentation event (fire-and-forget). */
export function musicLog(type, data = {}) {
  const evt = { at: _now(), type, music_state: _state,
                music_playing: _state === 'playing', ...data };
  console.log('[voice-music]', evt);
  try {
    fetch('/voice/music/log', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(evt),
      keepalive: true,
    }).catch(() => {});
  } catch (_) { /* never break the session for a log line */ }
}

function _showStop(show) {
  const b = document.getElementById('music-stop-btn');
  if (b) b.style.display = show ? 'flex' : 'none';
  _setView(show);
}

// What a page needs to draw the now-playing control without owning the
// player: whether a piece is loaded, its title and whether the originator
// paused it. The legacy page has a fixed #music-stop-btn and ignores this;
// the React page (weblab voice-music-react T1) subscribes to it. The view
// object is replaced, never changed, so a store can compare it by identity.
const _NONE = Object.freeze({ active: false, title: '', paused: false });
let _view = _NONE;
const _viewListeners = new Set();

function _setView(active) {
  const next = active && _piece
    ? { active: true, title: _piece.title || '', paused: _userPaused }
    : _NONE;
  if (next.active === _view.active && next.title === _view.title
      && next.paused === _view.paused) return;
  _view = next.active ? Object.freeze(next) : _NONE;
  for (const fn of Array.from(_viewListeners)) {
    try { fn(); } catch (_) { /* a view must not break the player */ }
  }
}

/** The now-playing view: {active, title, paused}. Same object until it changes. */
export function getMusicView() { return _view; }

/** Call fn when the now-playing view changes. Returns the unsubscribe function. */
export function subscribeMusicView(fn) {
  _viewListeners.add(fn);
  return () => { _viewListeners.delete(fn); };
}

function _audioSession() {
  try { return (navigator && navigator.audioSession) || null; } catch (_) { return null; }
}

/** What the page can say about where sound goes. Added to the lifecycle log rows. */
function _diag() {
  const d = {};
  try {
    if (_ctx) {
      d.ctx_state = _ctx.state;
      if (_ctx.baseLatency != null) d.ctx_base_latency = _ctx.baseLatency;
      if (_ctx.outputLatency != null) d.ctx_output_latency = _ctx.outputLatency;
      if (_ctx.sinkId != null) d.ctx_sink = typeof _ctx.sinkId === 'string' ? _ctx.sinkId : 'object';
    } else d.ctx_state = _direct ? 'direct' : 'none';
    if (_gain) d.gain = Math.round(_gain.gain.value * 1000) / 1000;
    if (_audio) {
      d.audio_muted = _audio.muted;
      d.audio_volume = _audio.volume;
      d.audio_paused = _audio.paused;
      d.audio_ready = _audio.readyState;
      d.audio_time = Math.round((_audio.currentTime || 0) * 10) / 10;
    }
    const as = _audioSession();
    if (as) { d.audio_session = as.type; d.audio_session_state = as.state; }
    d.graph_try = _graphTries;
    d.visible = document.visibilityState;
  } catch (_) { /* diagnostics never break playback */ }
  return d;
}

function _onCtxState() {
  musicLog('music_ctx_state', _diag());
  if (_resilient && _ctx && _ctx.state !== 'running' && _ctx.state !== 'closed'
      && _state === 'playing' && !_blocked()) {
    _ctx.resume().then(
      () => musicLog('music_ctx_resumed', _diag()),
      (err) => musicLog('music_ctx_resume_failed', { error: _errText(err), ..._diag() }));
  }
}

function _onSessionState() {
  musicLog('music_audio_session_state', _diag());
  const as = _audioSession();
  if (_resilient && as && as.state === 'active' && _state === 'playing' && !_blocked()) {
    _kick('audio_session_active');
  }
}

/** Bring a playing piece back after the system stopped it: ctx and element. */
async function _kick(why) {
  try {
    if (_ctx && _ctx.state !== 'running' && _ctx.state !== 'closed') await _ctx.resume();
    if (_audio && _audio.paused && _state === 'playing' && !_blocked()) await _audio.play();
    musicLog('music_kick', { why, ..._diag() });
  } catch (err) {
    musicLog('music_kick_failed', { why, error: _errText(err), ..._diag() });
  }
}

function _onElementPause() {
  if (_ourPause > 0 || !_audio || _audio.ended) return;
  if (_state !== 'playing' || _blocked()) return;
  musicLog('music_element_paused_by_system', _diag());
  if (_resilient) _kick('element_paused');
}

function _makeAudio() {
  const a = new Audio();
  a.preload = 'auto';
  a.setAttribute('playsinline', '');
  a.addEventListener('ended', _onEnded);
  a.addEventListener('pause', _onElementPause);
  return a;
}

function _buildGraph() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC || _direct) return;
  try {
    _ctx = new AC();
    const src = _ctx.createMediaElementSource(_audio);
    _gain = _ctx.createGain();
    _gain.gain.value = 0;
    src.connect(_gain);
    _gain.connect(_ctx.destination);
    _analyser = null;
    if (_ctx.createAnalyser) {
      _analyser = _ctx.createAnalyser();
      _analyser.fftSize = 512;
      _gain.connect(_analyser);  // a side branch: not part of the output path
    }
    if (_ctx.addEventListener) _ctx.addEventListener('statechange', _onCtxState);
  } catch (err) {
    console.warn('[voice-music] Web Audio unavailable, using element volume', err);
    _ctx = null;
    _gain = null;
    _analyser = null;
  }
}

function _ensureNodes() {
  if (!_audio) _audio = _makeAudio();
  if (!_ctx && !_direct) _buildGraph();
}

function _setLevel(level, seconds) {
  if (_gain && _ctx) {
    const t = _ctx.currentTime;
    _gain.gain.cancelScheduledValues(t);
    _gain.gain.setValueAtTime(_gain.gain.value, t);
    _gain.gain.linearRampToValueAtTime(level, t + Math.max(seconds, 0.01));
  } else if (_audio) {
    _audio.volume = level;  // desktop fallback; iOS ignores this
  }
}

function _clearTimers() {
  if (_startTimer) { clearTimeout(_startTimer); _startTimer = null; }
  if (_stopTimer) { clearTimeout(_stopTimer); _stopTimer = null; }
  if (_fadeTimer) { clearTimeout(_fadeTimer); _fadeTimer = null; }
  _endEpisode();
}

function _level() {
  return _userPercent == null ? LEVELS[_levelIdx] : MAX_LEVEL * _userPercent / 100;
}

/** The current level as a percent of the maximum, whoever set it. */
function _percent() { return Math.round(_level() / MAX_LEVEL * 100); }

/** Percent from the words a person says: "half", 40, "40%", 0.4. null if unclear. */
function _parsePercent(v) {
  if (typeof v === 'number' && Number.isFinite(v)) return v > 0 && v < 1 ? v * 100 : v;
  if (typeof v !== 'string') return null;
  const t = v.trim().toLowerCase().replace(/[.!?]+$/, '');
  if (!t) return null;
  if (Object.prototype.hasOwnProperty.call(LEVEL_WORDS, t)) return LEVEL_WORDS[t];
  const m = t.match(/^(\d+(?:\.\d+)?)\s*(%|percent)?$/);
  if (!m) return null;
  const n = Number(m[1]);
  return m[2] || n >= 1 ? n : n * 100;
}

/**
 * set_music_volume client tool. {change: 'up' | 'down'} moves the level one
 * step; {level: 'half' | 'quiet' | 'max' | 40 | '40%'} sets it exactly, as
 * a percent of the safe maximum. The originator's level replaces the
 * automatic one until the page reloads; ducking still applies on top.
 * Works with no music loaded: the level is kept for the next piece.
 */
export function setMusicVolume({ change, level } = {}) {
  let target = null;
  const dir = typeof change === 'string' ? change.trim().toLowerCase() : '';
  if (level != null && level !== '') {
    target = _parsePercent(level);
    if (target == null) {
      return { status: 'error', message: 'I could not tell what level that is. Ask for up, down, half, quiet, max or a number from 0 to 100.' };
    }
  } else if (dir === 'up' || dir === 'louder' || dir === 'down' || dir === 'quieter' || dir === 'softer') {
    const up = dir === 'up' || dir === 'louder';
    const now = _percent();
    target = up ? now + STEP_PERCENT : Math.max(now - STEP_PERCENT, MIN_STEP_PERCENT);
    if (!up && now <= MIN_STEP_PERCENT) target = now;
  } else {
    return { status: 'error', message: 'Say whether to turn it up or down, or give a level such as half, quiet, max or a number.' };
  }
  const clamped = target > 100;
  const from = _percent();
  _userPercent = Math.max(0, Math.min(100, Math.round(target)));
  const active = _state === 'playing';
  if (active) _setLevel(_effective(), 0.3);
  musicLog('music_volume_set', { from, to: _userPercent, clamped, via: level != null ? 'level' : 'change',
                                 level: _level(), playing: active });
  return { status: 'set', percent: _userPercent, max_percent: 100, clamped,
           playing: _state !== 'stopped', changed: from !== _userPercent };
}

/** The gain the music plays at now: the level, lowered while ducked. */
function _effective() { return _level() * (_ducked ? DUCK_RATIO : 1); }

/**
 * Duck mode on or off (weblab voice-music-duck). The engine calls this when
 * a session starts. Turning it on while the floor holds the music paused
 * resumes it, ducked.
 */
export function setMusicDuck(on) {
  const next = !!on;
  if (next === _duck) return;
  _duck = next;
  if (!_duck) { _ducked = false; _clearBleed(); return; }
  _endEpisode();
  _ducked = _floorLive() && _floor.floorState() !== QUIET;
  if (_floorPaused) { _floorPaused = false; _apply('floor'); }
  else if (_state === 'playing') _setLevel(_effective(), DUCK_DOWN_S);
  musicLog('music_duck_mode', { on: _duck, ratio: DUCK_RATIO });
}

function _floorLive() {
  return !!_floor && _floor.floorState() !== OFF;
}

function _blocked() { return _userPaused || _holdPaused || _floorPaused; }

function _track() { return _piece ? _piece.tracks[_idx] : null; }

function _position() {
  return _audio ? Math.round(_audio.currentTime || 0) : 0;
}

function _totalDuration(p) {
  return p.tracks.reduce((s, t) => s + (Number(t.duration_s) || 0), 0);
}

function _errText(err) { return String((err && err.message) || err); }

/**
 * Unlock audio inside a user gesture. Called from the mic-button tap.
 * `resilient` (the React page, weblab voice-music-react T1) also keeps the
 * iOS audio session in play-and-record from the start, so the mic that
 * starts a moment later does not switch the category under the music, and
 * turns on the recovery paths: resume on statechange, re-play when the
 * system pauses the element, and the silent-graph probe.
 */
export function primeMusic(opts = {}) {
  try {
    if (opts && opts.resilient) {
      _resilient = true;
      _releaseWhenDone = false;  // a new call: the audio is wanted again
      const as = _audioSession();
      if (as) {
        // Remember what the page had, so the end of the call can put it back.
        if (_savedSessionType == null) {
          try { _savedSessionType = as.type || 'auto'; } catch (_) { _savedSessionType = 'auto'; }
          if (_savedSessionType === 'play-and-record') _savedSessionType = 'auto';
        }
        try { as.type = 'play-and-record'; } catch (_) { /* older WebKit */ }
        try { as.onstatechange = _onSessionState; } catch (_) { /* no event */ }
      }
    }
    _ensureNodes();
    if (_ctx && _ctx.state === 'suspended') _ctx.resume().catch(() => {});
    musicLog('music_prime', { resilient: _resilient, ..._diag() });
  } catch (err) {
    console.warn('[voice-music] prime failed', err);
  }
}

async function _startAudio(fadeIn = FADE_IN_S) {
  if (_ctx && (_ctx.state === 'suspended'
      || (_resilient && _ctx.state !== 'running' && _ctx.state !== 'closed'))) {
    await _ctx.resume();
  }
  if (_fadeTimer) { clearTimeout(_fadeTimer); _fadeTimer = null; }
  _setLevel(0, 0);
  await _audio.play();
  _setLevel(_effective(), fadeIn);
  if (_resilient) _scheduleProbes();
}

function _pauseAudio() {
  if (!_audio) return;
  _ourPause += 1;
  _audio.pause();
  setTimeout(() => { _ourPause = Math.max(0, _ourPause - 1); }, 50);
}

// ---- Silent-graph probe ------------------------------------------------
// The element can report playing, with currentTime advancing, while the
// Web Audio graph carries no signal (an AudioContext made before the mic
// started and then cut off by iOS). The probe reads the analyser on the
// gain's output; two silent probes while the gain is up and the element is
// advancing mean the graph is dead, and the player rebuilds it, then falls
// back to the element alone.
const PROBE_AT_MS = [2000, 5000];
const PROBE_WINDOW_MS = 300;
const SIGNAL_PEAK = 0.0005;
let _silentProbes = 0;

function _clearProbes() {
  for (const t of _probeTimers) clearTimeout(t);
  _probeTimers = [];
}

function _scheduleProbes() {
  _clearProbes();
  _silentProbes = 0;
  PROBE_AT_MS.forEach((ms, i) => {
    _probeTimers.push(setTimeout(() => _probe(i + 1), ms));
  });
}

function _probe(n) {
  if (_state !== 'playing' || _blocked() || !_audio) return;
  const t0 = _audio.currentTime || 0;
  let peak = 0;
  const buf = _analyser ? new Float32Array(_analyser.fftSize) : null;
  const read = () => {
    if (!_analyser || !_analyser.getFloatTimeDomainData) return;
    _analyser.getFloatTimeDomainData(buf);
    for (let i = 0; i < buf.length; i++) peak = Math.max(peak, Math.abs(buf[i]));
  };
  read();
  const iv = setInterval(read, 50);
  setTimeout(() => {
    clearInterval(iv);
    read();
    if (_state !== 'playing' || _blocked() || !_audio) return;
    const advanced = (_audio.currentTime || 0) - t0 > 0.1;
    const gainUp = !_gain || _gain.gain.value > 0.05;
    const silent = !!_analyser && advanced && gainUp && !_audio.paused && peak < SIGNAL_PEAK;
    musicLog('music_probe', { n, peak: Math.round(peak * 100000) / 100000,
                              advanced, silent, ..._diag() });
    if (!silent) return;
    _silentProbes += 1;
    if (_silentProbes >= PROBE_AT_MS.length) _degrade();
  }, PROBE_WINDOW_MS);
}

/** Replace the element (and so its graph) at the same position and play on. */
async function _swapElement(direct) {
  const pos = _audio ? (_audio.currentTime || 0) : 0;
  const src = _track().url;
  const old = _audio;
  const oldCtx = _ctx;
  if (old) { _ourPause += 1; old.pause(); old.removeAttribute('src'); }
  _ctx = null; _gain = null; _analyser = null;
  if (oldCtx && oldCtx.close) { try { oldCtx.close(); } catch (_) { /* already closed */ } }
  _direct = direct;
  _audio = _makeAudio();
  _audio.loop = _piece.source === 'local';
  _audio.src = src;
  if (!direct) _buildGraph();
  await new Promise((res) => {
    let done = false;
    const fin = () => { if (!done) { done = true; res(); } };
    _audio.addEventListener('loadedmetadata', fin, { once: true });
    setTimeout(fin, 4000);
  });
  try { if (pos > 0) _audio.currentTime = pos; } catch (_) { /* unseekable */ }
  setTimeout(() => { _ourPause = Math.max(0, _ourPause - 1); }, 100);
  await _startAudio(0.3);
}

async function _degrade() {
  if (_graphTries >= 2) return;
  _graphTries += 1;
  const direct = _graphTries >= 2;
  musicLog('music_silent_graph', { action: direct ? 'direct_element' : 'rebuild_graph', ..._diag() });
  try {
    await _swapElement(direct);
    musicLog('music_graph_swapped', { direct, ..._diag() });
  } catch (err) {
    musicLog('music_error', { error: _errText(err), during: 'degrade' });
  }
}

/** Make the audio silent; `fadeS` > 0 fades first, keeping currentTime. */
function _silence(fadeS) {
  if (_fadeTimer) { clearTimeout(_fadeTimer); _fadeTimer = null; }
  if (!_audio) return;
  if (fadeS > 0 && _gain) {
    _setLevel(0, fadeS);
    _fadeTimer = setTimeout(() => {
      _fadeTimer = null;
      if (_state === 'paused' && _audio) _pauseAudio();
    }, fadeS * 1000);
  } else {
    _pauseAudio();
  }
}

/**
 * Bring the player in line with the pause flags. `why` names the flag
 * that just changed ('user' | 'hold' | 'floor') for the log row.
 */
async function _apply(why) {
  if (_state === 'playing' && _blocked()) {
    _state = 'paused';
    _silence(why === 'floor' ? FLOOR_FADE_OUT_S : 0);
    musicLog('music_pause_' + why, { position_s: _position(), ..._diag() });
    return true;
  }
  if (_state === 'paused' && !_blocked()) {
    try { await _startAudio(); } catch (err) {
      musicLog('music_error', { error: _errText(err) });
      return false;
    }
    if (_state !== 'paused' || _blocked()) return false;  // changed meanwhile
    _state = 'playing';
    musicLog('music_resume_' + why, { position_s: _position(), ..._diag() });
    return true;
  }
  if (_state === 'starting' && !_userPaused && !_holdPaused && !_startTimer
      && (!_floorLive() || _floor.floorState() === QUIET)) {
    await _beginPlayback();  // a start that was waiting on a pause flag
    return _state === 'playing';
  }
  return false;
}

/** Arm the start: next QUIET (cap START_CAP_MS) or START_DELAY_MS. */
function _armStart() {
  if (_startTimer) clearTimeout(_startTimer);
  if (_floorLive()) {
    _startTimer = setTimeout(() => {
      _startTimer = null;
      _floorOverride = true;  // QUIET never came; play, floor resumes control at QUIET
      _floorPaused = false;
      _beginPlayback();
    }, START_CAP_MS);
  } else {
    _startTimer = setTimeout(_beginPlayback, START_DELAY_MS);
  }
}

function _endEpisode() {
  if (_episode && _episode.timer) clearTimeout(_episode.timer);
  _episode = null;
}

function _judgeEpisode() {
  const ep = _episode;
  _episode = null;
  if (!ep || ep.transcript || ep.overseer) return;
  const now = Date.now();
  _falseAt = _falseAt.filter((t) => now - t < FALSE_WINDOW_MS);
  _falseAt.push(now);
  musicLog('music_false_pause', { count: _falseAt.length });
  if (_falseAt.length >= FALSE_STEP_COUNT) {
    _stepLevel();
    _falseAt = [];
  }
}

/** One step down the level ladder; never back up while the page is open. */
function _stepLevel() {
  if (_userPercent != null) {  // the originator chose the level; do not override it
    musicLog('music_level_step_skipped', { level: _level() });
    return;
  }
  if (_levelIdx >= LEVELS.length - 1) return;
  const from = _level();
  _levelIdx += 1;
  musicLog('music_level_step', { from, to: _level() });
  if (_state === 'playing') _setLevel(_effective(), 0.3);
}

function _clearBleed() {
  if (_bleed && _bleed.timer) clearTimeout(_bleed.timer);
  _bleed = null;
}

/**
 * Duck mode: an Overseer interruption while music plays. With no user
 * transcript within BLEED_WAIT_MS the interruption was probably the music
 * reaching the mic; two of those in FALSE_WINDOW_MS step the level down.
 */
function _watchBleed() {
  _clearBleed();
  const ep = { transcript: false, timer: null };
  ep.timer = setTimeout(() => {
    if (_bleed !== ep) return;
    _bleed = null;
    if (ep.transcript) return;
    const now = Date.now();
    _bleedAt = _bleedAt.filter((t) => now - t < FALSE_WINDOW_MS);
    _bleedAt.push(now);
    musicLog('music_bleed_suspect', { count: _bleedAt.length, level: _effective() });
    if (_bleedAt.length >= BLEED_STEP_COUNT) { _stepLevel(); _bleedAt = []; }
  }, BLEED_WAIT_MS);
  _bleed = ep;
}

function _onFloor(state, prev) {
  // A reply the page is waiting for (a final transcript, an injection, a
  // tool result) is a real exchange, not noise: the Overseer's audio may
  // start up to REPLY_PENDING_MS (6 s) in, later than the 4 s false-trigger
  // window, so such an episode is never judged false.
  if ((state === OVERSEER || state === REPLY_PENDING) && _episode) _episode.overseer = true;
  const clear = state === QUIET || state === OFF;
  if (_duck) {
    _onFloorDuck(state, prev, clear);
    return;
  }
  if (clear) _floorOverride = false;
  const wasPaused = _floorPaused;
  _floorPaused = !clear && !_floorOverride;
  if (_state === 'starting') {
    if (state === OFF && prev !== OFF) _armStart();  // session ended: no QUIET will come
    else if (state === QUIET && !_userPaused && !_holdPaused) {
      if (_startTimer) { clearTimeout(_startTimer); _startTimer = null; }
      _beginPlayback();
    }
    return;
  }
  if (_floorPaused && !wasPaused && _state === 'playing') {
    _endEpisode();
    _episode = { transcript: false, overseer: state === REPLY_PENDING,
                 timer: setTimeout(_judgeEpisode, FALSE_PAUSE_MS) };
  }
  _apply('floor');
}

/** Floor change in duck mode: ramp the gain; never pause for talk. */
function _onFloorDuck(state, prev, clear) {
  _floorOverride = false;
  _floorPaused = false;
  const was = _ducked;
  _ducked = !clear;
  if (_state === 'starting') {
    if (state === OFF && prev !== OFF) _armStart();  // session ended: no QUIET will come
    else if (state === QUIET && !_userPaused && !_holdPaused) {
      if (_startTimer) { clearTimeout(_startTimer); _startTimer = null; }
      _beginPlayback();
    }
    return;
  }
  if (_ducked === was || _state !== 'playing') return;
  _setLevel(_effective(), _ducked ? DUCK_DOWN_S : DUCK_UP_S);
  musicLog(_ducked ? 'music_duck_down' : 'music_duck_up',
           { floor: state, level: _effective() });
}

/**
 * M3: follow the page's FloorTracker. voice-session.js calls this after
 * the turn queue subscribes, so a queue release runs first in the tick.
 * Returns the unsubscribe function.
 */
export function attachMusicFloor(floor) {
  _floor = floor;
  // Read the floor's current state, not the event's: a queue release on
  // QUIET moves the floor to REPLY_PENDING inside the same dispatch, and
  // that nested change reaches music before the outer QUIET does.
  const off = floor.onFloorChange((s, prev) => _onFloor(floor.floorState(), prev));
  return () => { off(); if (_floor === floor) _floor = null; };
}

function _loadTrack(i) {
  _idx = i;
  _audio.loop = _piece.source === 'local';  // the ambient loop repeats
  _audio.src = _track().url;
}

let _beginning = false;

async function _beginPlayback() {
  _startTimer = null;
  if (_state !== 'starting' || _beginning || _userPaused || _holdPaused) return;
  _beginning = true;
  const piece = _piece;
  try {
    await _startAudio();
  } catch (err) {
    musicLog('music_error', { error: _errText(err) });
    if (_piece === piece) _unload();
    return;
  } finally {
    _beginning = false;
  }
  if (_piece !== piece || _state !== 'starting') return;  // stopped or replaced
  _state = 'playing';
  musicLog('music_start', { title: _piece.title, source: _piece.source,
                            track: _idx + 1, level: _level(), ducked: _ducked, ..._diag() });
  // A flag set while play() was pending (someone started talking).
  if (_blocked()) await _apply(_userPaused ? 'user' : _holdPaused ? 'hold' : 'floor');
}

async function _onEnded() {
  if (!_piece || _state !== 'playing') return;
  if (_idx + 1 >= _piece.tracks.length) {
    musicLog('music_ended', { title: _piece.title });
    _unload();
    return;
  }
  _loadTrack(_idx + 1);
  musicLog('music_track_next', { track: _idx + 1 });
  try { await _startAudio(0.05); } catch (err) {
    musicLog('music_error', { error: _errText(err) });
    _unload();
  }
}

/**
 * Give the iPhone's audio back after a call. primeMusic({resilient}) set
 * the page's audio session to play-and-record and made an AudioContext;
 * WebKit keeps that non-mixing session until the page lets go of it, so
 * another app's music (CarPlay, Spotify) stays cut off. This puts the
 * session type back and suspends the context. Only for the page that
 * primed resiliently; the legacy page never changed the session. It does
 * nothing while a piece is loaded: the music plays on, and the release
 * runs when the piece is unloaded.
 */
function _releaseAudio(why) {
  if (!_resilient || _state !== 'stopped') return;
  _releaseWhenDone = false;
  const before = _diag();
  const as = _audioSession();
  if (as) {
    try { as.type = _savedSessionType || 'auto'; } catch (_) { /* older WebKit */ }
  }
  _savedSessionType = null;
  if (_ctx && _ctx.state !== 'suspended' && _ctx.state !== 'closed' && _ctx.suspend) {
    try { _ctx.suspend().catch(() => {}); } catch (_) { /* already gone */ }
  }
  musicLog('music_audio_released', { why, was: before, ..._diag() });
}

function _unload() {
  _clearTimers();
  _clearProbes();
  if (_audio) { _pauseAudio(); _audio.removeAttribute('src'); }
  _piece = null;
  _idx = 0;
  _state = 'stopped';
  _userPaused = false;
  _holdPaused = false;
  _floorOverride = false;
  _clearBleed();
  _showStop(false);
  if (_releaseWhenDone) _releaseAudio('piece_ended');
}

async function _search(query) {
  if (_searchAbort) _searchAbort.abort();
  const ctl = new AbortController();
  _searchAbort = ctl;
  const timer = setTimeout(() => ctl.abort(), SEARCH_TIMEOUT_MS);
  try {
    const r = await fetch('/voice/music/search?q=' + encodeURIComponent(query || ''),
                          { signal: ctl.signal });
    if (!r.ok) throw new Error('search returned ' + r.status);
    return await r.json();
  } finally {
    clearTimeout(timer);
    if (_searchAbort === ctl) _searchAbort = null;
  }
}

/** play_music client tool. Replaces whatever is loaded. */
export async function playMusic({ query = '' } = {}) {
  _ensureNodes();
  let res;
  try {
    res = await _search(query);
  } catch (err) {
    musicLog('music_search_error', { query, error: _errText(err) });
    return { status: 'error',
             message: 'The music search did not answer. Nothing new is playing.' };
  }
  if (!res || res.status !== 'ok' || !res.tracks || !res.tracks.length) {
    musicLog('music_not_found', { query, tried: res && res.tried });
    return { status: 'not_found', query,
             tried: (res && res.tried) || [],
             near_misses: ((res && res.near_misses) || []).map((m) => m.title) };
  }
  if (_piece) _unload();
  _piece = res;
  _loadTrack(0);
  _state = 'starting';
  _showStop(true);
  _armStart();
  musicLog('music_starting', { query, title: res.title, source: res.source,
                               wait: _floorLive() ? 'quiet' : 'delay' });
  return {
    status: 'starting',
    title: res.title,
    performer: res.performer || res.credit || '',
    licence: res.licence,
    source: res.source,
    duration_s: _totalDuration(res),
    tracks: res.tracks.length,
  };
}

/** pause_music client tool: sticky until resume_music or play_music. */
export function pauseMusic() {
  if (_state === 'stopped') return { status: 'not_playing' };
  if (_startTimer) { clearTimeout(_startTimer); _startTimer = null; }
  _userPaused = true;
  _setView(true);
  if (_state === 'starting') musicLog('music_pause_user', { position_s: 0 });
  else if (_state === 'paused') musicLog('music_pause_user', { position_s: _position() });
  else _apply('user');
  return { status: 'paused', title: _piece.title, position_s: _position() };
}

/**
 * resume_music client tool: clears the sticky pause. With a live floor
 * the music is heard at the next QUIET, after the Overseer's answer.
 */
export async function resumeMusic() {
  if (_state === 'stopped') return { status: 'not_playing' };
  _userPaused = false;
  _setView(true);
  if (_state === 'starting' && !_startTimer && _floorLive()
      && _floor.floorState() !== QUIET) _armStart();
  else await _apply('user');
  if (_state === 'paused' && !_blocked()) {
    throw new Error('Music could not resume');
  }
  return { status: 'playing', title: _piece.title, position_s: _position() };
}

/**
 * Overseer hold (design.voice-overseer-hold Q4 `q`): pause music that is
 * loaded and not paused by the originator. Returns true if it paused, so
 * the hold resumes only what it paused; a sticky user pause is left alone.
 */
export function musicHoldPause() {
  if (_state === 'stopped' || _userPaused || _holdPaused) return false;
  if (_startTimer) { clearTimeout(_startTimer); _startTimer = null; }
  _holdPaused = true;
  if (_state === 'playing') _apply('hold');
  else musicLog('music_pause_hold', { position_s: _position() });
  return true;
}

/** Hold resumed: clear the hold's pause; the floor may still hold it. */
export async function musicHoldResume() {
  if (!_holdPaused) return false;
  _holdPaused = false;
  if (_state === 'starting' && !_startTimer && _floorLive()
      && _floor.floorState() !== QUIET) { _armStart(); return true; }
  await _apply('hold');
  return true;
}

/** stop_music client tool and the stop control. Fades out, then unloads. */
export function stopMusic(reason = 'tool') {
  if (_state === 'stopped') return { status: 'not_playing' };
  const wasPlaying = _state === 'playing';
  if (_startTimer) { clearTimeout(_startTimer); _startTimer = null; }
  if (_fadeTimer) { clearTimeout(_fadeTimer); _fadeTimer = null; }
  _endEpisode();
  musicLog('music_stop', { reason, title: _piece.title });
  if (!wasPlaying) { _unload(); return { status: 'stopped' }; }
  const seconds = reason === 'button' ? 0.4 : FADE_OUT_S;
  _setLevel(0, seconds);
  _state = 'stopped';
  _userPaused = false;
  _holdPaused = false;
  _showStop(false);
  if (_stopTimer) clearTimeout(_stopTimer);
  _stopTimer = setTimeout(() => {
    _stopTimer = null;
    if (_state === 'stopped') _unload();
  }, seconds * 1000);
  return { status: 'stopped' };
}

/** now_playing client tool. */
export function nowPlaying() {
  const volume = { volume_percent: _percent(), volume_set_by_user: _userPercent != null };
  if (_state === 'stopped' || !_piece) return { state: 'stopped', ...volume };
  const t = _track();
  let state = _state;
  if (_userPaused || _holdPaused) state = 'paused';
  else if (_state === 'paused') state = 'paused_for_talk';
  return {
    state,
    ducked: _ducked,
    ...volume,
    title: _piece.title,
    performer: _piece.performer || _piece.credit || '',
    track: t.title,
    track_n: _idx + 1,
    tracks: _piece.tracks.length,
    position_s: _position(),
    duration_s: Number(t.duration_s) || null,
  };
}

/**
 * Session ended: the music plays on until the piece ends or is stopped,
 * and then the audio session is released. With no music loaded it is
 * released now, so another app's audio comes back.
 */
export function musicOnSessionEnd() {
  if (_state !== 'stopped' || _stopTimer) {  // _stopTimer: a fade-out is finishing
    _releaseWhenDone = _resilient;
    musicLog('music_session_end', { kept_playing: true });
    return;
  }
  _releaseAudio('session_end');
}

/** Log a user transcript row that arrived while music played. */
export function musicOnUserText(text) {
  if (_episode) _episode.transcript = true;  // a real turn, not a false trigger
  if (_bleed) _bleed.transcript = true;      // the interruption was a real turn
  if (_state !== 'playing') return;
  musicLog('user_transcript_during_music', { text });
}

/** Log an Overseer interruption (the interrupted event or a mode change). */
export function musicOnInterruption(detail) {
  musicLog('overseer_interrupted', { detail: detail == null ? null : detail,
                                     ducked: _ducked, duck_mode: _duck });
  if (_duck && _state === 'playing') {
    musicLog('barge_in_ducked_music', { detail: detail == null ? null : detail,
                                        ducked: _ducked, level: _effective(),
                                        floor: _floor ? _floor.floorState() : null });
    _watchBleed();
  }
}

export function isMusicPlaying() { return _state === 'playing'; }

// Stop control: visible while a piece is loaded.
const _btn = document.getElementById('music-stop-btn');
if (_btn) _btn.addEventListener('click', () => stopMusic('button'));
