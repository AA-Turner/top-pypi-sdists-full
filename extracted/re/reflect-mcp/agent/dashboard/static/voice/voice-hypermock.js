/* @scry.entry
id: code.voice-hypermock-feed~1628e36c
kind: code
status: active
weight: 0.6
tags: ["topic:hypermock", "hypermock", "topic:voice", "voice", "topic:overseer", "overseer", "scope:dashboard", "dashboard"]
summary: >
  The page side of hypermock cards in the Overseer chat. While the chat is on
  screen or a call is up, it reads GET /voice/hypermock/recent (and tells the
  server which page is open), adds one "mock" row per new mock and replaces the
  row when the mock is finished. Every 1.5 s while one is being made, else every
  5 s. The row is drawn by HypermockCard. Also: mock row, still making it,
  hypermock poll, inline widget in the chat.
rationale: >
  A mock can be started by the Overseer, Reflect chat or a control session, so
  the chat reads the server's list instead of each caller drawing its own.
applies: changing how mocks appear in the chat, debugging a mock card that does not update
seeded_questions:
  - "How does a hypermock get into the Overseer chat?"
@scry.entry.end */
// Hypermock cards in the Overseer chat. See voice_hypermock.py.

export const MOCK_ROLE = 'mock';
const BUSY_MS = 1500;
const IDLE_MS = 5000;
/** A finished mock older than this when the page first sees it is not drawn. */
const RECENT_S = 600;

export function createHypermockFeed({
  addRow, replaceRow, live, fetchFn = (...a) => fetch(...a),
  now = () => Date.now() / 1000,
  path = () => (typeof location === 'undefined' ? '' : location.pathname + location.search),
  setTimer = (fn, ms) => setTimeout(fn, ms), clearTimer = (id) => clearTimeout(id),
}) {
  const rows = new Map(); // mock id -> {seq, status}
  const skipped = new Set();
  const since = now() - RECENT_S;
  let shown = false;
  let visible = true;
  let timer = null;
  let busy = false;

  const active = () => visible && (shown || live());

  function draw(mock) {
    const entry = { kind: 'row', role: MOCK_ROLE, text: mock.id, mock, at: mock.created };
    const at = rows.get(mock.id);
    if (!at) {
      if (skipped.has(mock.id)) return;
      if (mock.status !== 'making' && !(mock.created_ts >= since)) {
        skipped.add(mock.id);
        return;
      }
      rows.set(mock.id, { seq: addRow(entry), status: mock.status });
    } else if (at.status !== mock.status) {
      at.status = mock.status;
      replaceRow(at.seq, { ...entry, seq: at.seq });
    }
  }

  async function tick() {
    if (timer !== null) clearTimer(timer);
    timer = null;
    if (busy || !active()) return;
    busy = true;
    try {
      const r = await fetchFn(`/voice/hypermock/recent?page=${encodeURIComponent(path())}`,
                              { credentials: 'same-origin' });
      if (r.ok) ((await r.json()).mocks || []).forEach(draw);
    } catch (_) {
      // Offline for a moment: the next tick asks again.
    } finally {
      busy = false;
    }
    if (!active() || timer !== null) return;
    const making = Array.from(rows.values()).some((m) => m.status === 'making');
    timer = setTimer(tick, making ? BUSY_MS : IDLE_MS);
  }

  return {
    /** The chat is on screen, or not. */
    setShown(on) { shown = !!on; return tick(); },
    /** The tab is visible, or not. */
    setVisible(on) { visible = !!on; return tick(); },
    /** A mock was just asked for: look now. */
    poke() { return tick(); },
  };
}
