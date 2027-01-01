/* @scry.entry
id: code.voice-said-js~3ed74fc2
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:ask-wording", "ask-wording", "ask_reflect", "add_to_reflect_ask", "gemini-live", "scope:dashboard", "dashboard"]
summary: >
  Keeps the originator's own spoken lines of a /voice call so the page can
  send them with an ask the Overseer makes. note(text) records a final
  spoken line. forAsk() gives the lines said since the last ask-bearing
  turn: at most 8 lines, 3,000 characters and 180 seconds back, oldest
  first, and marks them used; the next spoken line then drops the used
  ones, so several asks made in one turn carry the same lines and a later
  ask does not carry an earlier request (a typed line drops them too,
  through newTurn()). voice-session.js sends them as
  `said` in POST /voice/ask and POST /voice/job/<id>/addendum when the
  tool runs in the page (Gemini Live), and voice_page.py puts them under
  the ask in the message reflect reads. Also: said lines, originator's
  words with the ask, ask drops detail, Gemini ask summary, last sentence
  only, createSaid, SAID_MAX_LINES, SAID_MAX_CHARS, SAID_WINDOW_MS,
  transcript lines sent with ask_reflect.
rationale: >
  On Gemini Live the Overseer writes the ask from audio and leaves parts
  of the request out: 16 of 63 real asks after the Ask wording rule of
  0.10.354 still lost a detail, 7 of them by sending only the last
  sentence (directive a32b4e86). The page holds the transcript, so it
  sends the words themselves and reflect no longer depends on what the
  model wrote.
applies: >
  changing what the page sends with ask_reflect, changing how many of the
  originator's lines reach reflect, debugging an ask that lost detail,
  measuring Gemini ask wording
seeded_questions:
  - "How do the originator's own words reach reflect with an ask?"
  - "Which spoken lines does the page send with ask_reflect?"
  - "voice said lines ask_reflect Gemini detail"
@scry.entry.end */

/** How far back a line may be when an ask is made. */
export const SAID_WINDOW_MS = 180000;
/** The most lines sent with one ask. */
export const SAID_MAX_LINES = 8;
/** The most characters sent with one ask, over all its lines. */
export const SAID_MAX_CHARS = 3000;
/** Ends a line that was cut to fit SAID_MAX_CHARS. */
export const SAID_CUT = ' [cut]';

/**
 * The originator's spoken lines of one call, for the asks made from them.
 * `now` gives the time in milliseconds (a test passes its own clock).
 */
export function createSaid(now = () => Date.now()) {
  let lines = [];
  // True once forAsk() gave the lines to an ask: the next line said
  // starts a new request, so the used lines go.
  let used = false;

  return {
    /** A final line the originator said (not typed, not injected). */
    note(text) {
      const words = String(text || '').replace(/\s+/g, ' ').trim();
      if (!words) return;
      if (used) { lines = []; used = false; }
      lines.push({ text: words, at: now() });
      // Never hold more than a few asks' worth.
      if (lines.length > SAID_MAX_LINES * 4) lines = lines.slice(-SAID_MAX_LINES * 4);
    },

    /**
     * The lines an ask made now carries, oldest first. The newest lines
     * are kept when there are too many; a line that does not fit whole
     * keeps its start and ends with SAID_CUT.
     */
    forAsk() {
      const since = now() - SAID_WINDOW_MS;
      const recent = lines.filter(l => l.at >= since).slice(-SAID_MAX_LINES);
      const out = [];
      let room = SAID_MAX_CHARS;
      for (let i = recent.length - 1; i >= 0 && room > 0; i -= 1) {
        const t = recent[i].text;
        if (t.length <= room) {
          out.unshift(t);
          room -= t.length;
        } else {
          const keep = room - SAID_CUT.length;
          if (keep > 0) out.unshift(t.slice(0, keep) + SAID_CUT);
          room = 0;
        }
      }
      used = true;
      return out;
    },

    /**
     * The originator started a new request some other way (a typed
     * line): lines an ask already carried go, and nothing is recorded.
     */
    newTurn() {
      if (used) { lines = []; used = false; }
    },

    /** Forget everything (a call ended). */
    reset() { lines = []; used = false; },
  };
}
