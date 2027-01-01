/* @scry.entry
id: code.voice-reflect-feed~e68199a5
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:reflect-chat", "reflect-chat", "topic:overseer", "overseer", "topic:weblab", "weblab", "scope:dashboard", "dashboard", "kind:code", "code"]
summary: >
  The page side of letting the Overseer see the Reflect chat on a call (weblab voice-reflect-to-overseer, arm
  T1). createReflectFeed(deps) gives the Overseer's model, as a background context note that starts no turn
  (send_context: ElevenLabs sendContextualUpdate, Gemini Live input mode "silent"), each Reflect chat exchange
  when it ends: the originator's line and Reflect's reply text without its SPOKEN: line. A reply is cut at
  REPLY_CAP characters (4,000, about 1,000 tokens) with a note that it was cut; a call's notes together
  stop at CALL_CAP (16,000), after which a reply keeps only its first 300 characters. At a call's start
  catchup() sends one note with the exchanges the Overseer has not seen yet (the server lists them: finished
  in the last six hours, at most five), each cut at CATCHUP_REPLY_CAP (1,500). Every note starts with
  [REFLECT CHAT] and says it is for reference only. After a note goes out the turn ids are posted to
  /voice/reflect/feed-seen. Under arm T2 the same finished exchange is not a background note but a queued
  turn (queue(item), source 'reflect'): the turn queue sends it at the next pause as a [REFLECT REPLY]
  message, like a track update, saying whether Reflect's own spoken line already played (so the Overseer
  adds nothing or one line) or not (so it relays the reply). Lines that joined one Reflect answer share a
  reply and make one item. sent(item) posts the turn ids to feed-seen once the queue has sent it. Under C
  and off nothing is sent. A line with no answer yet reaches the Overseer too (T1 and T2): typed(turn)
  sends one background note with the typed time and "sent to reflect, not answered yet", and catchup()
  lists such lines the same way; their answer is later marked as the same line. Also: Overseer sees Reflect chat, background
  context update, silent context, reflect exchange note, cut reply, 1,000 token cap, catch-up note,
  feed-seen, feed-pending, voice-reflect-to-overseer.
rationale: >
  The Overseer's model got only a note that a line went to Reflect, so on a call it could not say what
  Reflect had answered. The note format, the caps and the once-per-turn rule are kept here, out of the
  3,000-line engine, so a node test can check each without a call.
applies: >
  changing what the Overseer is told about Reflect chat, changing a cap, changing the catch-up note,
  debugging an Overseer that cannot say what Reflect answered
seeded_questions:
  - "What does the Overseer receive when Reflect answers?"
  - "How long may a Reflect reply be in the Overseer's context?"
  - "Does the Overseer see Reflect replies from before the call?"
  - "REFLECT CHAT note format"
@scry.entry.end */
// The Overseer sees the Reflect chat (page side). See reflect_feed.py.

/** Longest a Reflect reply is in one note, in characters (about 1,000 tokens at 4 characters a token). */
export const REPLY_CAP = 4000;
/** Longest a reply is in the catch-up note at a call's start (up to five of them go in one note). */
export const CATCHUP_REPLY_CAP = 1500;
/** The notes of one call together: once spent, a reply keeps only MIN_REPLY characters. */
export const CALL_CAP = 16000;
export const MIN_REPLY = 300;

/** Characters of a reply in a queued [REFLECT REPLY] message (the Overseer says it in a sentence or two). */
export const QUEUED_REPLY_CAP = 1500;

const LEAD = '[REFLECT CHAT] For reference only: do not answer, read out or react to this. ' +
  'Say something about it only if the originator asks.';

/** A reply without its trailing SPOKEN: line (the page shows and reads that line apart from the text). */
export function stripSpoken(reply) {
  const text = String(reply == null ? '' : reply);
  const m = /(?:^|\n)\s*SPOKEN:[\s\S]*$/.exec(text);
  return (m ? text.slice(0, m.index) : text).trim();
}

/** `text` cut to `cap` characters, with a note that says how much is shown. */
export function cut(text, cap) {
  if (text.length <= cap) return text;
  return text.slice(0, cap).trimEnd() + '\n[Reply cut: the first ' + cap.toLocaleString('en-US') +
    ' of ' + text.length.toLocaleString('en-US') + ' characters are shown.]';
}

/** One exchange as text: the originator's line, then Reflect's reply, or why there is none. */
export function exchangeText(t, cap) {
  const said = String(t.text == null ? '' : t.text).trim();
  let reply;
  if (t.status === 'error') {
    reply = 'reflect did not answer: ' + (t.error || 'an error ended the turn') + '.';
  } else {
    const body = stripSpoken(t.reply);
    reply = body ? 'reflect replied: ' + cut(body, cap) : 'reflect wrote no reply to this line.';
  }
  return 'The originator said to reflect: ' + said + '\n' + reply;
}

