/* @scry.entry
id: code.voice-audio-route-log~f7e917ea
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "audio-route", "CarPlay", "bluetooth", "topic:ios", "ios", "turn-log", "scope:dashboard", "dashboard"]
summary: >
  Logs where a /voice call's audio goes (CarPlay, Bluetooth, wired, the
  phone) as audio_route rows of the turn log, at call start and on every
  change: the call mic's label and the browser's device list, and in the
  reflect iOS app the AVAudioSession port types from the ReflectAudio
  plugin's getAudioState. Rows go through POST /voice/turns/log into
  voice-turns.jsonl on the box, nowhere else. Also: audio route logging,
  car hands-free, which route was the call on, CarAudio, BluetoothHFP,
  devicechange.
rationale: >
  The CarPlay barge-in report of 2026-12-25 had no row saying the call
  was on CarPlay.
applies: >
  asking which audio route a call used, debugging a car or headset voice
  bug, reading audio_route rows
seeded_questions:
  - "Was the call on CarPlay?"
  - "Where is the audio route logged?"
  - "audio_route rows in voice-turns.jsonl"
@scry.entry.end */

/**
 * voice-audio-route.js — one audio_route row when a call starts and one
 * each time the route changes.
 *
 * The web side can say which devices exist and which one the call's mic
 * is; the iOS app can say what iOS is really using (portType strings
 * such as CarAudio, BluetoothHFP, MicrophoneBuiltIn, Speaker). Either
 * may be missing, and nothing here may disturb the call.
 */

export const ROUTE_POLL_MS = 5000;

const _PORTS = [
  ['carplay', /^CarAudio$/],
  ['bluetooth', /^Bluetooth/],
  ['wired', /^(MicrophoneWired|Headphones|HeadsetMicrophone|USBAudio|LineIn|LineOut)$/],
  ['airplay', /^AirPlay$/],
  ['phone', /^(MicrophoneBuiltIn|Speaker|Receiver)$/],
];
const _LABELS = [
  ['carplay', /car ?play/i],
  ['bluetooth', /bluetooth|airpods|hands[- ]?free|buds/i],
  ['wired', /wired|headset|headphones|usb/i],
  ['phone', /iphone|ipad|built[- ]?in/i],
];

/** 'carplay' | 'bluetooth' | 'wired' | 'airplay' | 'phone' | 'unknown'.
 *  iOS's own port types decide; without them, the mic's label. */
export function routeOf(mic, native) {
  const ports = native ? [...(native.inputs || []), ...(native.outputs || [])] : [];
  for (const [name, re] of _PORTS) if (ports.some(p => re.test(String(p)))) return name;
  for (const [name, re] of _LABELS) if (re.test(mic || '')) return name;
  return 'unknown';
}

const _text = v => String(v || '').slice(0, 80);
const _list = v => (Array.isArray(v) ? v.slice(0, 8).map(_text) : []);

/**
 * @param {object} o
 * @param {(kind: string, data: object) => void} o.log  the turn log
 * @param {() => object|null} [o.mediaDevices]
 * @param {() => object|null} [o.plugin]  the app's ReflectAudio plugin
 */
export function createRouteLog({
  log,
  mediaDevices = () => (globalThis.navigator && globalThis.navigator.mediaDevices) || null,
  plugin = () => globalThis.Capacitor?.Plugins?.ReflectAudio || null,
  pollMs = ROUTE_POLL_MS,
}) {
  let on = false;
  let timer = null;
  let devices = null;     // the mediaDevices we listen on
  let track = null;       // the call's mic track
  let last = '';
  let round = 0;          // drops the answer of an ended call

  async function nativeRoute() {
    try {
      const p = plugin();
      if (!p || typeof p.getAudioState !== 'function') return null;
      // A native call that never answers must not stop the log.
      let t;
      const answer = await Promise.race([
        p.getAudioState(),
        new Promise((resolve) => { t = setTimeout(resolve, 2000, null); }),
      ]);
      clearTimeout(t);
      const s = answer && answer.state;
      if (!s) return null;
      return { inputs: _list(s.inputs), outputs: _list(s.outputs),
        category: _text(s.category), mode: _text(s.mode) };
    } catch (_) {
      return null;
    }
  }

  async function webDevices() {
    try {
      const md = mediaDevices();
      const all = md && md.enumerateDevices ? await md.enumerateDevices() : [];
      const labels = kind => _list(all.filter(d => d.kind === kind).map(d => d.label));
      return { inputs: labels('audioinput'), outputs: labels('audiooutput') };
    } catch (_) {
      return { inputs: [], outputs: [] };
    }
  }

  /** Read the route and log it when it differs from the last row. */
  async function check(why) {
    if (!on) return;
    const mine = round;
    const [native, web] = await Promise.all([nativeRoute(), webDevices()]);
    if (!on || mine !== round) return;
    const mic = _text(track && track.label);
    const row = { route: routeOf(mic, native), mic, inputs: web.inputs,
      outputs: web.outputs, native };
    const key = JSON.stringify(row);
    if (why !== 'start' && key === last) return;
    last = key;
    try { log('audio_route', { why, ...row }); } catch (_) { /* ignore */ }
  }

  const onDevices = () => { check('devicechange'); };

  return {
    check,
    /** A stream the call opened on the mic. */
    noteStream(stream) {
      const t = stream && stream.getAudioTracks ? stream.getAudioTracks()[0] : null;
      if (!t) return;
      track = t;
      check('mic');
    },
    start() {
      if (on) return;
      on = true;
      last = '';
      devices = mediaDevices();
      try { devices?.addEventListener?.('devicechange', onDevices); } catch (_) { /* ignore */ }
      // The app may switch the route without a devicechange: look again.
      timer = setInterval(() => { check('change'); }, pollMs);
      check('start');
    },
    stop() {
      on = false;
      round += 1;
      if (timer) clearInterval(timer);
      timer = null;
      try { devices?.removeEventListener?.('devicechange', onDevices); } catch (_) { /* ignore */ }
      devices = null;
      track = null;
    },
  };
}
