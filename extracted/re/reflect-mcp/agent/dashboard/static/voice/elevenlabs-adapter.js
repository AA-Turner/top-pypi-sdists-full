/* @scry.entry
id: code.voice-adapter-elevenlabs~79383287
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:voice-provider", "voice-provider", "topic:adapter", "adapter", "scope:dashboard", "dashboard", "elevenlabs", "elevenlabs-adapter", "webrtc"]
summary: >
  The ElevenLabs adapter of /voice in the browser (design
  voice-provider-adapter-layer section 1, phase P1). The one module
  that loads the ElevenLabs client (@elevenlabs/client 1.42.1, the
  self-hosted bundle beside it) and calls it. connect({kind:
  'el_conversation_token', token}, {emit, tools}) calls
  Conversation.startSession over WebRTC. It turns the client's callbacks
  into the events of voice-adapter.js and returns a connection whose
  methods are that file's actions and level reads. A page tool is a
  clientTools entry that emits tool_call and waits for tool_result.
  hold(true) sends the skip_turn note (HOLD_ON_NOTE) as a contextual
  update, hold(false) the HOLD_OFF_NOTE. Capabilities: webrtc,
  direct_token, provider_vad, not owns_playback, skip_turn_tool,
  silent_context, not server_end, not resumable. Also:
  elevenlabs-adapter.js, ElevenLabs browser adapter, useClient,
  preload, SDK loader, onConnect to connected, onMessage to user_text
  and agent_text, onAgentToolResponse to provider_tool, setVolume to
  mute_output, setMicMuted to set_mic, getOutputVolume to
  output_level. mute_output also sets muted on the call's <audio>
  elements (makeOutputMute), because iOS WebKit ignores the element
  volume setVolume writes (bug 16d71f26). Also: mute on iPhone,
  makeOutputMute, audio element muted, iOS volume ignored.
rationale: >
  Keeps every ElevenLabs name in one file, so the engine and the
  feature modules run unchanged on another provider's adapter and a
  change of the ElevenLabs client version is a change to this file.
applies: >
  changing how /voice calls the ElevenLabs client, upgrading
  @elevenlabs/client, mapping a new ElevenLabs callback to an event,
  debugging a signal the client sends that the engine never sees,
  changing the hold note the Overseer reads
seeded_questions:
  - "Where does /voice call Conversation.startSession?"
  - "How does an ElevenLabs client tool become a tool_call event?"
  - "Where is the skip_turn hold note sent from?"
  - "elevenlabs adapter capabilities webrtc direct_token"
implements: ["design.voice-provider-adapter-layer~0d5ac8c5"]
@scry.entry.end */

/**
 * elevenlabs-adapter.js — /voice on ElevenLabs Agents, behind the
 * contract of voice-adapter.js. No other module names the ElevenLabs
 * client or one of its methods.
 */

// Self-hosted copy of the esm.sh es2020 bundle of @elevenlabs/client
// 1.42.1 (single file, no further imports). Loading it from our own
// origin avoids a cross-origin module import, which failed on iOS Safari.
const CLIENT_URL = './elevenlabs-client-1.42.1.js';

export const CAPABILITIES = Object.freeze({
  transport: 'webrtc',
  reach: 'direct_token',
  provider_vad: true,
  owns_playback: false,
  hold_mode: 'skip_turn_tool',
  silent_context: true,
  server_end: false,
  resumable: false,
});

// What hold(true) and hold(false) tell the agent. ElevenLabs has no
// switch that stops the agent taking turns: the agent is told to call
// its skip_turn system tool for every turn until the user is back
// (design.voice-overseer-hold H1, H2).
export const HOLD_ON_NOTE =
  'HOLD ON: The originator is talking to someone else. Keep listening: ' +
  'what they say stays in your memory. Until they come back to you, ' +
  'call skip_turn for every turn, say nothing, ask nothing and call no ' +
  'other tool. They come back to you only by ' +
  'saying "Overseer", and the page then ends the hold itself. ' +
  'Any other words ("I\'m back", "I\'m done", "wake up") do not end it: ' +
  'stay silent. Never call resume().';