/** What a note says of a line reflect has not answered. */
export const WAITING_TEXT = 'sent to reflect, not answered yet';
/** Said with an answer to a line the Overseer was already told was waiting. */
export const SAME_LINE = 'This answers the line you were told was waiting: the same line, not a new one.';

/** A turn's time as "2026-12-25 19:54 UTC"; '' when it has none. */
function stamp(at) {
  return at ? String(at).slice(0, 16).replace('T', ' ') + ' UTC' : '';
}

/** One line that is waiting for its answer, as text: the line, then that reflect has not answered. */
export function waitingText(t) {
  let said = String(t.text == null ? '' : t.text).trim();
  if (said.length > CATCHUP_REPLY_CAP) said = said.slice(0, CATCHUP_REPLY_CAP).trimEnd() + ' [line cut]';
  return 'The originator said to reflect: ' + said + '\n' + WAITING_TEXT + ': reflect is still working on it.';
}

/** One queued reflect reply (arm T2) as the text after the [REFLECT REPLY]: prefix. */
export function replyText(said, body, error, spoken, waited) {
  const lines = said.map(l => '"' + l + '"');
  const head = 'The originator sent reflect ' + (lines.length === 1 ? 'this line: ' + lines[0] :
    'these lines, which reflect answered together: ' + lines.join(' and ')) + '.';
  const answer = error ? 'reflect did not answer: ' + error + '.' :
    (body ? 'reflect replied: ' + cut(body, QUEUED_REPLY_CAP) : 'reflect wrote no reply to ' +
      (lines.length === 1 ? 'this line' : 'these lines') + '.');
  const how = spoken
    ? 'reflect\'s own spoken line already played aloud on this call, so the originator has heard it. ' +
      'Say nothing, or at most one short line about what is new in it (for example which track has the ' +
      'work now). Never repeat the reply.'
    : 'reflect\'s spoken line did not play on this call, so the originator has not heard this. Tell them ' +
      'what reflect answered, briefly, in your own words, as you would an ask update.';
  return head + (waited ? ' ' + SAME_LINE : '') + '\n' + answer + '\n' + how;
}

/**
 * @param {{
 *   mode: () => string,                          // the call's arm: 'T1' sends a background note, 'T2' queues a turn, anything else sends nothing
 *   live?: () => boolean,                        // a call is up (T2 queues only then)
 *   queue?: (item: object) => void,              // T2: a turn for the Overseer, through the page's turn queue
 *   defer?: (fn: () => void) => void,            // runs fn after the turns that finished together (default: a microtask)
 *   send: (text: string) => boolean,             // a background note to the Overseer; false when no call is up
 *   seen: (ids: string[]) => void,               // tell the server these turns were given to the Overseer
 *   pending: () => Promise<object[]>,            // the server's earlier exchanges the Overseer has not seen
 *   log?: (rec: object) => void,
 * }} deps
 */
