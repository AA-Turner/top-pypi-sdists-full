/* @scry.entry
id: code.voice-reflect-chat-client~d2fbd4f8
kind: code
status: active
weight: 0.8
tags: ["topic:voice", "voice", "topic:reflect-chat", "reflect-chat", "topic:overseer", "overseer", "scope:dashboard", "dashboard", "typed"]
summary: >
  The page side of @reflect in the Overseer chat. parseTarget(text, to) says where a typed line goes:
  a line with "@reflect" anywhere in it (not inside an email address, URL or code) goes to Reflect for
  that one message, and any other line goes where the To chip points ("overseer" or "reflect"). createReflectChat() sends a Reflect line to
  POST /voice/reflect/send. A typed line is drawn at once, marked sending, then "still sending" after
  2 s; the mark goes when the server takes it, and a send that fails or gets no reply in 30 s marks the
  row not sent, with Retry (same id, so the server queues it once). The reply's row, labelled Reflect,
  goes under its line, and the module follows the
  turn by polling GET /voice/reflect/chat while a turn waits or runs, replacing that row in place as
  text and tool steps arrive. restore() draws the earlier turns after a reload. The engine
  (voice-session.js) gives it the row functions; it holds no state of the chip. Also: @reflect parse,
  To chip, reflectchat row, Reflect label, tool steps collapsed, poll /voice/reflect/chat, waiting
  turn, /clear, Started fresh from the page note, one message only, typed only, optimistic send,
  sending mark, still sending, not sent, Retry, send wait time, reflect_send log.
rationale: >
  The Overseer chat's rows live in the engine; this module keeps the Reflect chat's rules (parse,
  queueing display, polling, restore) out of the 3,000-line engine file and testable without it.
applies: >
  changing how @reflect lines are parsed, changing how a Reflect reply is drawn or followed, changing
  the chip's meaning, debugging a Reflect row that does not update
seeded_questions:
  - "How does the page decide a typed line goes to Reflect?"
  - "Where is the @reflect parse?"
  - "How does the Reflect reply stream into the chat?"
@scry.entry.end */
// @reflect in the Overseer chat (client side). See reflect_chat.py.

/** The role of a Reflect reply row; the view labels it "Reflect". */
export const REFLECT_ROLE = 'reflectchat';

