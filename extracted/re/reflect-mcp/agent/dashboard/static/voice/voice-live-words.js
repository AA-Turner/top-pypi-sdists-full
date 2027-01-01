/* <!-- @scry.entry
id: code.voice-live-words~d444a520
kind: code
status: active
weight: 0.6
tags:
  - "topic:voice"
  - "voice"
  - "topic:transcript"
  - "transcript"
  - "speech-recognition"
  - "live-words"
  - "scope:dashboard"
  - "dashboard"
summary: >
  The originator's words drawn live on /voice while they speak (originator
  request 50254e6d, 2026-12-19). ElevenLabs sends the user's transcript
  only when the turn ends (client 1.42.1 and 1.44.0 alike), so during a
  voice call LiveWords runs the browser's own speech recognition
  (SpeechRecognition or webkitSpeechRecognition, continuous, interim
  results, the engine the originator chose for dictation on question 333)
  and hands the turn's words so far to onWords. turnDone() drops what was
  heard when the provider's final transcript arrives, so the next turn
  starts empty. A recognizer error that means it cannot run (not-allowed,
  service-not-allowed, audio-capture, network, language-not-supported)
  turns it off for the call with no message. liveWordsAllowed() keeps it
  to desktop Chromium: on iPhone and Android the system recognizer can
  take the microphone from the call, which has not been tested, so it is
  off there unless the page is opened once with ?livewords=on (the React
  store keeps it in localStorage voice.liveWords and hands it to the
  engine with setLiveWords; ?livewords=off or =auto undoes it).
  echoOf() tells words that are the Overseer's own speech heard through
  the speakers. The recognizer hears the raw microphone, with no echo
  cancellation, so LiveWords judges each recognizer segment on its own
  through isEcho and judges the carried segments again on every redraw:
  one segment of echo never carries the turn (bug 633941b8, 2026-12-20).
  The engine's isEcho compares with everything the Overseer said in the
  last 90 s, in full as soon as its text arrives, plus a 2.5 s tail after
  she stops. Also: self-echo, Overseer transcribed as You, speaker echo, live user words, interim transcript, partial user
  transcript, the originator's row while speaking, Web Speech API, voice
  call speech recognition, livewords, echo filter, LiveWords.
rationale: >
  The user's row appeared only after the turn ended, while the Overseer's
  row grows as she speaks; this gives the originator's row the same live
  behaviour without spending credits.
applies: >
  changing how the originator's row is drawn during a call, debugging
  words that appear twice, turning live words on for a phone, changing
  the speech recognition used on /voice
seeded_questions:
  - "Why do my words appear live on the voice page?"
  - "Is live speech recognition on for iPhone?"
  - "voice live user words interim speech recognition"
  - "How do I turn live words on for a phone?"
@scry.entry.end --> */

/** Errors after which the recognizer cannot work for this call. */
const FATAL = new Set(['not-allowed', 'service-not-allowed', 'audio-capture',
  'network', 'language-not-supported', 'bad-grammar']);
/** A run that ends this soon after it started counts as a quick end. */
const QUICK_END_MS = 1000;
/** After this many quick ends in a row the recognizer stays off. */
const MAX_QUICK_ENDS = 5;
/** The browser's recognizer class, or null. */
export function recognizerClass(g = globalThis) {
  if (!g) return null;
  return g.SpeechRecognition || g.webkitSpeechRecognition || null;
}

/** A phone or tablet, where the system recognizer may hold the mic. */
export function isMobile(nav) {
  if (!nav) return false;
  const ua = String(nav.userAgent || '');
  if (/iPhone|iPad|iPod|Android/i.test(ua)) return true;
  // iPadOS asks for the desktop site and says it is a Mac.
  return nav.platform === 'MacIntel' && Number(nav.maxTouchPoints) > 1;
}

/** Desktop Chromium (Chrome, Edge, Brave ...), the browsers checked. */
export function isDesktopChromium(nav) {
  if (!nav || isMobile(nav)) return false;
  const brands = nav.userAgentData && nav.userAgentData.brands;
  if (Array.isArray(brands) && brands.some(b => /Chromium/.test(b.brand))) return true;
  // Safari's user agent has no "Chrome/"; Edge's and Brave's do.
  return /Chrome\//.test(String(nav.userAgent || ''));
}