export const HOLD_OFF_NOTE =
  'HOLD OFF: The hold is over. The originator is back and talking to ' +
  'you again. Do NOT call skip_turn for this turn or the ones after it: ' +
  'answer them normally. What was said during the hold is in your ' +
  'memory: you may refer to it if asked, but do not answer or summarise ' +
  'it unprompted.';

/** After a line's last audio, how long before its whole text shows. */
export const REVEAL_TAIL_MS = 1500;
/**
 * How long a line's streamed text waits for the call's first alignment
 * before it shows as it arrives. The parts of the opening line come
 * about 0.1 s before its audio; without the wait it showed whole.
 */
export const ALIGN_WAIT_MS = 1500;

/** The text up to the end of its n-th word ('' for n <= 0). */
function wordsPrefix(text, n) {
  if (n <= 0) return '';
  const re = /\S+/g;
  let m;
  let k = 0;
  let end = 0;
  while ((m = re.exec(text))) {
    k += 1;
    end = m.index + m[0].length;
    if (k >= n) break;
  }
  return text.slice(0, end).trimStart();
}

function wordCount(text) { return (text.match(/\S+/g) || []).length; }

/**
 * The words of one audio chunk's alignment ({chars, char_start_times_ms,
 * char_durations_ms}): when each word starts, in ms from the chunk's
 * start, and when the chunk ends.
 */
export function alignmentWords(al) {
  const chars = (al && al.chars) || [];
  const st = (al && al.char_start_times_ms) || [];
  const du = (al && al.char_durations_ms) || [];
  const starts = [];
  let inWord = false;
  let end = 0;
  for (let i = 0; i < chars.length; i++) {
    const space = !/\S/.test(chars[i] || '');
    if (!space && !inWord) starts.push(st[i] || 0);
    inWord = !space;
    end = Math.max(end, (st[i] || 0) + (du[i] || 0));
  }
  return { starts, end };
}

/**
 * The Overseer's reply lines, from the client's reply signals: the
 * streamed parts (agent_chat_response_part: {type: 'start' | 'delta' |
 * 'stop', text, event_id}), the audio's alignment (each audio event's
 * per-character timings), the final text (agent_response), an
 * interruption, and the correction of a reply cut short.
 *
 * What the row shows: once the call has sent alignment, a line shows
 * the words spoken so far. A chunk plays from when it arrives, or from
 * the end of the chunk before it if that is later, and each word shows
 * at its start time. Without alignment the line shows the streamed text
 * as it arrives. A line keeps the way it started, so a row never
 * shrinks.
 *
 * Events: agent_text final false with the text the row shows; agent_text
 * final once, when the final text arrives (so the floor and the claim
 * checks run then), with `shown` while not all of it has been spoken;
 * then agent_text final false as the row grows, the last one with the
 * whole final text; agent_correction with the line's id. A part after
 * the final text is dropped, so a line never gets a second row.
 *
 * The id is 'el-' + event_id. If the final text names an event id no
 * part used, it takes the open streamed line instead.
 */
