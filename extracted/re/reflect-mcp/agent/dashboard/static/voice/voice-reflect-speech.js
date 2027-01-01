/* @scry.entry
id: code.voice-reflect-speech~588cd4e7
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:spoken-reflect", "spoken-reflect", "topic:reflect-chat", "reflect-chat", "scope:dashboard", "dashboard"]
summary: >
  The page side of Reflect's replies read aloud on a call. createReflectSpeaker() takes a finished
  Reflect turn, asks POST /voice/reflect/speak for the audio in Reflect's voice and plays it in its own
  audio element, apart from the call's elements, so mute_output does not silence it. In arm T1 (brief)
  the mic goes off while it plays (half duplex, so Reflect's voice is not heard as the originator) and
  comes back after, whichever way playback ends. In arm T2 (full) the mic stays on and the originator
  talking over Reflect stops it (barge-in): the input level must pass a threshold set above the level
  the first 700 ms of Reflect's own voice produced, for 300 ms, so Reflect's output through the phone
  speaker is not taken for the originator. chime() plays the short local chime when an answer lands and
  nothing is read aloud (mic off for its length). Each reply played is logged: arm, seconds, barged. It starts only while the Overseer is
  not speaking, waits at most 20 s, and holds one waiting reply (a newer one replaces it). stop() ends
  playback at once and is what the Stop button calls; the Overseer starting to speak calls interrupt().
  A server answer of 204 (nothing to speak) or 403 (setting off) is silent; any other failure says
  "Reflect's voice is not available" once and leaves the text. Also: speak Reflect reply, spoken
  reply player, half duplex mic, set_mic false during playback, stop button, interrupt, Reflect voice
  not available, own audio element, SPOKEN line player, barge-in, T2 full arm, echo baseline, chime.
rationale: >
  The originator wants Reflect to speak its answers on a call (design.spoken-reflect-on-calls~396ae004).
  Playback rules (overlap, mic, stop, fallback) live here so they are testable without the 3,000-line
  engine.
applies: >
  changing how Reflect's spoken reply is played, changing the mic handling during playback, changing the
  Stop button or the voice-not-available line
seeded_questions:
  - "How does the page play Reflect's spoken reply?"
  - "Why does the mic go off while Reflect speaks?"
  - "What happens when Reflect's voice is not available?"
@scry.entry.end */
// Reflect's replies read aloud (client side). See reflect_speech.py and reflect_chat.py.

export const UNAVAILABLE_TEXT = "reflect's voice is not available";
const WAIT_FOR_QUIET_MS = 20000;
const RETRY_MS = 300;
// Barge-in (T2): the first BASELINE_MS of playback set the echo level; after that the input must pass
// max(MIN_LEVEL, echo * 1.8 + 0.06) for HOLD_MS (3 reads of 100 ms) to count as the originator talking.
export const TICK_MS = 100;
export const BASELINE_MS = 700;
export const HOLD_TICKS = 3;
export const MIN_LEVEL = 0.12;
const CHIME_URL = '/voice/reflect/chime.wav';
const CHIME_VOLUME = 0.35;

/**
 * @param {{
 *   fetchFn?: typeof fetch,
 *   makeAudio?: (url: string) => {play: () => Promise<void>, pause: () => void, volume?: number,
 *     addEventListener: (name: string, fn: () => void) => void},
 *   toUrl?: (blob: Blob) => string,
 *   revoke?: (url: string) => void,
 *   setMic: (on: boolean) => void,
 *   overseerSpeaking: () => boolean,
 *   inputLevel?: () => number,
 *   wait?: (fn: () => void, ms: number) => unknown,
 *   now?: () => number,
 *   onState?: (turnId: string, state: 'speaking'|'idle'|'unavailable', arm?: string) => void,
 *   log?: (rec: object) => void,
 * }} deps
 */