/**
 * Whether to run live words on this page. `pref` is the page's choice,
 * 'on', 'off' or 'auto' (the view reads it from ?livewords= and
 * localStorage voice.liveWords and hands it to the engine).
 */
export function liveWordsAllowed(pref = 'auto', g = globalThis) {
  if (!recognizerClass(g)) return false;
  if (pref === 'on') return true;
  if (pref === 'off') return false;
  return isDesktopChromium(g && g.navigator);
}

/**
 * What the turn log records about the client at the start of a call:
 * the user agent, the kind of client, and whether live words run.
 */
export function clientInfo(liveWords, g = globalThis) {
  const nav = (g && g.navigator) || null;
  let standalone = false;
  try { standalone = !!(g && g.matchMedia && g.matchMedia('(display-mode: standalone)').matches); } catch (_) { /* ignore */ }
  return {
    ua: nav ? String(nav.userAgent || '').slice(0, 240) : '',
    mobile: isMobile(nav),
    desktop_chromium: isDesktopChromium(nav),
    recognizer: !!recognizerClass(g),
    live_words: !!liveWords,
    standalone,
  };
}

const _words = s => String(s || '').toLowerCase().match(/[a-z0-9']+/g) || [];

/**
 * True when `heard` is most likely the Overseer's own speech picked up by
 * the microphone: 60% or more of its words are in what she has just said.
 * While she is speaking, fewer than three words are too few to tell, so
 * they count as echo as well.
 */
export function echoOf(heard, overseerText, speaking) {
  const words = _words(heard);
  if (words.length === 0) return true;
  if (speaking && words.length < 3) return true;
  const said = new Set(_words(overseerText));
  if (said.size === 0) return false;
  const hits = words.filter(w => said.has(w)).length;
  return words.length >= 2 && hits / words.length >= 0.6;
}

/**
 * Speech recognition for the length of a call. onWords(text) gets the
 * whole of the turn heard so far, each time it changes.
 */
export class LiveWords {
  constructor({ onWords, isEcho = () => false, getClass = () => recognizerClass(),
    now = () => Date.now(), log = () => {}, verbose = () => false } = {}) {
    this._onWords = onWords || (() => {});
    // log(kind, data): what the recognizer does, for the call's turn log
    // (originator bug 7f636f80: a hold's wake word was never heard and
    // nothing showed whether the recognizer had heard anything).
    // verbose(): true while interim results are worth logging too (a hold).
    this._log = log;
    this._verbose = verbose;
    this._runs = 0;
    this._lastInterimLog = 0;
    // isEcho(segment): true when one recognizer segment is the Overseer
    // heard through the speakers. Each segment is judged on its own, and
    // judged again whenever the turn is redrawn, so one segment of echo
    // never carries the rest of the turn with it (bug 633941b8).
    this._isEcho = isEcho;
    this._getClass = getClass;
    this._now = now;
    this._rec = null;
    this._on = false;      // the call wants it running
    this._paused = false;  // muted
    this._dead = false;    // it cannot run for this call
    this._gen = 0;         // a run's results count only while its gen is current
    this._carry = [];      // segments of this turn from runs that have ended
    this._last = '';
    this._startedAt = 0;
    this._quickEnds = 0;
    this._proven = false;  // it has returned words in this call
  }

  /** The call is live: listen. */
  start() {
    this._on = true;
    this._dead = false;
    this._quickEnds = 0;
    this._proven = false;
    this._reset();
    this._run();
  }

  /** The call ended: stop, and say nothing more. */
  stop() {
    this._on = false;
    this._reset();
    this._halt();
  }

  /** Muted: stop listening until unmuted, and drop the turn so far. */
  pause(on) {
    this._paused = !!on;
    this._reset();
    if (this._paused) this._halt();
    else this._run();
  }

  /** The provider sent this turn's final words: the next turn starts empty. */
  turnDone() {
    this._reset();
    // Results still in flight belong to the turn that ended.
    this._halt();
    this._run();
  }

  get running() { return !!this._rec; }

  /** True once the recognizer has returned words in this call: it works
   *  here (one that starts and never answers is not proven). */
  get proven() { return this._proven; }

  _reset() { this._carry = []; this._last = ''; }

  _halt() {
    const rec = this._rec;
    this._rec = null;
    this._gen++;
    if (rec) { try { rec.abort(); } catch (_) { /* ignore */ } }
  }

  _run() {
    if (!this._on || this._paused || this._dead || this._rec) return;
    const Cls = this._getClass();
    if (!Cls) { this._dead = true; return; }
    let rec;
    try {
      rec = new Cls();
      rec.continuous = true;
      rec.interimResults = true;
      try { rec.lang = (globalThis.navigator && navigator.language) || 'en-US'; } catch (_) { /* ignore */ }
    } catch (_) { this._dead = true; return; }
    const gen = ++this._gen;
    const run = ++this._runs;
    let heard = [];
    let nResults = 0;
    rec.onresult = (ev) => {
      if (gen !== this._gen) return;
      nResults++;
      this._logResult(run, nResults, ev);
      const segs = [];
      const results = ev.results || [];
      for (let i = 0; i < results.length; i++) {
        const alt = results[i] && results[i][0];
        const seg = alt && alt.transcript ? String(alt.transcript).trim() : '';
        if (seg) segs.push(seg);
      }
      heard = segs;
      if (segs.length) this._proven = true;
      this._say([...this._carry, ...heard]);
    };
    rec.onerror = (ev) => {
      if (gen !== this._gen) return;
      this._emitLog('rec_error', { run, error: String((ev && ev.error) || '') });
      if (FATAL.has(ev && ev.error)) this._dead = true;
    };
    rec.onend = () => {
      if (gen !== this._gen) return;
      // The browser ends a run on its own (silence, time): keep the
      // turn's words and listen again.
      this._rec = null;
      this._emitLog('rec_end', { run, ms: this._now() - this._startedAt, results: nResults });
      if (heard.length) this._carry = [...this._carry, ...heard];
      this._quickEnds = this._now() - this._startedAt < QUICK_END_MS ? this._quickEnds + 1 : 0;
      if (this._quickEnds >= MAX_QUICK_ENDS) this._dead = true;
      this._run();
    };
    this._rec = rec;
    this._startedAt = this._now();
    this._emitLog('rec_start', { run });
    try { rec.start(); } catch (_) { this._rec = null; this._dead = true; this._emitLog('rec_error', { run, error: 'start-threw' }); }
  }

  _emitLog(kind, data) {
    try { this._log(kind, data); } catch (_) { /* logging never breaks listening */ }
  }

  /** Log what came back: the first result of a run, every final, and
   *  (while verbose) the interim ones at most twice a second. */
  _logResult(run, n, ev) {
    const results = (ev && ev.results) || [];
    const last = results[results.length - 1];
    const alt = last && last[0];
    const text = alt && alt.transcript ? String(alt.transcript).trim().slice(0, 200) : '';
    const final = !!(last && last.isFinal);
    const t = this._now();
    let verbose = false;
    try { verbose = !!this._verbose(); } catch (_) { /* ignore */ }
    if (!final && n > 1 && !(verbose && t - this._lastInterimLog >= 500)) return;
    if (!final) this._lastInterimLog = t;
    this._emitLog('rec_result', { run, n, final, text, segments: results.length });
  }

  /** Draw the turn: its segments that are not echo, joined. */
  _say(segs) {
    const kept = segs.filter((seg) => {
      try { return !this._isEcho(seg); } catch (_) { return true; }
    });
    const text = kept.join(' ').replace(/\s+/g, ' ').trim();
    if (text === this._last) return;
    if (!text && !this._last) return;
    this._last = text;
    try { this._onWords(text); } catch (err) { console.warn('[voice] live words', err); }
  }
}