export function makeReplyLines(emit, clock = {}) {
  const now = clock.now || (() => Date.now());
  const later = clock.setTimeout || ((fn, ms) => setTimeout(fn, ms));
  const cancel = clock.clearTimeout || ((h) => clearTimeout(h));
  const lines = new Map();  // id -> line state
  const done = new Map();   // event_id -> id, the last 50 final lines
  const closed = new Set(); // ids no part may reopen (the last 100)
  let current = null;       // the line parts went to last
  let aligned = false;      // the call has sent alignment
  let playEnd = 0;          // when the audio queued so far ends
  let cutBelow = -Infinity; // audio of lower event ids was interrupted
  const idOf = (eventId) => 'el-' + (eventId === undefined || eventId === null ? '' : eventId);
  const line = (id) => {
    let L = lines.get(id);
    if (!L) {
      L = { text: '', final: null, spoken: 0, shown: '', mode: null, timers: new Set(),
        tail: null, wait: null, audioEnd: 0, finished: false, cut: false };
      lines.set(id, L);
      if (lines.size > 50) {
        for (const [k, v] of lines) { if (v.finished) { lines.delete(k); break; } }
      }
    }
    return L;
  };
  const stop = (L) => {
    if (L.wait) { cancel(L.wait); L.wait = null; }
    for (const h of L.timers) cancel(h);
    L.timers.clear();
    if (L.tail) { cancel(L.tail); L.tail = null; }
  };
  const finish = (id, L) => {
    stop(L);
    L.finished = true;
    if (L.shown !== L.final) {
      L.shown = L.final;
      emit('agent_text', { text: L.final, final: false, id });
    }
  };
  const noteDone = (eventId, id) => {
    done.set(String(eventId), id);
    if (done.size > 50) done.delete(done.keys().next().value);
    for (const c of [id, idOf(eventId)]) closed.add(c);
    while (closed.size > 100) closed.delete(closed.values().next().value);
  };
  // What the row of a line shows now.
  const target = (L) => (L.mode === 'align' ? wordsPrefix(L.text, L.spoken) : L.text.trim());
  const show = (id, L) => {
    if (L.finished) return;
    if (!L.mode) {
      // No alignment on this call yet: wait for it a little (part()).
      if (!aligned) return;
      L.mode = 'align';
    }
    if (L.final !== null && (L.mode === 'stream' || L.spoken >= wordCount(L.final))) {
      finish(id, L);
      return;
    }
    const text = target(L);
    if (!text || text === L.shown) return;
    L.shown = text;
    emit('agent_text', { text, final: false, id });
  };
  const armTail = (id, L) => {
    if (L.final === null || L.finished || L.cut) return;
    if (L.tail) cancel(L.tail);
    L.tail = later(() => { L.tail = null; finish(id, L); },
      Math.max(0, L.audioEnd - now()) + REVEAL_TAIL_MS);
  };
  return {
    part(p) {
      if (!p || typeof p !== 'object') return;
      const id = idOf(p.event_id);
      if (closed.has(id)) return;
      const L = line(id);
      if (L.final !== null) return;
      current = id;
      if (p.type === 'start') { L.text = ''; return; }
      if (p.type !== 'delta' || typeof p.text !== 'string') return;
      L.text += p.text;
      if (!L.mode && !aligned && !L.wait) {
        L.wait = later(() => {
          L.wait = null;
          if (!L.mode) L.mode = aligned ? 'align' : 'stream';
          show(id, L);
        }, ALIGN_WAIT_MS);
      }
      show(id, L);
    },
    audio(evt) {
      const ev = evt && evt.audio_event;
      if (!ev || !ev.alignment) return;
      if (typeof ev.event_id === 'number' && ev.event_id < cutBelow) return;
      aligned = true;
      let id = idOf(ev.event_id);
      if (!lines.has(id) && current && lines.has(current) && !lines.get(current).finished) id = current;
      const L = line(id);
      if (L.finished) return;
      const { starts, end } = alignmentWords(ev.alignment);
      const t = now();
      const start = Math.max(t, playEnd);
      playEnd = start + end;
      L.audioEnd = playEnd;
      for (const s of starts) {
        const h = later(() => { L.timers.delete(h); L.spoken += 1; show(id, L); },
          Math.max(0, start + s - t));
        L.timers.add(h);
      }
      armTail(id, L);
    },
    interrupted(evt) {
      // Audio queued before the cut is not played: what shows stays.
      const cut = evt && evt.event_id;
      if (typeof cut === 'number') cutBelow = cut;
      const t = now();
      playEnd = t;
      // A line still being revealed stops where it is; its correction
      // (what was spoken) then ends it.
      for (const L of lines.values()) {
        if (L.finished || (L.timers.size === 0 && L.audioEnd <= t)) continue;
        stop(L);
        L.cut = true;
        L.audioEnd = Math.min(L.audioEnd, t);
      }
    },
    final(message, eventId) {
      const known = eventId !== undefined && eventId !== null;
      let id = known ? idOf(eventId) : null;
      if ((!id || !lines.has(id)) && current && lines.has(current) &&
          lines.get(current).final === null) id = current;
      if (!id) { emit('agent_text', { text: message, final: true }); return; }
      const L = line(id);
      if (current === id) current = null;
      noteDone(known ? eventId : id, id);
      L.final = message;
      L.text = message;
      if (!L.mode) L.mode = aligned ? 'align' : 'stream';
      const spokenAll = L.spoken >= wordCount(message);
      const silent = !L.cut && L.audioEnd + REVEAL_TAIL_MS <= now();
      if (L.mode === 'stream' || spokenAll || silent) {
        stop(L);
        L.finished = true;
        L.shown = message;
        emit('agent_text', { text: message, final: true, id });
        return;
      }
      L.shown = target(L);
      emit('agent_text', { text: message, final: true, id, shown: L.shown });
      armTail(id, L);
    },
    correction(evt) {
      // A correction is for the reply just cut short; without an event
      // id it is the last final line.
      const eventId = evt ? evt.event_id : undefined;
      const last = Array.from(done.values()).pop();
      const id = (eventId !== undefined && eventId !== null && done.get(String(eventId))) ||
        last || idOf(eventId);
      const L = lines.get(id);
      if (L) { stop(L); L.finished = true; }
      emit('agent_correction', {
        text: evt ? evt.corrected_agent_response : undefined,
        event: evt || null,
        id,
      });
    },
  };
}

