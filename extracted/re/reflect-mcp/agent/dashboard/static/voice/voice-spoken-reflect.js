/* @scry.entry
id: code.voice-spoken-reflect~f778565e
kind: code
status: active
weight: 0.7
tags: ["topic:spoken-reflect", "spoken-reflect", "topic:voice", "voice", "topic:reflect-chat", "reflect-chat", "scope:dashboard", "dashboard", "kind:code", "code"]
summary: >
  The page side of saying "at reflect" on an Overseer call (weblab voice-spoken-reflect). matchSpoken(text)
  says whether a final transcript starts with "at reflect", "at-reflect" or "@reflect" (after "hey", "ok",
  "okay", "um", "uh", "so", "like", "well", "hmm", "er" or "erm"; one "um" or "uh" may sit between "at" and "reflect") and returns the rest of the line; "add reflect" and "reflection" never match.
  createSpokenReflect(deps) is the controller the engine (voice-session.js) calls with each final line:
  on a match it mutes the Overseer for that turn, tells the model the line went to Reflect, sends the rest
  to Reflect chat with via "voice", plays the cached "Acknowledged." clip when that setting is on, hides the
  Overseer's row for the turn, and unmutes when the turn ends, the next line comes, 8 seconds pass with no reply, or 25 seconds pass. It
  keeps the routed line open (routedOpen) until the next line, 60 seconds or the call's end, and tells the
  server through POST /voice/reflect/routed so ask_reflect and add_to_reflect_ask make no ask for it. It
  logs to POST /voice/reflect/spoken-log: every line whose first four words contain "reflect" with matched
  or not, and the mute to first audio time. Under C nothing happens. Also: spoken at reflect matcher, at
  reflect call, Acknowledged clip, mute Overseer one turn, reflect-spoken-routing.jsonl, voice-spoken-reflect,
  hide Overseer row, add reflect not matched.
rationale: >
  The page sees the final transcript before anything else and can mute and route deterministically, so
  the Overseer's model is not trusted to stay silent (design.spoken-reflect-on-calls~396ae004). Keeping
  it out of the 3,000-line engine keeps the matcher and the mute rules testable without a call.
applies: >
  changing what words route a line to Reflect, changing the mute for a routed line, changing the
  Acknowledged clip, reading the spoken routing log
seeded_questions:
  - "Which words route a spoken line to Reflect?"
  - "Does add reflect match at reflect?"
  - "When does the Overseer unmute after an at reflect line?"
  - "spoken at reflect matcher"
@scry.entry.end */
// Spoken "at reflect" on calls (page side). See reflect_voice.py and
// design.spoken-reflect-on-calls~396ae004.