const POLL_MS = 800;
const MAX_FAILS = 6;
/** A send with no reply after this long says it is still sending. */
const SLOW_MS = 2000;
/** A send with no reply after this long is given up: the line says so and offers Retry. */
const SEND_TIMEOUT_MS = 30000;
/** A turn another pane typed may not be in the chat yet; look this many times. */
const FOLLOW_TRIES = 4;
const AT = /^@reflect\b[\s,:]*/i;
// Code blocks (an open fence runs to the end), code spans (a lone backtick
// is only a backtick) and URLs, with or without a scheme.
const NOT_PROSE = [
  /(```|~~~)[\s\S]*?(?:\1|$)/g,
  /(?<!`)(`+)(?!`)[\s\S]*?(?<!`)\1(?!`)/g,
  /(?:\b[a-z][a-z0-9+.-]*:\/\/|\bwww\.)\S+/gi,
  /(?<!\S)[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}[\/?#]\S*/gi,
];
// The tag as a whole word: not "x@reflect.ai", "@reflect-worker" or "@reflect/ui".
const MENTION = /(?<=^|[\s([{<"'“‘,;:!?.*~—–])@reflect(?![\p{L}\p{N}_@\/-]|\.[\p{L}\p{N}])/iu;

/** True when the prose of `text` holds the tag "@reflect". */
function mentionsReflect(text) {
  return MENTION.test(NOT_PROSE.reduce((rest, re) => rest.replace(re, ' '), text));
}

/**
 * Where a typed line goes. `to` is the chip ("overseer" or "reflect").
 * A line with "@reflect" in it is Reflect's for that one line, whatever
 * the chip says; the chip is not changed. Otherwise the chip decides.
 * `text` is the line to send: a leading "@reflect" (then a space, comma
 * or colon) is cut off, and a line tagged elsewhere is kept as typed.
 * @param {string} text
 * @param {string} to
 * @returns {{target: 'overseer'|'reflect', text: string, once: boolean}}
 */
export function parseTarget(text, to) {
  const words = String(text == null ? '' : text).trim();
  const m = AT.exec(words);
  if (m && (m[0].length > '@reflect'.length || m[0].length === words.length)) {
    return { target: 'reflect', text: words.slice(m[0].length).trim(), once: true };
  }
  if (mentionsReflect(words)) return { target: 'reflect', text: words, once: true };
  if (to === 'reflect') return { target: 'reflect', text: words, once: false };
  return { target: 'overseer', text: words, once: false };
}

/**
 * @param {{
 *   addRow: (entry: object) => number,
 *   addAfter?: (seq: number, entry: object) => number,   // put a row under another one
 *   report?: (info: {turn: string, wait_ms: number, ok: boolean, why: string}) => void,  // how long a send took here
 *   replaceRow: (seq: number, entry: object) => boolean,
 *   addRestored: (entries: object[]) => number[],
 *   restoredTurns?: () => Set<string>,   // turn ids of the typed lines the display record restored
 *   pageId?: string,                      // this page's id, sent as `page` so the live mirror skips its own rows
 *   fetchFn?: typeof fetch,
 *   wait?: (fn: () => void, ms: number) => unknown,
 *   problem?: (text: string) => void,
 *   speak?: (turn: object, arm: string) => void,
 *   chime?: (turn: object) => void,
 *   live?: () => boolean,
 *   accepted?: (turn: object) => void,        // a line has no answer yet (sent here, or followed), for the feed
 *   finished?: (turn: object, info: {spoken: boolean}) => void,   // a turn ended (done or failed), once, for the Overseer's feed
 * }} deps
 */
export function createReflectChat(deps) {
  const fetchFn = deps.fetchFn || ((...a) => fetch(...a));
  const wait = deps.wait || ((fn, ms) => setTimeout(fn, ms));
  /** turn id -> {reply: seq, key: string, spoke: boolean, voice: string, turn: object} */
  const drawn = new Map();
  const pending = new Set();     // typed lines drawn and not yet taken by the server
  const unsent = new Map();      // row seq -> a typed line that was not sent, for Retry
  const following = new Set();   // turn ids being looked up by follow()
  let timer = null;
  let speech = null;   // the server's {arm, replies, chime} for this user, from GET /voice/reflect/chat
  let fails = 0;
  let stopped = false;

  const replyEntry = (t, seq, restored) => {
    // A line that shares the answer of an earlier line (t.group) shows only "Joined the answer ...":
    // the answer and its steps are drawn once, under the line that started the turn.
    const shared = t.join === 'joined' && !!t.group;
    const entry = {
      seq, kind: 'row', role: REFLECT_ROLE, text: shared ? '' : (t.reply || ''), status: t.status,
      steps: !shared && Array.isArray(t.steps) ? t.steps.map(s => ({ name: s.name || '', summary: s.summary || '' })) : [],
      turn: t.id, at: t.at || new Date().toISOString(),
    };
    if (t.error) entry.error = String(t.error);
    if (t.can_convert) entry.canConvert = true;
    if (t.moved_ask) entry.movedAsk = String(t.moved_ask);   // Convert to ask
    if (t.join === 'joined' || t.join === 'queued') entry.join = t.join;
    // The turn whose answer a joined line shares: what "See the answer" scrolls to.
    if (shared) entry.group = t.group;
    if (restored) entry.restored = true;
    const had = drawn.get(t.id);
    // Reflect's voice: 'speaking' while its line plays, 'unavailable' when it could not be made.
    if (had && had.voice === 'speaking') entry.speaking = true;
    if (had && had.voice === 'unavailable') entry.voiceNote = true;
    return entry;
  };
  const youEntry = (t, restored, via) => {
    const entry = { kind: 'row', role: 'you', text: t.text || '', at: t.at || new Date().toISOString(), typed: true, to: 'reflect' };
    // A line said on a call is not typed.
    // The transcript shows "@reflect" and the line, display only (the
    // text sent is the line alone).
    if ((via || t.via) === 'voice') { delete entry.typed; entry.text = '@reflect ' + entry.text; }
    if (restored) entry.restored = true;
    return entry;
  };
  /** The row of a typed line this page is sending; `send` is 'sending', 'slow', 'failed' or ''. */
  const mine = (item, send) => {
    const entry = youEntry({ text: item.line, at: item.at }, false);
    if (send) entry.send = send;
    entry.to = 'reflect';
    return entry;
  };
  const newId = () => Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10);
  const keyOf = (t, voice) => [t.status, (t.reply || '').length, (t.steps || []).length, t.error || '', t.join || '', t.group || '', voice || '', t.moved_ask || '', t.can_convert ? 'c' : ''].join('|');
  const active = (t) => t.status === 'waiting' || t.status === 'running';

  /** Draw or update one turn; true while it is not finished. */
  function apply(t, restored, opts) {
    // The rows of a new turn go under `opts.after` (the line's own row), else at the end.
    let after = opts && opts.after;
    const put = (entry) => {
      if (typeof after !== 'number' || !deps.addAfter) return deps.addRow(entry);
      after = deps.addAfter(after, entry);
      return after;
    };
    const had = drawn.get(t.id);
    if (!had) {
      if (restored) return active(t); // restored rows go in together, see restore()
      // A spoken line's row is already on the page (drawYou false).
      if (!opts || opts.drawYou !== false) deps.addRow(youEntry(t, false, opts && opts.via));
      // A session that restarted from the page says so, once, before its reply.
      if (t.note) put({ kind: 'row', role: REFLECT_ROLE, text: t.note, status: 'note', steps: [], at: t.at || new Date().toISOString() });
      const seq = put(replyEntry(t, 0, false));
      drawn.set(t.id, { reply: seq, key: keyOf(t), voice: '', spoke: false, turn: t });
    } else if (had.key !== keyOf(t, had.voice)) {
      deps.replaceRow(had.reply, replyEntry(t, had.reply, false));
      had.key = keyOf(t, had.voice);
    }
    const now = drawn.get(t.id);
    if (now) now.turn = t;
    // A turn that ends is told once to the Overseer's feed (voice-reflect-feed.js), with whether
    // Reflect's own spoken line plays on this call (the T2 message to the Overseer says so).
    if (now && !now.told && !active(t) && deps.finished) {
      now.told = true;
      try { deps.finished(t, { spoken: !restored && readsAloud(t) }); } catch (_) { /* ignore */ }
    }
    // A turn moved to an ask has no answer to read out or chime for.
    if (now && !restored && !now.spoke && !t.moved_ask && t.status === 'done' && speech) {
      now.spoke = true;
      landed(t);
    }
    return active(t);
  }

  /**
   * A finished answer, once. A line spoken on a call (via "voice") is read aloud when the user's arm
   * and switch say so: T1 its SPOKEN: line, T2 the whole answer rewritten for listening. Otherwise,
   * when the server's policy asks for it (T1 or T2 with the replies switch off), the short chime says
   * the answer landed. Arm C and users outside the weblab get neither.
   */
  function readsAloud(t) {
    if (!speech) return false;
    const arm = speech.arm;
    return !!(speech.replies && t.via === 'voice'
      && ((arm === 'T1' && t.spoken) || (arm === 'T2' && t.reply)));
  }

  function landed(t) {
    const arm = speech.arm;
    const reads = readsAloud(t);
    if (reads && deps.speak) { deps.speak(t, arm); return; }
    if (speech.chime && deps.chime && (!deps.live || deps.live())) deps.chime(t);
  }

  /** Tell the Overseer's feed a line is waiting for its answer. */
  function accepted(t) {
    if (!deps.accepted) return;
    try { deps.accepted(t); } catch (_) { /* ignore */ }
  }

  function schedule() {
    if (timer !== null || stopped) return;
    timer = wait(() => { timer = null; poll().catch(() => {}); }, POLL_MS);
  }

  async function poll() {
    let data = null;
    try {
      const r = await fetchFn('/voice/reflect/chat');
      data = r && r.ok ? await r.json() : null;
    } catch (_) { data = null; }
    if (!data || !Array.isArray(data.turns)) {
      fails += 1;
      if (fails >= MAX_FAILS) {
        if (deps.problem) deps.problem('Lost contact with the dashboard while reflect was answering. Reload the page to see the rest.');
        return;
      }
      schedule();
      return;
    }
    fails = 0;
    if (data.speech && typeof data.speech === 'object') speech = data.speech;
    let more = false;
    for (const t of data.turns) {
      if (!drawn.has(t.id)) continue; // only turns this page follows
      if (apply(t, false)) more = true;
    }
    if (more) schedule();
  }

  /** POST one line; `why` says why it was not taken ('' when it was). */
  async function post(item) {
    const { line, opts } = item;
    const abort = typeof AbortController === 'function' ? new AbortController() : null;
    let timedOut = false;
    let giveUp = null;
    let data = null;
    let why = '';
    const started = Date.now();
    try {
      const request = fetchFn('/voice/reflect/send', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.assign({ text: line },
          item.id ? { id: item.id } : {},
          opts && opts.via ? { via: opts.via } : {},
          deps.pageId && !(opts && opts.via) ? { page: deps.pageId } : {})),
        ...(abort ? { signal: abort.signal } : {}),
      }).then(async (r) => {
        let body = null;
        try { body = await r.json(); } catch (_) { body = null; }
        return { r, body };
      });
      const limit = new Promise((_, reject) => {
        giveUp = setTimeout(() => { timedOut = true; if (abort) abort.abort(); reject(new Error('timeout')); },
          SEND_TIMEOUT_MS);
      });
      const { r, body } = await Promise.race([request, limit]);
      data = body;
      if (!r.ok || !data || !data.turn) why = (data && data.error) || ('the server answered ' + r.status);
    } catch (err) {
      why = timedOut ? 'no answer after ' + SEND_TIMEOUT_MS / 1000 + ' seconds' : (err && err.message) || String(err);
    } finally {
      clearTimeout(giveUp);
    }
    if (deps.report) {
      try {
        deps.report({ turn: why ? '' : data.turn.id, wait_ms: Date.now() - started, ok: !why, why });
      } catch (_) { /* a log line never breaks a send */ }
    }
    return { data, why };
  }

  /** Send a typed line whose row is drawn, and keep the row's mark true. */
  async function deliver(item) {
    pending.add(item);
    const slow = setTimeout(() => {
      if (pending.has(item)) deps.replaceRow(item.seq, { ...mine(item, 'slow'), seq: item.seq });
    }, SLOW_MS);
    const { data, why } = await post(item);
    clearTimeout(slow);
    pending.delete(item);
    if (why) {
      unsent.set(item.seq, item);
      deps.replaceRow(item.seq, { ...mine(item, 'failed'), seq: item.seq, sendError: why });
      return;
    }
    deps.replaceRow(item.seq, { ...mine(item, ''), seq: item.seq, turn: data.turn.id });
    took(data.turn, { after: item.seq, drawYou: false });
  }

  /** The server took a line: draw its turn and follow it. */
  function took(turn, opts) {
    stopped = false;
    fails = 0;
    if (apply(turn, false, opts)) {
      if (!(opts && opts.via === 'voice')) accepted(turn);   // a spoken line is in the call already
      schedule();
    }
  }

  return {
    /**
     * Send one line to Reflect. A typed line is drawn at once and the
     * answer is true: its row keeps the words, and says "not sent" with
     * Retry when the send fails. A spoken line (`opts.via` "voice") is
     * false when it was not taken, and a row says why; `opts.drawYou`
     * false means the page drew its row.
     */
    async send(text, opts) {
      const line = String(text || '').trim();
      if (!line) return false;
      // A spoken line is on the page already, or goes back to the call when it is not taken.
      if (opts && opts.via) {
        const { data, why } = await post({ line, opts });
        if (why) {
          if (deps.problem) deps.problem('Your line to reflect was not sent: ' + why + '.');
          return false;
        }
        took(data.turn, opts);
        return true;
      }
      // A typed line is drawn at once. From here its row holds the words, sent or not.
      const item = { line, opts, id: newId(), at: new Date().toISOString(), seq: 0 };
      item.seq = deps.addRow(mine(item, 'sending'));
      await deliver(item);
      return true;
    },

    /** Send a line again that was not sent (its row's Retry). */
    async retry(seq) {
      const item = unsent.get(seq);
      if (!item) return false;
      unsent.delete(seq);
      deps.replaceRow(seq, { ...mine(item, 'sending'), seq });
      await deliver(item);
      return true;
    },

    /**
     * Stop the running turn and continue it in an ask (the row's Convert to ask button).
     * Returns '' when it moved, else the words the row shows.
     */
    async convert(turnId) {
      const abort = typeof AbortController === 'function' ? new AbortController() : null;
      let giveUp = null;
      try {
        const limit = new Promise((_, reject) => {
          giveUp = setTimeout(() => { if (abort) abort.abort(); reject(new Error('no answer after ' + SEND_TIMEOUT_MS / 1000 + ' seconds')); },
            SEND_TIMEOUT_MS);
        });
        const request = fetchFn('/voice/reflect/convert', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ turn: turnId }),
          ...(abort ? { signal: abort.signal } : {}),
        }).then(async (r) => {
          let body = null;
          try { body = await r.json(); } catch (_) { body = null; }
          return { r, body };
        });
        const { r, body } = await Promise.race([request, limit]);
        if (!r.ok || !body || !body.turn) return (body && body.error) || ('the server answered ' + r.status);
        if (drawn.has(body.turn.id) && apply(body.turn, false)) schedule();
        return '';
      } catch (err) {
        return (err && err.message) || String(err);
      } finally {
        clearTimeout(giveUp);
      }
    },

    /** Once per page load: draw the earlier turns, and follow any that is still going. */
    async restore() {
      let data = null;
      try {
        const r = await fetchFn('/voice/reflect/chat');
        data = r && r.ok ? await r.json() : null;
      } catch (_) { data = null; }
      if (!data || !Array.isArray(data.turns) || !data.turns.length) return;
      // A line still being sent has its row already; its turn is drawn when the send answers.
      const sending = new Set([...pending].map(item => item.line));
      const fresh = data.turns.filter(t => !drawn.has(t.id) && !sending.has(t.text));
      // A typed line the display record already restored (its row carries the turn id) is not drawn again.
      const have = deps.restoredTurns ? deps.restoredTurns() : new Set();
      const rows = [];
      const at = [];   // where each turn's reply is in rows
      for (const t of fresh) {
        if (!have.has(t.id)) rows.push(youEntry(t, true));
        at.push(rows.length);
        rows.push(replyEntry(t, 0, true));
      }
      const seqs = deps.addRestored(rows) || [];
      let more = false;
      fresh.forEach((t, i) => {
        const seq = seqs[at[i]];
        if (typeof seq !== 'number') return;
        drawn.set(t.id, { reply: seq, key: keyOf(t), voice: '', spoke: true, turn: t, told: !active(t) });
        if (active(t)) more = true;
      });
      if (more) schedule();
    },

    /**
     * A turn this page did not send (another tab or device typed the line): draw its reply row, with
     * its tool steps and status, and keep it current while it runs. The line's own row is the
     * mirror's. This page never reads the answer aloud or chimes: the page that sent the line does.
     * It does tell the Overseer's feed of a line still running and of its answer, because the call
     * may be on this page and not on the one that sent it (the feed sends nothing with no call).
     * True when the turn is now followed.
     */
    async follow(turnId) {
      const id = String(turnId || '');
      if (!id) return false;
      if (drawn.has(id)) return true;
      if (following.has(id)) return false;
      following.add(id);
      try {
        for (let i = 0; i < FOLLOW_TRIES && !drawn.has(id); i += 1) {
          let data = null;
          try {
            const r = await fetchFn('/voice/reflect/chat');
            data = r && r.ok ? await r.json() : null;
          } catch (_) { data = null; }
          if (data && data.speech && typeof data.speech === 'object') speech = data.speech;
          const t = data && Array.isArray(data.turns) ? data.turns.find(x => x.id === id) : null;
          if (t && !drawn.has(id)) {
            const seq = deps.addRow(replyEntry(t, 0, false));
            drawn.set(id, { reply: seq, key: keyOf(t), voice: '', spoke: true, told: !active(t), turn: t });
            if (active(t)) { accepted(t); schedule(); }
            return true;
          }
          if (t || i === FOLLOW_TRIES - 1) break;
          await new Promise(res => wait(res, POLL_MS));
        }
      } finally {
        following.delete(id);
      }
      return drawn.has(id);
    },

    /** Reflect's voice changed for a turn ('speaking', 'idle' or 'unavailable'): redraw its row. */
    setVoice(turnId, voice) {
      const had = drawn.get(turnId);
      if (!had) return;
      had.voice = voice;
      const cur = had.turn;
      if (cur) {
        deps.replaceRow(had.reply, replyEntry(cur, had.reply, false));
        had.key = keyOf(cur, voice);
      }
    },

    stop() { stopped = true; },
    /** True while this page sends these words and has no reply yet: their row is drawn. */
    sending(text) { return [...pending].some(item => item.line === text); },
    /** True when this page follows the reflect turn: it drew that turn's typed line itself. */
    follows(id) { return drawn.has(id); },
    /** For tests: the turn ids this page follows. */
    followed() { return Array.from(drawn.keys()); },
  };
}
