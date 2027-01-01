/* @scry.entry
id: code.voice-hold-js~b9968598
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:overseer-hold", "overseer-hold", "topic:turn-taking", "turn-taking", "scope:dashboard", "dashboard", "elevenlabs", "hold", "resume-words"]
summary: >
  The Overseer hold on /voice (design.voice-overseer-hold unit H2). The
  hold(reason) page tool closes the turn queue's 'overseer-hold'
  release gate, pauses named music it found playing, tells the voice
  adapter's connection hold(true) (on ElevenLabs: the HOLD ON note that
  asks for skip_turn) and mutes Overseer audio with mute_output(true)
  on the first user transcript or after 3 s, so "Holding." is heard. A
  final user transcript with the wake word ("Overseer" and
  nothing else; "I'm back" does not end a hold, originator 2026-12-24), a
  tap on the hold strip, or a resume() call made after such a line
  restores volume, calls hold(false), opens the gate and resumes the music. Session
  end clears it; never restored on reconnect. The mic to the provider
  stays on during a hold, so held speech is transcribed, logged and
  remembered; HOLD_TOOLS are the only tools that run while held. A final
  user line that is only a hold request (isHoldLine: "hold", "old" as
  Gemini transcribes it, "hold on a second", "be quiet") starts the hold on
  the page and mutes at once, whatever the model does. Also: isHoldLine,
  Gemini old transcript, hold word,
  keep listening during hold, held speech, HOLD_TOOLS, OverseerHold class,
  isResumeLine, HOLD_GATE, MUTE_AFTER_MS, talking to the dog, be quiet
  while I talk, mute the Overseer, hold and resume, side conversation.
rationale: >
  The 2026-12-16 dog session showed the queue speaking a reflect result
  over the originator after they had asked for quiet: a prompt rule alone
  cannot stop a result injection or a misjudged reply. The hold makes the
  request a page state.
applies: >
  changing hold or resume behavior, adding resume words, debugging the
  Overseer talking during a hold, building the H3 hold indicator,
  touching voice-session.js page tools or release gates
seeded_questions:
  - "How does the /voice Overseer hold work?"
  - "Why did the Overseer talk while I was talking to the dog?"
  - "What are the Overseer resume words?"
  - "voice hold resume mute_output release gate"
depends_on: ["design.voice-overseer-hold~2597f9c4", "design.voice-turn-queue~dda47cfd"]
@scry.entry.end */
/* @scry.bind code.voice-hold-js~b9968598 design.voice-overseer-hold~2597f9c4#H2 */
/**
 * voice-hold.js — the Overseer hold (design.voice-overseer-hold, unit H2)
 *
 * "Hold on, I'm ordering food." The Overseer calls hold(reason); it says
 * "Holding."; then the page mutes Overseer audio until the originator
 * comes back. While held:
 *   - Overseer audio is muted (the connection's mute_output(true)). The mute
 *     starts on the first user transcript after the call or MUTE_AFTER_MS
 *     after it, whichever comes first, so "Holding." itself is heard.
 *     Anything the LLM still says shows as a transcript row only.
 *   - The turn queue's 'overseer-hold' release gate is closed: a reflect
 *     result that finishes mid-hold waits in the queue.
 *   - Named music that was playing is paused (decision Q4 `q`) and
 *     resumed on resume. Music the originator paused stays paused.
 *
 * Resume: a final user transcript matching the wake word, only "Overseer"
 * (decision Q1 was `a`, five words; the originator changed it on
 * 2026-12-24 after "I'm back" ended a hold: "The hold should only end
 * on 'Overseer' (or 'Helen'), not on 'I'm back' or 'I'm done'." and
 * then dropped Helen: "it should literally just be only 'Overseer.'"), a tap
 * on the hold strip, or a typed line. The LLM's resume() call is refused
 * unless the originator's latest final line during the hold has a wake
 * word, so the model cannot end a hold on other words. Volume goes back to 1 at once, before the
 * reply to that line starts; the gate opens and the queue releases by
 * its normal rule.
 *
 * End without resume: the conversation ending (mic tap, 600 s cap,
 * disconnect) calls clear(). Nothing is stored, so a reconnect never
 * starts held.
 *
 * The mic stays on (originator, 2026-12-20: "During holds, it should still
 * hear — you should still be listening. You just shouldn't respond."). The
 * provider keeps hearing and transcribing, every held line reaches the
 * voice log and the Overseer's memory, and it does not reply: output is
 * muted, the adapter's hold note asks for skip_turn, and the page refuses
 * every tool call but hold, resume and skip_turn (HOLD_TOOLS).
 *
 * No automatic hold (decision Q2 `f`): only the hold tool starts one.
 */