export function createReflectSpeaker(deps) {
  const fetchFn = deps.fetchFn || ((...a) => fetch(...a));
  const makeAudio = deps.makeAudio || ((url) => new Audio(url));
  const toUrl = deps.toUrl || ((blob) => URL.createObjectURL(blob));
  const revoke = deps.revoke || ((url) => URL.revokeObjectURL(url));
  const wait = deps.wait || ((fn, ms) => setTimeout(fn, ms));
  const now = deps.now || (() => Date.now());
  const level = deps.inputLevel || (() => 0);
  const state = (id, s, arm) => { if (deps.onState) deps.onState(id, s, arm); };
  const log = (rec) => { if (deps.log) { try { deps.log(rec); } catch (_) { /* not logged */ } } };

  let pending = null;   // {turn, arm, since}: the one reply waiting for a quiet moment
  let playing = null;   // {id, arm, audio, url, micOff, done, t0, barged}
  let fetching = 0;     // a token, so an interrupted fetch does not play late
  let chiming = false;

  function restore(p) {
    if (!p || p.done) return;
    p.done = true;
    if (p.micOff) { try { deps.setMic(true); } catch (_) { /* the call ended */ } }
    try { revoke(p.url); } catch (_) { /* ignore */ }
    playing = playing === p ? null : playing;
    const seconds = Math.round(((now() - p.t0) / 1000) * 10) / 10;
    log({ event: 'reply_played', arm: p.arm, turn: p.id, barged: !!p.barged, seconds });
    state(p.id, 'idle');
    if (pending) tryStart();
  }

  /** T2: the originator talking over Reflect stops it. Reads the input level every TICK_MS. */
  function watch(p) {
    let echo = 0;
    let loud = 0;
    const tick = () => {
      if (p.done || playing !== p) return;
      const lv = Number(level()) || 0;
      if (now() - p.t0 < BASELINE_MS) {
        echo = Math.max(echo, lv);      // reflect's own voice, heard back by the mic
      } else {
        const need = Math.max(MIN_LEVEL, echo * 1.8 + 0.06);
        loud = lv >= need ? loud + 1 : 0;
        if (loud >= HOLD_TICKS) {
          p.barged = true;
          try { p.audio.pause(); } catch (_) { /* ignore */ }
          restore(p);
          return;
        }
      }
      wait(tick, TICK_MS);
    };
    wait(tick, TICK_MS);
  }

  async function start(turn, arm) {
    const token = ++fetching;
    let res = null;
    try {
      res = await fetchFn('/voice/reflect/speak', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ turn_id: turn.id }),
      });
    } catch (_) { res = null; }
    if (token !== fetching) return;                       // stopped or replaced meanwhile
    if (res && (res.status === 204 || res.status === 403)) return;   // nothing to say, or off
    if (!res || !res.ok) { state(turn.id, 'unavailable'); return; }
    let blob = null;
    try { blob = await res.blob(); } catch (_) { blob = null; }
    if (token !== fetching) return;
    if (!blob || !blob.size) { state(turn.id, 'unavailable'); return; }
    if (deps.overseerSpeaking()) { pending = { turn, arm, since: now() }; schedule(); return; }
    const url = toUrl(blob);
    const audio = makeAudio(url);
    const p = { id: turn.id, arm, audio, url, micOff: false, done: false, t0: now(), barged: false };
    playing = p;
    // T1: Reflect's voice would reach the mic on speakers and be heard as the originator, so the mic is
    // off. T2 keeps the mic on so the originator can cut Reflect off.
    if (arm !== 'T2') {
      try { deps.setMic(false); p.micOff = true; } catch (_) { p.micOff = false; }
    }
    for (const name of ['ended', 'error', 'pause']) audio.addEventListener(name, () => restore(p));
    state(turn.id, 'speaking', arm);
    try {
      await audio.play();
      p.t0 = now();
      if (arm === 'T2' && !p.done) watch(p);
    } catch (_) {
      restore(p);
      state(turn.id, 'unavailable');
    }
  }

  function tryStart() {
    if (playing || !pending) return;
    const { turn, arm, since } = pending;
    if (deps.overseerSpeaking()) {
      if (now() - since > WAIT_FOR_QUIET_MS) { pending = null; return; }   // the text stays
      schedule();
      return;
    }
    pending = null;
    start(turn, arm).catch(() => state(turn.id, 'unavailable'));
  }

  let timer = null;
  function schedule() {
    if (timer !== null) return;
    timer = wait(() => { timer = null; tryStart(); }, RETRY_MS);
  }

  return {
    /** A finished Reflect turn to read aloud ('T1' the SPOKEN line, 'T2' the whole answer, adapted). */
    speak(turn, arm) {
      if (!turn || !turn.id) return;
      pending = { turn, arm: arm === 'T2' ? 'T2' : 'T1', since: now() };   // a newer reply replaces one waiting
      tryStart();
    },
    /** The short local chime: Reflect's answer landed and nothing is read aloud. Mic off for its length. */
    chime() {
      if (chiming || playing) return;
      chiming = true;
      let micOff = false;
      let audio = null;
      const done = () => {
        if (!chiming) return;
        chiming = false;
        if (micOff) { try { deps.setMic(true); } catch (_) { /* the call ended */ } }
      };
      try {
        audio = makeAudio(CHIME_URL);
        try { audio.volume = CHIME_VOLUME; } catch (_) { /* ignore */ }
        try { deps.setMic(false); micOff = true; } catch (_) { micOff = false; }
        for (const name of ['ended', 'error']) audio.addEventListener(name, done);
        wait(done, 1500);   // the clip is 0.3 s: never leave the mic off if no event comes
        const pl = audio.play();
        if (pl && typeof pl.catch === 'function') pl.catch(done);
      } catch (_) { done(); }
    },
    /** Stop at once: the Stop button. The text stays. */
    stop() {
      pending = null;
      fetching += 1;
      const p = playing;
      if (p) { try { p.audio.pause(); } catch (_) { /* ignore */ } restore(p); }
    },
    /** The Overseer began to speak: it has priority over Reflect. */
    interrupt() { this.stop(); },
    isSpeaking() { return !!playing; },
  };
}
