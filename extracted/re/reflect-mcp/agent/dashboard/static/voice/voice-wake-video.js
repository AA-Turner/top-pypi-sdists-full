/**
 * voice-wake-video.js — the page side of the screen wake lock
 *
 * The voice engine's wake lock (voice-wake-lock.js) uses the native
 * Screen Wake Lock API and holds no DOM. This module is the page's host
 * for it: the NoSleep fallback video, and the document listeners that
 * re-acquire the native lock when the page is shown again and release
 * everything on unload. The legacy /voice page installs it from
 * voice-main.js with installWakeLockHost().
 */

import {
  setWakeLockHost, onPageVisible, onPageUnload,
} from './voice-wake-lock.js';

// ── NoSleep fallback (muted looping inline video) ────────────────────
//
// A 1×1 transparent mp4 played in a loop keeps the display awake on
// browsers that do not support the Wake Lock API. The video must be
// started from a user gesture (or shortly after in the same call stack).
//
// Technique: 1×1 black MP4 (AVC/H.264 baseline, 1 frame, ~700 bytes),
// base64-encoded inline as a data URL. Identical to the NoSleep.js
// approach (MIT-licensed by Rich Harris). No external dependency; we
// inline the bytes rather than importing a third-party script.
//
// The video is created lazily, hidden off-screen (not display:none —
// that stops playback in some browsers), and autoplay-muted so iOS lets
// it run without a permissions prompt once started from a gesture.

const _NOSLEEP_MP4 =
  'data:video/mp4;base64,AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAAAIZnJlZQAAAr' +
  'JtZGF0AAACrQYF//+p3EXpvebZSLeWLNgg2SPu73gyNjQgLSBjb3JlIDE0MiByMjQzOSBiOWUxZGI2IC' +
  '0gSC4yNjQvTVBFRy00IEFWQyBjb2RlYyAtIENvcHlsZWZ0IDIwMDMtMjAxNCAtIGh0dHA6Ly93d3cudm' +
  'lkZW9sYW4ub3JnL3gyNjQuaHRtbCAtIG9wdGlvbnM6IGNhYmFjPTEgcmVmPTMgZGVibG9jaz0xOjA6MC' +
  'BhbmFseXNlPTB4MzoweDExMyBtZT1oZXggc3VibWU9NyBwc3k9MSBwc3lfcmQ9MS4wMDowLjAwIG1peGVk' +
  'X3JlZj0xIG1lX3JhbmdlPTE2IGNocm9tYV9tZT0xIHRyZWxsaXM9MSA4eDhkY3Q9MSBjcW09MCBkZWFk' +
  'em9uZT0yMSwxMSBmYXN0X3Bza2lwPTEgY2hyb21hX3FwX29mZnNldD0tMiBzdHJlYWRzPTExIGxvb2th' +
  'aGVhZF90aHJlYWRzPTEgc2xpY2VkX3RocmVhZHM9MCBucj0wIGRlY2ltYXRlPTEgaW50ZXJsYWNlZD0w' +
  'IGJsdXJheV9jb21wYXQ9MCBjb25zdHJhaW5lZF9pbnRyYT0wIGJmcmFtZXM9MyBiX3B5cmFtaWQ9MiBi' +
  'X2FkYXB0PTEgYl9iaWFzPTAgZGlyZWN0PTEgd2VpZ2h0Yj0xIG9wZW5fZ29wPTAgd2VpZ2h0cD0yIGtl' +
  'eWludD0yNTAga2V5aW50X21pbj0yNSBzY2VuZWN1dD00MCBpbnRyYV9yZWZyZXNoPTAgcmNfbG9va2Fo' +
  'ZWFkPTQwIHJjPWNyZiBtYnRyZWU9MSBjcmY9MjMuMCBxY29tcD0wLjYwIHFwbWluPTAgcXBtYXg9Njkg' +
  'cXBzdGVwPTQgaXBfcmF0aW89MS40MCBhcT0xOjEuMDAAgAAAAGxliIQAV/4j+I/DAADQAAICAAADAM3M' +
  'YoAABoAAAAwBAAAABAAAAwAAA/WAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA' +
  'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAABAAAAAAAAAAAAAAAAAAAAAQAA' +
  'ADU=';

/** The hidden <video> element used as fallback, or null before first use. */
let _noSleepVideo = null;
/** True when the NoSleep video is playing. */
let _noSleepActive = false;

/** Create (once) or return the hidden NoSleep <video> element. */
function _getNoSleepVideo() {
  if (_noSleepVideo) return _noSleepVideo;
  const v = document.createElement('video');
  v.setAttribute('loop', '');
  v.setAttribute('muted', '');
  v.setAttribute('playsinline', '');
  v.setAttribute('webkit-playsinline', '');   // older iOS
  v.muted = true;
  // Position off-screen but not display:none (some browsers stop off-hidden
  // video). 1px × 1px is invisible in practice.
  v.style.cssText =
    'position:fixed;top:-1px;left:-1px;width:1px;height:1px;' +
    'opacity:0;pointer-events:none;';
  v.src = _NOSLEEP_MP4;
  document.body.appendChild(v);
  _noSleepVideo = v;
  return v;
}

/** Start the NoSleep fallback video. */
async function _acquireFallback() {
  if (_noSleepActive) return true;
  const v = _getNoSleepVideo();
  try {
    await v.play();
    _noSleepActive = true;
    console.log('[wake-lock] fallback video playing');
    return true;
  } catch (err) {
    console.log('[wake-lock] fallback video failed:', err.message);
    return false;
  }
}

/** Stop the NoSleep fallback video. */
function _releaseFallback() {
  if (!_noSleepActive || !_noSleepVideo) return;
  _noSleepVideo.pause();
  _noSleepActive = false;
  console.log('[wake-lock] fallback video stopped');
}

/** Install the NoSleep fallback and the page listeners. Call once. */
export function installWakeLockHost() {
  setWakeLockHost({
    fallbackStart: _acquireFallback,
    fallbackStop: _releaseFallback,
  });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') onPageVisible();
  });
  window.addEventListener('beforeunload', () => onPageUnload());
}