export function createReflectFeed(deps) {
  const told = new Set();   // turn ids sent on this call
  const waited = new Set();    // turn ids this call was told are waiting for an answer
  let used = 0;             // characters of reflect text sent on this call

  const arm = () => deps.mode();
  const on = () => arm() === 'T1' || arm() === 'T2';
  const defer = deps.defer || ((fn) => Promise.resolve().then(fn));
  const replies = new Set();   // reply keys already queued or sent on this call: a joined line repeats one
  let batch = [];              // T2: turns that finished together, waiting for defer
  const log = (rec) => { try { if (deps.log) deps.log(rec); } catch (_) { /* ignore */ } };

  /** T2: the turns that finished together become one queued item per distinct reply. */
  function flush() {
    const turns = batch;
    batch = [];
    const groups = new Map();   // reply key -> {said, ids, body, error, spoken}
    for (const { t, spoken } of turns) {
      const body = t.status === 'error' ? '' : stripSpoken(t.reply);
      const error = t.status === 'error' ? (t.error || 'an error ended the turn') : '';
      // Lines that joined one answer carry that answer's reply; a line with no reply is its own.
      const key = error ? 'error:' + error + ':' + t.id : (body ? 'reply:' + body : 'turn:' + t.id);
      if (replies.has(key)) {   // told already on this call: only the server's record is missing
        try { deps.seen([t.id]); } catch (_) { /* ignore */ }
        continue;
      }
      let g = groups.get(key);
      if (!g) { g = { said: [], ids: [], body, error, spoken, waited: false }; groups.set(key, g); }
      g.waited = g.waited || waited.has(t.id);
      g.said.push(String(t.text == null ? '' : t.text).trim());
      g.ids.push(t.id);
      g.spoken = g.spoken && spoken;
    }
    for (const [key, g] of groups) {
      replies.add(key);
      const text = replyText(g.said, g.body, g.error, g.spoken, g.waited);
      const item = { source: 'reflect', turnIds: g.ids, spoken: g.spoken, text };
      used += text.length;
      try { deps.queue(item); } catch (_) { continue; }
      log({ event: 'queued', turns: g.ids, chars: text.length, spoken: g.spoken });
    }
  }

  return {
    /**
     * A line typed to reflect has no answer yet: a background note, once, so the Overseer can say the
     * originator asked it and reflect is still working on it. A spoken line is in the call already.
     */
    typed(t) {
      if (!on() || !t || told.has(t.id) || waited.has(t.id) || t.via === 'voice') return false;
      if (t.status !== 'waiting' && t.status !== 'running') return false;
      const when = stamp(t.at);
      const note = LEAD + (when ? '\nTyped ' + when + '.' : '') + '\n' + waitingText(t);
      let ok = false;
      try { ok = !!deps.send(note); } catch (_) { ok = false; }
      if (!ok) return false;   // no call: the next call's catch-up lists it
      waited.add(t.id);
      used += note.length;
      log({ event: 'waiting', turn: t.id, chars: note.length });
      return true;
    },

    /**
     * A Reflect chat turn ended (done or failed). Sends it once; false when nothing was sent.
     * `info.spoken` is true when Reflect's own spoken line plays on this call for this turn (arm T2 only).
     */
    finished(t, info) {
      if (!on() || !t || told.has(t.id)) return false;
      if (t.status !== 'done' && t.status !== 'error') return false;
      if (arm() === 'T2' && deps.queue) {
        // No call up: the next call's catch-up gives it, since the server has not been told it was seen.
        if (deps.live && !deps.live()) return false;
        told.add(t.id);
        batch.push({ t, spoken: !!(info && info.spoken) });
        if (batch.length === 1) defer(() => flush());
        return true;
      }
      const cap = Math.max(MIN_REPLY, Math.min(REPLY_CAP, CALL_CAP - used));
      const body = (waited.has(t.id) ? SAME_LINE + '\n' : '') + exchangeText(t, cap);
      let ok = false;
      try { ok = !!deps.send(LEAD + '\n' + body); } catch (_) { ok = false; }
      // No call yet: the next call's catch-up gives it, since the server has not been told it was seen.
      if (!ok) return false;
      told.add(t.id);
      used += body.length;
      try { deps.seen([t.id]); } catch (_) { /* ignore */ }
      log({ event: 'sent', turn: t.id, chars: body.length, cap, cut: body.includes('[Reply cut') });
      return true;
    },

    /** At a call's start: one note with the earlier exchanges the Overseer has not seen. */
    async catchup() {
      if (!on()) return false;
      let turns = [];
      try { turns = await deps.pending(); } catch (_) { turns = []; }
      turns = (Array.isArray(turns) ? turns : [])
        .filter(t => t && !told.has(t.id) && !waited.has(t.id));
      if (!turns.length) return false;
      const waiting = turns.filter(t => t.status === 'waiting');
      const ended = turns.filter(t => t.status !== 'waiting');
      const parts = turns.map((t, i) => (i + 1) + '. ' + (t.at ? '(' + stamp(t.at) + ') ' : '') +
        (t.status === 'waiting' ? waitingText(t) : exchangeText(t, CATCHUP_REPLY_CAP)));
      const note = '[REFLECT CHAT, from before this call] For reference only: do not answer, read out or ' +
        'react to this. Say something about it only if the originator asks. Exchanges you have not seen, ' +
        'oldest first.\n' + parts.join('\n\n');
      let ok = false;
      try { ok = !!deps.send(note); } catch (_) { ok = false; }
      if (!ok) return false;
      // A waiting line is not "given": its answer still comes, and the server keeps it unseen.
      for (const t of ended) told.add(t.id);
      for (const t of waiting) waited.add(t.id);
      used += note.length;
      if (ended.length) { try { deps.seen(ended.map(t => t.id)); } catch (_) { /* ignore */ } }
      log({ event: 'catchup', turns: turns.length, waiting: waiting.length, chars: note.length });
      return true;
    },

    /** The turn queue sent a queued reply (arm T2): the server learns the turns were given. */
    sent(item) {
      if (!item || !Array.isArray(item.turnIds)) return;
      try { deps.seen(item.turnIds); } catch (_) { /* ignore */ }
      log({ event: 'queued_sent', turns: item.turnIds, spoken: !!item.spoken });
    },

    /** A new call starts: nothing has been sent on it yet. */
    reset() { told.clear(); waited.clear(); replies.clear(); batch = []; used = 0; },

    /** For tests: characters of Reflect text sent on this call. */
    used() { return used; },
  };
}