export const HOLD_GATE = 'overseer-hold';
export const MUTE_AFTER_MS = 3000;
export const HOLDING_SAID = 'Holding.';
/**
 * Weblab voice-hold T1: the Overseer starts a hold on its own when the
 * originator turns to someone else. Sent once as call background; it
 * overrides the prompt's "only when asked".
 */
export const HOLD_AUTO_NOTE =
  'HOLD RULE UPDATE: Call hold(reason) on your own, without being asked, ' +
  'when the originator says or clearly implies they are talking to ' +
  'someone else: "hang on", "one sec", "I\'m on another call", "talking ' +
  'to my wife", talking to a pet, ordering food, a person speaking to ' +
  'them in the room. Say only "Holding." Do NOT call it when they quote ' +
  'or mention someone else while still talking to you ("my wife said...", ' +
  '"tell the dog worker..."), when you are unsure, or mid-request. If you ' +
  'start a hold and they were talking to you, they will say "Overseer" ' +
  'and you resume.';

/**
 * The page tools that still run during a hold. Any other tool call from
 * the Overseer is answered "held" and not run: held speech is not a
 * request (originator, 2026-12-20).
 */
export const HOLD_TOOLS = new Set(['hold', 'resume', 'skip_turn']);

// How the agent is kept from taking turns is the adapter's business
// (the connection's hold(bool), voice-adapter.js). On ElevenLabs it is
// a note that asks for skip_turn; the words are in elevenlabs-adapter.js.

// Q1 `a`, changed 2026-12-24: only the wake words. Matched on whole
// words in a final user transcript, any case, ignoring punctuation.
const _RESUME_RES = [
  /\boverseers?\b/,
  /\bover ?seer\b/,
  /\bover ?see her\b/,
  /\boversee her\b/,
  /\bover ?see (?:her|er)\b/,
  /\bover ?sears?\b/,
  /\bover ?(?:cer|ceer|cere)\b/,
];