let _Conversation = null;
/** Loads the client module. A bundled view passes its own copy. */
let _loader = () => import(/* @vite-ignore */ CLIENT_URL);
/** The load under way or done; one request however many callers. */
let _loading = null;
/** The page's audio host (adapter.useAudioHost): where the client's
 *  <audio> elements go and the media element class. None under node. */
let _audioHost = { root: null, Media: null };

function _load() {
  if (_Conversation) return Promise.resolve(_Conversation);
  if (!_loading) {
    _loading = Promise.resolve()
      .then(() => _loader())
      .then((mod) => {
        _Conversation = mod.Conversation;
        return _Conversation;
      })
      .catch((err) => {
        // A failed load is not kept: the next start asks again.
        _loading = null;
        throw err;
      });
  }
  return _loading;
}

/**
 * The mute of the call's audio elements (bug 16d71f26, 2026-12-19).
 *
 * Over WebRTC the client plays the agent through <audio> elements it
 * appends to document.body, and its setVolume only sets their volume.
 * iOS WebKit (Safari and the app's web view) ignores a page's write to
 * HTMLMediaElement.volume, so on an iPhone setVolume({volume: 0}) left
 * the Overseer audible. `muted` does work there. This watches body for
 * the audio elements the call adds and holds their `muted` at the mute:
 * while muted, a write of muted = false (LiveKit's startAudio does one
 * when the page becomes visible again) is kept at true.
 *
 * The page passes both arguments through adapter.useAudioHost(), so this
 * engine module names no DOM global and still runs under node.
 *
 * @param {Node} root  where the client appends its elements (the page's body)
 * @param {Function} [Media]  the page's media element class, whose
 *   prototype holds the `muted` accessor
 */
