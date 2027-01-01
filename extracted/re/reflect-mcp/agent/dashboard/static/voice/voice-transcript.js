/**
 * voice-transcript.js — transcript data model + DOM rendering
 *
 * Exports:
 *   appendRow(role, text, ref) — add a row to the transcript; ref is an
 *                           optional line above the text that says what
 *                           the row belongs to
 *   appendElement(el)     — append a prebuilt row (e.g. a landed report)
 *   FOLLOW_THRESHOLD_PX   — px from the bottom within which new rows are
 *                           followed; further up, the view stays put
 *
 * Roles: "you" | "overseer" | "handoff" | "addendum" | "reflect"
 *        | "correction"
 */

const txList = document.getElementById('tx-list');
const txEmpty = document.getElementById('tx-empty');
const txScroll = document.getElementById('tx-scroll');

const ROLE_LABELS = {
  you:        'You',
  overseer:   'Overseer',
  handoff:    'Sent to reflect',
  addendum:   'Added to ask',
  reflect:    'reflect',
  correction: 'Correction',
};

// Extra CSS class per role (applied to the .tx-row element)
const ROLE_EXTRA_CLASS = {
  you:        'tx-you',
  correction: 'tx-correction',
};

// Roles whose text can carry Markdown (reflect results, Overseer replies,
// the text handed to reflect). "you" is speech-to-text and "correction"
// is a fixed string, so both stay plain.
const MARKDOWN_ROLES = new Set(['reflect', 'overseer', 'handoff', 'addendum']);
const RENDER_TIMEOUT_MS = 8000;

/*
 * Follow rule — the only place the transcript decides whether to scroll.
 * If the reader is within FOLLOW_THRESHOLD_PX of the bottom when new
 * content arrives (or a row grows), the view follows it to the bottom.
 * If they have scrolled further up, the view is left where it is.
 * Scrolling back down within the threshold resumes following, because
 * the check runs fresh on every change.
 *
 * 120 px is about five lines of transcript text. A finger drift, a
 * momentum bounce on iOS, or a row re-rendering a few pixels taller
 * stays well under it; scrolling up to re-read something is almost
 * always more. A fixed pixel value (not a share of the viewport) keeps
 * the rule the same on a phone and a tall desktop window, since the
 * text it is measured in has a fixed size.
 */
export const FOLLOW_THRESHOLD_PX = 120;

function nearBottom() {
  return txScroll.scrollHeight - txScroll.scrollTop - txScroll.clientHeight
    <= FOLLOW_THRESHOLD_PX;
}

/*
 * Collapsed transcript. The voice shell closes its transcript panel with
 * display:none. While hidden, #tx-scroll reads 0 for scrollTop,
 * scrollHeight and clientHeight, and ignores scrollTop writes; when it is
 * shown again the browser restores the offset it had before. So rows that
 * arrive while it is hidden cannot be followed at the time they arrive.
 *
 * Instead the follow decision is remembered from the last time the reader
 * could see the transcript (`pinned`, kept up to date by scroll events
 * while it is shown), and applied when it becomes visible again: if the
 * reader was near the bottom when it was hidden, it opens at the bottom;
 * if they had scrolled up past the threshold, it opens where they left it.
 * Rows that arrive while hidden never count as the reader scrolling up.
 */
let pinned = true;
let savedTop = 0;
let shown = txScroll.clientHeight > 0;

function isShown() {
  return txScroll.clientHeight > 0;
}

txScroll.addEventListener('scroll', () => {
  // Only the reader's own view counts; the scroll the browser makes while
  // hiding or restoring the element does not.
  if (shown && isShown()) {
    pinned = nearBottom();
    savedTop = txScroll.scrollTop;
  }
}, { passive: true });

if (typeof ResizeObserver === 'function') {
  new ResizeObserver(() => {
    const now = isShown();
    if (now && !shown) {
      // Chromium restores the old offset on show; set it anyway in case a
      // browser resets it to the top instead.
      txScroll.scrollTop = pinned ? txScroll.scrollHeight : savedTop;
    }
    shown = now;
  }).observe(txScroll);
}

/**
 * Run `change` (which adds or grows transcript content) under the follow
 * rule. "Near the bottom" is measured before the change, so a tall new
 * row never counts as the reader having scrolled up. While the transcript
 * is hidden the remembered decision stands and is applied when it shows.
 */
function underFollowRule(change) {
  if (!isShown()) {
    change();
    return;
  }
  const follow = nearBottom();
  change();
  if (follow) txScroll.scrollTop = txScroll.scrollHeight;
  pinned = follow;
}

/** Append a transcript row; follows to the bottom only if the reader is near it. */
export function appendRow(role, text, ref, partial = false) {
  if (txEmpty) txEmpty.style.display = 'none';

  const extra = ROLE_EXTRA_CLASS[role] ? ' ' + ROLE_EXTRA_CLASS[role] : '';
  const row = document.createElement('div');
  row.className = 'tx-row' + extra;

  const label = document.createElement('span');
  label.className = 'tx-label';
  label.textContent = ROLE_LABELS[role] || role;

  const markdown = MARKDOWN_ROLES.has(role) && typeof text === 'string';
  const content = document.createElement(markdown ? 'div' : 'span');
  // Plain text first; the formatted version replaces it once rendered.
  content.textContent = text;

  row.appendChild(label);
  if (ref) {
    // What the row belongs to: the ask an addendum was added to, or the
    // addendum a reply answers. Plain text, one line.
    const refEl = document.createElement('span');
    refEl.className = 'tx-ref';
    refEl.textContent = ref;
    refEl.title = ref;
    row.appendChild(refEl);
  }
  row.appendChild(content);
  underFollowRule(() => txList.appendChild(row));

  // A tentative row (a reply still being spoken) stays plain until its
  // final text arrives through updateRow.
  if (markdown && !partial) renderMarkdown(content, text);
  return { content, markdown };
}

/**
 * New text for a row appendRow drew: a tentative row that grew, its
 * final text, or the corrected text of a reply cut short. Final text in
 * a Markdown role is rendered again.
 */
export function updateRow(handle, text, partial = false) {
  if (!handle) return;
  const { content, markdown } = handle;
  content._txText = text;
  underFollowRule(() => {
    content.className = '';
    content.textContent = text;
  });
  if (markdown && !partial) renderMarkdown(content, text);
}

/**
 * Swap a row's plain text for server-rendered Markdown (POST /voice/render,
 * the dashboard's renderer: raw HTML escaped, links with no target, so
 * a plain click navigates in the same view).
 * On error or timeout the row keeps its plain text.
 */
async function renderMarkdown(content, text) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), RENDER_TIMEOUT_MS);
  try {
    const res = await fetch('/voice/render', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
      signal: ctrl.signal,
    });
    if (!res.ok) return;
    const data = await res.json();
    if (typeof data.html !== 'string') return;
    // The row was given newer text while this render was out.
    if (content._txText !== undefined && content._txText !== text) return;
    // The formatted row is usually a different height than the plain text.
    underFollowRule(() => {
      content.className = 'tx-md';
      content.innerHTML = data.html;
    });
  } catch (_) {
    // Network error or timeout: plain text stays.
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Append a ready-made row element (e.g. a landed-report row) under the
 * same follow rule as appendRow.
 */
export function appendElement(el) {
  if (txEmpty) txEmpty.style.display = 'none';
  underFollowRule(() => txList.appendChild(el));
}
