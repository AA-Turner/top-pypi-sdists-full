/**
 * voice-wake-lock.js — screen wake lock for the /voice page
 *
 * Prevents the phone from auto-locking while a voice session is active.
 *
 * Strategy:
 *   1. Screen Wake Lock API (navigator.wakeLock) — W3C standard, available
 *      in Safari 16.4+ and Chrome/Edge 84+. Preferred path.
 *   2. NoSleep fallback — a tiny muted looping inline video, started from
 *      a user gesture. Keeps the display awake on older iOS Safari and in
 *      home-screen PWA mode (iOS <16.4). No external dependency.
 *
 * Both paths fail quietly: if neither works (e.g. iOS Low Power Mode),
 * voice continues with no error shown to the user. Console-only logging.
 *
 * Usage:
 *   import { acquireWakeLock, releaseWakeLock } from './voice-wake-lock.js';
 *
 *   // On session start (must be called from a user gesture context or
 *   // shortly after — the Wake Lock API requires a user activation on some
 *   // browsers):
 *   await acquireWakeLock();
 *
 *   // On session end or page unload:
 *   await releaseWakeLock();
 *
 * Part of the voice engine (design.reflect-dashboard-react-migration
 * 8.3): no DOM access. The NoSleep video and the document listeners live
 * in voice-wake-video.js, which the page installs with setWakeLockHost();
 * it calls onPageVisible() on visibilitychange (iOS releases the
 * WakeLockSentinel when the tab is hidden; re-requesting on visibility
 * restore is mandatory to stay awake) and onPageUnload() on beforeunload.
 */

/** True when a session is considered active (governs re-acquire on vis). */
let _active = false;

// ── Native Wake Lock ──────────────────────────────────────────────────

/** Current WakeLockSentinel, or null. */
let _sentinel = null;

/**
 * Request the native Screen Wake Lock.
 * Returns true on success, false if unsupported or denied.
 */
function _hasNative() {
  return typeof navigator !== 'undefined' && 'wakeLock' in navigator;
}

async function _acquireNative() {
  if (!_hasNative()) return false;
  try {
    _sentinel = await navigator.wakeLock.request('screen');
    _sentinel.addEventListener('release', () => {
      // The browser released the lock (e.g. tab hidden, user pressed power).
      // We do not re-acquire here; visibilitychange handles the restore.
      console.log('[wake-lock] native lock released by browser');
      _sentinel = null;
    });
    console.log('[wake-lock] native lock acquired');
    return true;
  } catch (err) {
    // AbortError: request rejected (Low Power Mode, permissions policy, etc.)
    // NotAllowedError: document not focused
    console.log('[wake-lock] native lock request failed:', err.message);
    return false;
  }
}

/** Release the current native lock sentinel (no-op if not held). */
async function _releaseNative() {
  if (!_sentinel) return;
  try {
    await _sentinel.release();
    console.log('[wake-lock] native lock released');
  } catch (_) { /* ignore */ }
  _sentinel = null;
}

// ── Host hooks (set by the page, not the engine) ─────────────────────
//
// The engine holds no DOM. The page installs a host (voice-wake-video.js
// on the legacy page) that supplies the NoSleep video fallback and calls
// onPageVisible() / onPageUnload() from its own document listeners.

const _NO_HOST = {
  fallbackStart: async () => false,
  fallbackStop: () => {},
};
let _host = _NO_HOST;

/**
 * Install the page's wake-lock host:
 *   { fallbackStart(): Promise<bool>, fallbackStop() }
 * Without one, only the native Screen Wake Lock API is used.
 */
export function setWakeLockHost(host) {
  _host = { ..._NO_HOST, ...(host || {}) };
}

/**
 * The page became visible again. iOS releases the native lock while the
 * page is hidden, so it is requested again here while a session is live.
 * The fallback video does not need this.
 */
export async function onPageVisible() {
  if (!_active) return;
  if (!_hasNative()) return;
  if (_sentinel) return;   // already held (shouldn't happen, but guard it)
  console.log('[wake-lock] page visible — re-acquiring native lock');
  await _acquireNative();
}

/** The page is unloading: release everything without waiting. */
export function onPageUnload() {
  _active = false;
  if (_sentinel) {
    _sentinel.release().catch(() => {});
    _sentinel = null;
  }
  _host.fallbackStop();
}

// ── Public API ────────────────────────────────────────────────────────

/**
 * Acquire the wake lock. Call once when a voice session starts.
 * No-ops if already held. Safe to call from a user gesture handler.
 */
export async function acquireWakeLock() {
  _active = true;
  // Try native first; fall back to video only if native unavailable or denied.
  const nativeOk = await _acquireNative();
  if (!nativeOk) {
    // Native unavailable or denied — start the page's fallback (the
    // NoSleep video on the legacy page).
    await _host.fallbackStart();
  }
}

/**
 * Release the wake lock. Call when a voice session ends or the page
 * is about to be unloaded.
 */
export async function releaseWakeLock() {
  _active = false;
  await _releaseNative();
  _host.fallbackStop();
}
