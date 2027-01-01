/* @scry.entry
id: code.voice-adapter-contract~b604b5af
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:voice-provider", "voice-provider", "topic:adapter", "adapter", "scope:dashboard", "dashboard", "elevenlabs", "voice-adapter", "normalized-events"]
summary: >
  The browser side of the /voice provider adapter layer (design
  voice-provider-adapter-layer section 1, phase P1). Two files.
  voice-adapter.js is the contract: the names of the events an adapter
  emits (connected, disconnected, mode, user_text, agent_text,
  agent_correction, interrupted, user_vad, tool_call, provider_tool,
  error), the actions a connection takes (end, send_context,
  send_user_text, mute_output, hold, tool_result, set_mic), the two
  level reads (input_level, output_level) and the capability keys.
  elevenlabs-adapter.js is the one module that loads and calls the
  ElevenLabs client: connect(connect_info, {emit, tools}) starts the
  WebRTC call from a conversation token and returns the connection.
  The engine (voice-session.js) and every feature module use these
  names only. Also: voice adapter contract, browser adapter, provider
  seam, EVENTS, ACTIONS, LEVELS, PROPS, CAPABILITY_KEYS, useAdapter,
  elevenlabs-adapter.js, Conversation.startSession wrapper,
  clientTools to tool_call, skip_turn hold note, HOLD_ON_NOTE,
  output level is a read not an event.
rationale: >
  Before P1 the engine, the turn log, the FloorTracker and the hold
  each called the ElevenLabs client by its own method names, so a
  second provider (Gemini Live on Vertex) would have meant editing
  every one of them. With the contract in one file a new provider is
  a new adapter module.
applies: >
  adding a voice provider to /voice, adding an event or an action the
  feature code needs from the provider, changing how /voice calls the
  ElevenLabs client, writing a test that drives the voice engine,
  debugging a voice signal that reaches the adapter and not the engine
seeded_questions:
  - "Where is the /voice browser adapter contract?"
  - "Which module calls the ElevenLabs SDK on /voice?"
  - "What events does a voice provider adapter emit?"
  - "Why is output_level a read and not an event?"
  - "voice adapter normalized events actions capabilities"
implements: ["design.voice-provider-adapter-layer~0d5ac8c5"]
@scry.entry.end */

/**
 * voice-adapter.js — what a /voice provider adapter is.
 *
 * An adapter is an object:
 *
 *   name            the provider, e.g. 'elevenlabs'. Feature code never
 *                   reads it to decide what to do; it reads capabilities.
 *   client_name     the provider's client module, for an error message
 *   capabilities    a frozen object with the keys of CAPABILITY_KEYS
 *   useClient(fn)   optional: a loader for the provider's client module
 *   preload()       load what connect() needs; a promise
 *   ready()         true once preload() has finished
 *   connect(connect_info, {emit, tools})
 *                   open the call. connect_info is what the server's
 *                   provider module returned ({kind, ...}). emit(name,
 *                   payload) is called for every event below. tools is
 *                   the list of tool names the page answers. Returns a
 *                   promise of the connection.
 *
 * Events (adapter to engine), by name and payload:
 *
 *   connected         {provider_session_id}
 *   disconnected      {reason, resumable, details}
 *   mode              {mode}  'speaking' or 'listening'
 *   user_text         {text, final}
 *   agent_text        {text, final, id, shown}
 *                     final false: what the row shows of the reply while
 *                     it is spoken (the whole text so far, not the new
 *                     part). The final text follows once with the same
 *                     id. shown, on the final: the part spoken so far,
 *                     when not all of it is; the row then stays
 *                     tentative, and grows with final false events until
 *                     one carries the whole final text. id is optional;
 *                     a provider that sends only final text may leave it
 *                     out.
 *   agent_correction  {text, event}  the reply was cut short
 *   interrupted       {event}
 *   user_vad          {score}  0..1, speech probability of the mic
 *   tool_call         {id, name, args}  answer with tool_result
 *   provider_tool     {name, is_error, event}  a tool the provider ran
 *                     itself (a server tool, or its skip-turn tool) has
 *                     answered
 *   error             {code, message, fatal, context}
 *   reconnecting      {attempt, close_code, error_text,
 *                     reconnection_requested, ...}  the provider's
 *                     connection dropped and the adapter is opening a
 *                     new one to the same call (Gemini Live: Google
 *                     drains each connection, up to 60 minutes)
 *   reconnected       {attempt, ms, ...}  the call is back on a new
 *                     connection, with the provider's context kept
 *
 * `disconnected.details`, when the call ended without the page asking,
 * names why for the logs: close_code, close_reason, error_text,
 * reconnection_requested, and what else the provider gives.
 *
 * A payload's `event` and `details` fields carry the provider's own
 * record for the logs. Feature code does not read inside them.
 *
 * Actions (engine to connection):
 *
 *   end()                        close the call; a promise
 *   send_context(text)           add to the context, no reply
 *   send_user_text(text)         a user turn; a reply follows
 *   mute_output(bool)            silence the agent without ending
 *   hold(bool)                   the agent must not take a turn
 *   tool_result(id, result, is_error)   answer a tool_call
 *   set_mic(bool)                microphone on or off
 *
 * Level reads (engine to connection), each 0..1:
 *
 *   input_level()    the microphone
 *   output_level()   the agent's audio
 *
 * Properties (read by the engine, not called):
 *
 *   (none since typed lines with no call left the provider, 2026-12-19)
 *
 * The levels are reads and not events. The FloorTracker reads them at
 * the instant it judges the floor (every user_vad score, every 100 ms
 * sample). A level pushed on a timer would be up to one period old at
 * that instant, and a hidden page runs timers at about 1 Hz.
 */

export const EVENTS = Object.freeze([
  'connected', 'disconnected', 'mode', 'user_text', 'agent_text',
  'agent_correction', 'interrupted', 'user_vad', 'tool_call',
  'provider_tool', 'error', 'reconnecting', 'reconnected',
]);

export const ACTIONS = Object.freeze([
  'end', 'send_context', 'send_user_text', 'mute_output', 'hold',
  'tool_result', 'set_mic',
]);

export const LEVELS = Object.freeze(['input_level', 'output_level']);

export const PROPS = Object.freeze([]);

export const CAPABILITY_KEYS = Object.freeze([
  'transport', 'reach', 'provider_vad', 'owns_playback', 'hold_mode',
  'silent_context', 'server_end', 'resumable',
]);