export function makeOutputMute(root, Media = null) {
  const els = new Set();
  let muted = false;
  let obs = null;
  const desc = Media && Media.prototype
    ? Object.getOwnPropertyDescriptor(Media.prototype, 'muted') || null
    : null;
  const write = (el, v) => { if (desc) desc.set.call(el, v); else el.muted = v; };
  function own(el) {
    if (els.has(el)) return;
    els.add(el);
    if (desc) {
      try {
        Object.defineProperty(el, 'muted', {
          configurable: true,
          get() { return desc.get.call(el); },
          set(v) { desc.set.call(el, !!v || muted); },
        });
      } catch (_) { /* the element is still muted by write() below */ }
    }
    write(el, muted);
  }
  const isAudio = (n) => !!n && n.nodeName === 'AUDIO';
  return {
    /** Start taking every <audio> added to root. */
    watch() {
      if (obs || !root || typeof MutationObserver === 'undefined') return;
      obs = new MutationObserver((recs) => {
        for (const r of recs) for (const n of r.addedNodes) if (isAudio(n)) own(n);
      });
      obs.observe(root, { childList: true });
    },
    /** Take elements known another way (the client's own list). */
    adopt(list) { for (const el of list || []) if (isAudio(el)) own(el); },
    set(on) { muted = !!on; for (const el of els) write(el, muted); },
    get muted() { return muted; },
    get elements() { return [...els]; },
    stop() { if (obs) obs.disconnect(); obs = null; },
  };
}

/**
 * Start the call and return its connection.
 * @param {{kind: string, token: string}} info  the server's connect info
 * @param {{emit: (name: string, payload: object) => void,
 *          tools?: string[]}} opts
 */