const FILLER = /^(?:(?:hey|ok|okay|um+|uh+|so|like|well|hmm+|hm|erm|er|err)[\s,.!?-]+)+/i;
// One "um" or "uh" may sit between "at" and "reflect" ("at, uh, reflect").
const START = /^(?:@\s*reflect|at[\s,.-]+(?:(?:um+|uh+)[\s,.-]+)?reflect)(?![\w'\u2019])[\s,:;.!?-]*/i;

/** Longest the Overseer stays muted for a routed line once it has started to speak, in ms. */
export const MAX_MUTE_MS = 25000;
/** How long the mute waits for an Overseer reply that never starts (it called skip_turn), in ms. */
export const QUIET_MUTE_MS = 8000;

/** How long a routed line keeps the Overseer's ask tools shut, in ms (the server holds the same limit). */
export const ROUTED_OPEN_MS = 60000;
/** What the page's ask tools answer while a routed line is open. */
export const ROUTED_REFUSAL =
  'No ask was made: the originator\'s last line was addressed to reflect (at reflect) and went to ' +
  'reflect chat, not to you. Say nothing: call skip_turn.';

export const CONTEXT_ROUTED =
  '[SPOKEN @REFLECT] The originator\'s last line was addressed to reflect and the page has sent it to ' +
  'reflect. It is not for you. Say nothing: call skip_turn and do not answer it.';
export const CONTEXT_SLASH =
  '[SLASH COMMAND] The originator\'s last line was a slash command that the page has handled. ' +
  'It is not for you. Say nothing: call skip_turn and do not answer it.';
export const CONTEXT_DONE =
  '[SPOKEN @REFLECT] That line went to reflect, not to you; your reply to it was not heard.';
export const CONTEXT_FAILED =
  '[SPOKEN @REFLECT] The originator\'s last line was meant for reflect, but it did not reach reflect. ' +
  'Tell them in one short sentence that it was not sent.';

/**
 * Does a final transcript start with "at reflect"? Leading "hey", "ok",
 * "okay", "um", "uh", "so", "like", "well", "hmm", "er" and "erm" are
 * dropped first (repeated, with punctuation between), and one "um" or
 * "uh" may sit between "at" and "reflect". Only the start is looked at:
 * the rest of the line is returned as said. "add reflect" is a real
 * command and never matches; neither does "reflection".
 * @param {string} text
 * @returns {{text: string} | null} the rest of the line, or null
 */
export function matchSpoken(text) {
  const words = String(text == null ? '' : text).trim().replace(FILLER, '');
  const m = START.exec(words);
  if (!m) return null;
  const rest = words.slice(m[0].length).trim();
  return rest ? { text: rest } : null;
}

/** The arms that route a line: C, T1, T2 and T3. "off" routes nothing. */
function routing(arm) { return arm === 'C' || arm === 'T1' || arm === 'T2' || arm === 'T3'; }

/** The transcript's form of a line sent to Reflect: "@reflect" and the rest (display only). */
export function atReflect(rest) { return '@reflect ' + String(rest == null ? '' : rest).trim(); }

/**
 * How a spoken line is drawn in the transcript: "@reflect ..." when it
 * starts with "at reflect" and has words after it (also while it is still
 * a live partial row), otherwise the line as said. Display only: the raw
 * words stay in the turn log.
 * @param {string} text
 * @returns {string}
 */
export function spokenDisplay(text) {
  const m = matchSpoken(text);
  return m ? atReflect(m.text) : String(text == null ? '' : text);
}

/** Whether the first four words of a line hold "reflect" (what the log keeps). */
export function mentionsReflect(text) {
  return String(text == null ? '' : text).toLowerCase().split(/\s+/).slice(0, 4)
    .some((w) => w.includes('reflect'));
}

/**
 * @param {{
 *   mode: () => string,                    // the call's arm: 'C', 'T1', 'T2', 'T3', or 'off'
 *   ackOn: () => boolean,                  // the "Acknowledged." setting
 *   provider?: () => string,
 *   send: (text: string, opts: object) => Promise<boolean>,
 *   mute: (on: boolean) => void,
 *   context: (text: string) => void,
 *   playAck: () => Promise<void>,          // rejects when the clip cannot play
 *   log: (rec: object) => void,
 *   routed?: (on: boolean) => void,        // tells the server a routed line is open (on) or over (off)
 *   now?: () => number,
 *   setTimer?: (fn: () => void, ms: number) => unknown,
 *   clearTimer?: (t: unknown) => void,
 * }} deps
 */
export function createSpokenReflect(deps) {
  const now = deps.now || (() => Date.now());
  const setTimer = deps.setTimer || ((fn, ms) => setTimeout(fn, ms));
  const clearTimer = deps.clearTimer || ((t) => clearTimeout(t));
  let muted = false;
  let mutedAt = 0;
  let timer = null;
  let heard = false;      // the Overseer made sound in the muted turn
  let loggedAudio = false;
  let speakingSince = 0;  // when the Overseer's audio began, 0 when quiet
  let routedAt = 0;       // when the latest routed line began, 0 when no routed line is open

  // The mute only silences audio: the provider still hears the line and its
  // model may call ask_reflect on it. So the routed line stays "open" past the
  // mute until another line, the call's end or ROUTED_OPEN_MS, and the ask
  // tools (page and server) make nothing while it is open.
  function setRouted(on) {
    if (on) routedAt = now(); else if (!routedAt) return; else routedAt = 0;
    try { if (deps.routed) deps.routed(on); } catch (_) { /* ignore */ }
  }

  function release(why) {
    if (!muted) return;
    muted = false;
    if (timer !== null) { clearTimer(timer); timer = null; }
    try { deps.mute(false); } catch (_) { /* ignore */ }
    if (heard) { try { deps.context(CONTEXT_DONE); } catch (_) { /* ignore */ } }
    heard = false;
    deps.log({ event: 'release', why, held_ms: now() - mutedAt });
  }

  return {
    /** True when the line is for Reflect (the weblab is on and it matches); does not act. */
    wants(text) { return routing(deps.mode()) && matchSpoken(text) !== null; },

    /**
     * A final line of the originator's turn. Returns the text sent to
     * Reflect when it was routed, or null when the Overseer should have it.
     * `opts.drawYou` is false when the page has already drawn the row.
     */
    async handle(text, opts = {}) {
      if (!routing(deps.mode())) return null;
      // A new line ends any earlier routed turn at once.
      release('next_line');
      const m = matchSpoken(text);
      if (mentionsReflect(text)) {
        deps.log({ event: 'line', text: String(text).slice(0, 300), matched: m !== null,
                   provider: deps.provider ? deps.provider() : '' });
      }
      if (!m) { setRouted(false); return null; }
      setRouted(true);
      muted = true;
      mutedAt = now();
      heard = false;
      loggedAudio = false;
      // The Overseer already talking at this moment is the leak the weblab measures.
      const leak = speakingSince ? mutedAt - speakingSince : 0;
      deps.mute(true);
      deps.context(CONTEXT_ROUTED);
      timer = setTimer(() => release('quiet'), QUIET_MUTE_MS);
      let ok = false;
      try { ok = await deps.send(m.text, { via: 'voice', drawYou: opts.drawYou !== false }); } catch (_) { ok = false; }
      deps.log({ event: 'routed', ok, leak_ms: leak, provider: deps.provider ? deps.provider() : '' });
      if (!ok) {
        setRouted(false);
        release('send_failed');
        try { deps.context(CONTEXT_FAILED); } catch (_) { /* ignore */ }
        return null;
      }
      // The clip belongs to arms T1, T2 and T3; C routes the line and says nothing.
      if (deps.ackOn() && ['T1', 'T2', 'T3'].includes(deps.mode())) {
        try { await deps.playAck(); } catch (err) {
          deps.log({ event: 'ack_failed', error: String((err && err.message) || err).slice(0, 120) });
        }
      }
      return m.text;
    },

    /**
     * A line the page handles itself (a slash command): hide the Overseer's
     * reply to it, as for a routed line, and run `run`. Works under any arm
     * of the weblab: the mute is the page's, not the routing's.
     */
    async handleSlash(run) {
      release('next_line');
      muted = true;
      mutedAt = now();
      heard = false;
      loggedAudio = false;
      deps.mute(true);
      deps.context(CONTEXT_SLASH);
      timer = setTimer(() => release('quiet'), QUIET_MUTE_MS);
      try { return await run(); } catch (_) { return false; }
    },

    /** The Overseer's audio state, from the adapter's mode events. */
    onMode(mode) {
      if (mode === 'speaking') {
        if (!speakingSince) speakingSince = now();
        if (muted) {
          heard = true;
          // A reply is coming: hold the mute until it ends, up to the longest wait.
          if (timer !== null) clearTimer(timer);
          timer = setTimer(() => release('timeout'), MAX_MUTE_MS);
          if (!loggedAudio) {
            loggedAudio = true;
            deps.log({ event: 'mute_to_first_audio', ms: now() - mutedAt });
          }
        }
      } else if (mode === 'listening') {
        speakingSince = 0;
        // The muted turn's reply, if any, is over.
        if (muted && heard) release('turn_end');
      }
    },

    /** True while the originator's latest line went to Reflect: the Overseer's ask tools must make no ask. */
    routedOpen() { return routedAt > 0 && now() - routedAt < ROUTED_OPEN_MS; },

    /** A line that is not spoken (a typed one) ends the routed line. */
    clearRouted() { setRouted(false); },

    /** True while the Overseer's reply to a routed line is hidden. */
    hidesOverseer() { return muted; },

    /** The Overseer's final text of a hidden turn arrived: the turn is over. */
    overseerFinal() { if (muted) { heard = true; release('turn_end'); } },

    /** The call ended: drop the mute without a note. */
    end() { heard = false; setRouted(false); release('call_end'); },

    /** For tests. */
    isMuted() { return muted; },
  };
}