/** Lowercase, curly quotes to straight, punctuation other than ' to spaces. */
function _norm(text) {
  return String(text || '')
    .toLowerCase()
    .replace(/[‘’]/g, "'")
    .replace(/[^a-z0-9' ]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

/** True if a user line is one of the resume words. */
export function isResumeLine(text) {
  const t = _norm(text);
  return _RESUME_RES.some(re => re.test(t));
}

// A line that is only a request to hold: "hold", "hold on", "hold on a
// second", "be quiet". Gemini Live's speech-to-text hears a lone "hold"
// as "old" (2026-12-21, three times in one call) and its model answered
// "Got it" without calling hold, so the page starts the hold itself.
// Whole line only: a sentence that has the word in it ("how old is
// that ask", "hold on, I'm ordering food") is left to the Overseer.
const _FILLER = '(?:(?:ok|okay|please|just|uh|um|hey|yeah)\\s+)*';
const _HOLD_RES = [
  new RegExp('^' + _FILLER + '(?:hold|old)(?:\\s+(?:on|up|it))*'
    + '(?:\\s+a\\s+(?:sec|second|moment|minute|min))?(?:\\s+please)?$'),
  new RegExp('^' + _FILLER + '(?:be quiet|quiet|be silent|hush|shush)'
    + '(?:\\s+please)?$'),
];

/** True if a user line is only a request to hold ("hold", "old"). */
export function isHoldLine(text) {
  const t = _norm(text);
  if (!t || t.split(' ').length > 6) return false;
  return _HOLD_RES.some(re => re.test(t));
}

export class OverseerHold {
  /**
   * @param {object} o
   * @param {() => object|null} o.getSession  the live connection
   *   (voice-adapter.js): its hold() and mute_output() are called
   * @param {(name: string, pred: () => boolean) => void} o.addGate
   * @param {(name: string) => void} o.removeGate
   * @param {() => boolean} [o.pauseMusic]   true if it paused music
   * @param {() => Promise<boolean>|boolean} [o.resumeMusic]
   * @param {(kind: string, data?: object) => void} [o.log]
   */
  constructor({ getSession, addGate, removeGate,
                pauseMusic = () => false, resumeMusic = () => false,
                log = () => {}, muteOutput = null, onBack = () => {},
                onChange = () => {} }) {
    this._getSession = getSession;
    /** Optional: set the audio mute through the engine, which combines
     *  it with the originator's Mute sound. Else session.mute_output. */
    this._muteOutputFn = muteOutput;
    /** Called when a hold ends with no words for the Overseer to answer
     *  (a tap on the indicator). */
    this._onBack = onBack;
    this._onChange = onChange;
    this._reason = '';
    this._addGate = addGate;
    this._removeGate = removeGate;
    this._pauseMusic = pauseMusic;
    this._resumeMusic = resumeMusic;
    this._log = log;
    this._held = false;
    this._muted = false;
    this._muteTimer = null;
    this._musicPaused = false;
    this._since = 0;
    /** The originator's latest final line while held (resume() check). */
    this._lastLine = '';
  }

  isHeld() { return this._held; }
  isMuted() { return this._muted; }
  reason() { return this._reason; }

  /**
   * hold(reason) page tool. From a spoken hold line (isHoldLine) the page
   * starts it itself with muteNow: the line is the whole request, there
   * is no "Holding." to wait for, and what the model says to it is not
   * heard.
   */
  start({ reason = '' } = {}, { muteNow = false } = {}) {
    if (this._held) return { status: 'already_holding', said: HOLDING_SAID };
    this._held = true;
    this._reason = String(reason || '');
    this._since = Date.now();
    this._lastLine = '';
    this._addGate(HOLD_GATE, () => !this._held);
    this._musicPaused = !!this._pauseMusic();
    this._tellHold(true);
    this._muteTimer = setTimeout(() => this._mute('timer'), MUTE_AFTER_MS);
    this._log('hold_start', { reason: String(reason || ''),
                              music_paused: this._musicPaused });
    if (muteNow) this._mute('phrase');
    this._onChange();
    return { status: 'holding', said: HOLDING_SAID };
  }

  /**
   * A final user transcript (not an injected result). Mutes if the
   * mute has not started; resumes on a resume word.
   * @returns {boolean} true if this line resumed the hold
   */
  onUserTranscript(text) {
    if (!this._held) return false;
    this._lastLine = String(text || '');
    if (isResumeLine(text)) {
      this._resume('word', text);
      return true;
    }
    this._mute('transcript');
    return false;
  }

  /**
   * The originator typed a line. A typed line is always meant for the
   * Overseer, so it ends a hold (it never starts the mute).
   * @returns {boolean} true if this line ended the hold
   */
  onTyped(text) {
    if (!this._held) return false;
    this._resume('typed', text);
    return true;
  }

  /**
   * resume() page tool. The model may end a hold only right after the
   * originator said a wake word; on any other words it is refused.
   */
  resumeTool() {
    if (!this._held) return { status: 'not_holding' };
    if (!isResumeLine(this._lastLine)) {
      this._log('hold_resume_refused', { text: this._lastLine || null });
      return { status: 'refused', note: 'The originator has you on hold. ' +
        'Only "Overseer" ends it. Do nothing and say nothing.' };
    }
    this._resume('tool');
    return { status: 'resumed' };
  }

  /** The conversation ended: drop the hold. Music stays as it is. */
  clear(why = 'session_end') {
    if (!this._held) return;
    this._log('hold_clear', { why, held_ms: Date.now() - this._since });
    this._reset();
    this._onChange();
  }

  /** Tap to wake (the hold indicator). Ends a hold by hand. */
  wake() {
    if (!this._held) return false;
    this._resume('tap');
    return true;
  }

  _resume(via, text) {
    const session = this._getSession();
    // Volume first, so the reply is heard from its first word.
    if (session && this._muted) this._muteOutput(session, false);
    const resumeMusic = this._musicPaused;
    this._log('hold_resume', { via, text: text || null,
                               held_ms: Date.now() - this._since });
    this._tellHold(false);
    // Opens the gate; the queue then releases by its normal rule.
    this._reset();
    if (resumeMusic) {
      try {
        Promise.resolve(this._resumeMusic()).catch(() => {});
      } catch (_) { /* music never breaks the hold */ }
    }
    // A wake with no words the Overseer heard: it says it is back.
    if (via === 'tap') {
      try { this._onBack(via); } catch (_) { /* ignore */ }
    }
    this._onChange();
  }

  _reset() {
    if (this._muteTimer) clearTimeout(this._muteTimer);
    this._muteTimer = null;
    this._held = false;
    this._muted = false;
    this._musicPaused = false;
    this._reason = '';
    this._lastLine = '';
    this._removeGate(HOLD_GATE);
  }

  _mute(via) {
    if (!this._held || this._muted) return;
    if (this._muteTimer) clearTimeout(this._muteTimer);
    this._muteTimer = null;
    const session = this._getSession();
    if (!session) return;
    this._muteOutput(session, true);
    this._muted = true;
    this._log('hold_mute', { via });
    this._onChange();
  }

  _muteOutput(session, muted) {
    try {
      if (this._muteOutputFn) this._muteOutputFn(muted);
      else session.mute_output(muted);
    } catch (err) {
      console.warn('[voice] hold mute_output failed', err);
    }
  }

  /** Tell the provider the agent must not, or may again, take turns. */
  _tellHold(on) {
    const session = this._getSession();
    if (!session) return;
    try { session.hold(on); } catch (_) { /* ignore */ }
  }
}