async function connect(info, { emit, tools = [] } = {}) {
  // el_conversation_token: a call over WebRTC.
  if (!info || info.kind !== 'el_conversation_token') {
    throw new Error('elevenlabs adapter: connect info of kind ' +
      (info && info.kind) + ' is not a conversation token');
  }
  // No wait when the client is loaded: the call below starts in the
  // same tick as connect().
  const Conversation = _Conversation || await _load();

  // A page tool is a function the client awaits. It emits tool_call and
  // settles when tool_result(id, ...) arrives.
  const waiting = new Map();
  let calls = 0;
  const clientTools = {};
  for (const name of tools) {
    clientTools[name] = (args) => new Promise((resolve, reject) => {
      const id = 'tc' + (++calls);
      waiting.set(id, { resolve, reject });
      emit('tool_call', { id, name, args });
    });
  }

  const replies = makeReplyLines(emit);
  // What the provider sent on this call, by event type, for the live
  // check of streamed text and audio alignment. Not in the contract:
  // read from globalThis.__voiceProviderStats in the browser console.
  const stats = { events: {}, alignment: 0, audio: [], responses: [] };
  globalThis.__voiceProviderStats = stats;

  const how = { conversationToken: info.token, connectionType: 'webrtc' };
  // This call's overrides, each allowed by the stored agent's config:
  // a call that follows another opens with the server's "Welcome back"
  // recap (design voice-context-window section 7), and a user who chose
  // a voice in Settings gets that voice (originator Q246). The server
  // sends voice_id only when it differs from the agent's own voice.
  const overrides = {};
  if (info.first_message) overrides.agent = { firstMessage: info.first_message };
  // Weblab voice-nato-keys T1: this call's prompt is the stored one plus
  // the NATO key rule (the stored agent is shared by every user).
  if (info.prompt) {
    overrides.agent = { ...(overrides.agent || {}), prompt: { prompt: info.prompt } };
  }
  if (info.voice_id) overrides.tts = { voiceId: info.voice_id };
  // Watch before the call starts, so its first <audio> is taken.
  const outMute = makeOutputMute(_audioHost.root, _audioHost.Media);
  outMute.watch();
  const stopMute = () => outMute.stop();
  const session = await Conversation.startSession({
    ...how,
    clientTools,
    ...(Object.keys(overrides).length ? { overrides } : {}),
    onConnect: ({ conversationId } = {}) => {
      emit('connected', { provider_session_id: conversationId });
    },
    onDisconnect: (details) => {
      stopMute();
      emit('disconnected', {
        reason: details && details.reason, resumable: false, details,
      });
    },
    // With no audio there is no speaking or listening to report; a
    // 'speaking' that never turned back would hold the floor for good.
    onModeChange: ({ mode } = {}) => { emit('mode', { mode }); },
    onMessage: ({ source, message, event_id: eventId } = {}) => {
      if (source === 'user') {
        emit('user_text', { text: message, final: true });
      } else if (source === 'ai' || source === 'agent') {
        replies.final(message, eventId);
      }
    },
    // The reply's text as the LLM writes it, ahead of the final text
    // (client event agent_chat_response_part, on in the agent's config).
    onAgentChatResponsePart: (part) => { replies.part(part); },
    // Every event the provider sends. Audio events carry the line's
    // event id and its per-character timings (alignment), which pace the
    // row; onAudioAlignment has the timings without the id.
    onIncomingEvent: (ev) => {
      const t = ev && ev.type;
      if (t) stats.events[t] = (stats.events[t] || 0) + 1;
      if (t === 'audio') {
        const a = ev.audio_event || {};
        if (a.alignment) stats.alignment += 1;
        if (stats.audio.length < 40) {
          stats.audio.push([Date.now(), a.event_id, alignmentWords(a.alignment).end]);
        }
        replies.audio(ev);
      } else if (t === 'agent_response' && stats.responses.length < 20) {
        stats.responses.push([Date.now(), ev.agent_response_event && ev.agent_response_event.event_id]);
      }
    },
    onVadScore: ({ vadScore } = {}) => { emit('user_vad', { score: vadScore }); },
    onInterruption: (evt) => {
      replies.interrupted(evt);
      emit('interrupted', { event: evt || null });
    },
    onAgentResponseCorrection: (evt) => {
      replies.correction(evt ? evt.agent_response_correction_event || evt : evt);
    },
    // A webhook tool or a system tool (skip_turn) has answered.
    onAgentToolResponse: (evt) => {
      emit('provider_tool', {
        name: evt ? evt.tool_name : undefined,
        is_error: !!(evt && evt.is_error),
        event: evt,
      });
    },
    onError: (message, context) => {
      emit('error', { code: null, message, fatal: false, context });
    },
  }).catch((err) => { stopMute(); throw err; });

  return {
    end() { return session.endSession(); },
    send_context(text) { return session.sendContextualUpdate(text); },
    send_user_text(text) { return session.sendUserMessage(text); },
    // setVolume alone does not silence an iPhone (makeOutputMute), so
    // the call's audio elements are muted first.
    mute_output(muted) {
      const conn = session.connection;
      const known = conn && conn.audioAdapter && conn.audioAdapter.audioElements;
      if (Array.isArray(known)) outMute.adopt(known);
      outMute.set(muted);
      session.setVolume({ volume: muted ? 0 : 1 });
    },
    // Through this.send_context, so a log wrapped around send_context
    // (voice-turn-log.js) records the note as it does any other.
    hold(on) { this.send_context(on ? HOLD_ON_NOTE : HOLD_OFF_NOTE); },
    /** Answer a tool_call. With is_error, result is the Error: the
     *  client then tells the agent the tool failed. */
    tool_result(id, result, is_error = false) {
      const w = waiting.get(id);
      if (!w) return;
      waiting.delete(id);
      if (is_error) w.reject(result); else w.resolve(result);
    },
    set_mic(on) { session.setMicMuted(!on); },
    input_level() { return session.getInputVolume(); },
    output_level() { return session.getOutputVolume(); },
  };
}

export const adapter = Object.freeze({
  name: 'elevenlabs',
  client_name: '@elevenlabs/client',
  capabilities: CAPABILITIES,
  /** Plug in the client loader: a function returning the client module
   *  (a promise of {Conversation}). Call before the first call starts. */
  useClient(loader) {
    if (typeof loader !== 'function') return;
    _loader = loader;
    // A load the old loader began is not the one a start should wait for.
    if (!_Conversation) _loading = null;
  },
  /** Plug in the page's audio host: {root, Media}, where root is the
   *  node the client appends its <audio> elements to and Media is the
   *  page's media element class. The page calls this; the engine has
   *  no DOM of its own (design 8.3). Without one, mute_output only sets
   *  the client's volume. */
  useAudioHost(host) {
    _audioHost = { root: null, Media: null, ...(host || {}) };
  },
  preload() { return _load().then(() => undefined); },
  ready() { return !!_Conversation; },
  connect,
});
