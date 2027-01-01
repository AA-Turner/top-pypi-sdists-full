/* <!-- @scry.entry
id: code.voice-page-read~65f2d713
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:overseer", "overseer", "read-page",
       "look-at-page", "topic:accessibility", "accessibility",
       "scope:dashboard", "dashboard"]
summary: >
  The client side of the Overseer's read_page tool (question 1125, answer
  vk, weblab voice-look-at-page). readPage(doc) walks the whole document
  in reading order and builds its accessibility view as text: headings
  (#), buttons, links and form labels marked, hidden elements
  (display:none, visibility:hidden, hidden, inert, aria-hidden) skipped,
  password and hidden inputs left out entirely, no input value ever
  emitted, capped at 20,000 characters with a cut marker. readBody wraps
  it with page, device, hidden, title and window size like shotBody.
  readPageTool asks the tab used last first (POST /voice/look/other
  {kind: read}) and reads its own document as fallback (POST
  /voice/look/read). Also: read the page, page text, accessibility tree,
  what does the page say, readPage, readPageTool, /voice/look/read.
rationale: >
  page_state gives 30 short labels and look_at_page a model's summary of
  images; neither gives the Overseer the page's own words, so it kept
  asking the originator where to look.
applies: >
  changing what read_page returns, the marks it puts on structure, what
  it leaves out, the read cap, debugging a read that missed text
seeded_questions:
  - "How does read_page build the page's text?"
  - "Is a password field in read_page output?"
  - "read_page cap and cut marker"
depends_on: ["code.voice-look-at-page~2ba5a92c", "code.voice-page-capture~9265d62f"]
@scry.entry.end --> */

import { deviceOf } from './voice-page-capture.js';

/** The most text one read returns; the server caps again. */
export const MAX_READ_CHARS = 20_000;
export const CUT_MARKER = '\n[... the page is longer; text cut at 20,000 characters ...]';
const READ_TIMEOUT_MS = 15_000;

// Elements whose text is never page content.
const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'HEAD',
  'META', 'LINK', 'TITLE', 'SVG', 'PATH']);
// Elements that start a new line of reading.
const BLOCK_TAGS = new Set(['ADDRESS', 'ARTICLE', 'ASIDE', 'BLOCKQUOTE', 'BR',
  'DD', 'DIV', 'DL', 'DT', 'FIELDSET', 'FIGCAPTION', 'FIGURE', 'FOOTER',
  'FORM', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'HEADER', 'HR', 'LI', 'MAIN',
  'NAV', 'OL', 'P', 'PRE', 'SECTION', 'TABLE', 'TD', 'TH', 'TR', 'UL']);

const clean = (s) => String(s || '').replace(/\s+/g, ' ').trim();

/** True when the accessibility tree would skip this element. */
function excluded(el, win) {
  if (el.hidden || el.inert) return true;
  if (el.getAttribute && el.getAttribute('aria-hidden') === 'true') return true;
  const cs = win.getComputedStyle(el);
  return cs.display === 'none' || cs.visibility === 'hidden';
}

/** An element's accessible name: aria-label, aria-labelledby, alt, title. */
function named(el, doc) {
  const label = el.getAttribute && el.getAttribute('aria-label');
  if (label && clean(label)) return clean(label);
  const by = el.getAttribute && el.getAttribute('aria-labelledby');
  if (by) {
    const text = by.split(/\s+/).map((id) => {
      const ref = doc.getElementById(id);
      return ref ? ref.textContent : '';
    }).join(' ');
    if (clean(text)) return clean(text);
  }
  return clean(el.getAttribute && (el.getAttribute('alt') || el.getAttribute('title')));
}

/** The label a form control is shown under, never its value. */
function inputName(el, doc) {
  const own = named(el, doc);
  if (own) return own;
  if (el.labels && el.labels.length) {
    const text = clean(Array.from(el.labels).map((l) => l.textContent).join(' '));
    if (text) return text;
  }
  const id = el.id && doc.querySelector(`label[for="${CSS.escape(el.id)}"]`);
  if (id && clean(id.textContent)) return clean(id.textContent);
  return clean(el.getAttribute && el.getAttribute('placeholder'))
    || el.getAttribute?.('type') || el.tagName.toLowerCase();
}

/**
 * The whole document's visible text in reading order, as the
 * accessibility tree sees it: headings, buttons, links and form labels
 * marked, hidden parts and password/hidden fields left out, no input
 * value emitted. Returns {text, truncated}.
 */
export function readPage(doc = document) {
  const win = doc.defaultView;
  const parts = [];

  const walk = (node) => {
    if (node.nodeType === 3) {
      const t = node.data.replace(/\s+/g, ' ');
      if (t.trim()) parts.push(t);
      return;
    }
    if (node.nodeType !== 1) return;
    const el = node;
    const tag = el.tagName.toUpperCase();
    if (SKIP_TAGS.has(tag) || excluded(el, win)) return;
    const role = (el.getAttribute('role') || '').toLowerCase();

    if (tag === 'INPUT') {
      const type = (el.getAttribute('type') || 'text').toLowerCase();
      if (type === 'password' || type === 'hidden') return;
      parts.push(`\n[input] ${inputName(el, doc)}\n`);
      return;
    }
    if (tag === 'TEXTAREA' || tag === 'SELECT') {
      parts.push(`\n[input] ${inputName(el, doc)}\n`);
      return;
    }
    if (tag === 'IMG') {
      const name = named(el, doc);
      if (name) parts.push(`\n[image] ${name}\n`);
      return;
    }
    const heading = /^H[1-6]$/.test(tag) ? Number(tag[1])
      : role === 'heading' ? Number(el.getAttribute('aria-level')) || 2 : 0;
    if (heading) {
      const name = named(el, doc) || clean(el.textContent);
      parts.push(`\n${'#'.repeat(Math.min(6, heading))} ${name}\n`);
      return;
    }
    const mark = (tag === 'BUTTON' || role === 'button') ? 'button'
      : (tag === 'A' && el.hasAttribute('href')) || role === 'link' ? 'link'
      : tag === 'LABEL' ? 'label' : null;
    if (mark) {
      const name = named(el, doc) || clean(el.textContent);
      if (name) {
        parts.push(`\n[${mark}] ${name}\n`);
        return;
      }
    }
    const block = BLOCK_TAGS.has(tag);
    if (block) parts.push('\n');
    for (const child of el.childNodes) walk(child);
    if (block) parts.push('\n');
  };

  walk(doc.body);
  let text = parts.join('').replace(/[ \t]+/g, ' ')
    .replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  let truncated = false;
  if (text.length > MAX_READ_CHARS) {
    text = text.slice(0, MAX_READ_CHARS).trimEnd() + CUT_MARKER;
    truncated = true;
  }
  return { text, truncated };
}

/** What one read sends the server about this tab (mirrors shotBody). */
export function readBody(read, doc) {
  const win = doc.defaultView;
  return {
    text: read.text,
    truncated: read.truncated,
    page: win.location.pathname + win.location.search,
    device: deviceOf(win),
    hidden: doc.visibilityState === 'hidden',
    title: doc.title,
    width: win.innerWidth,
    height: win.innerHeight,
  };
}

const failed = (why) => ({ status: 'failed', say: `I couldn't read the page: ${why}.` });

/**
 * The read_page client tool: the text of the whole page in view. When
 * the app reports which tab is used (data-look-tabs), the tab used last
 * is asked first (kind: read); this tab reads itself as fallback.
 */
export async function readPageTool(params = {}, { fetchFn = fetch, doc = document, timeoutMs = READ_TIMEOUT_MS } = {}) {
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), timeoutMs);
  const post = async (url, body) => {
    const r = await fetchFn(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: stop.signal,
    });
    let out = null;
    try { out = await r.json(); } catch (_) { out = null; }
    return { r, out };
  };
  try {
    let silent = false;
    const tab = doc.documentElement.dataset.lookTab;
    if (tab) {
      try {
        const { r, out } = await post('/voice/look/other', { kind: 'read', tab });
        if (r.ok && out && out.status) return out;
        silent = !!(out && out.silent);
      } catch (_) { /* this tab is read instead */ }
      if (stop.signal.aborted) return failed('it took too long');
    }
    let read;
    try {
      read = readPage(doc);
    } catch (_) {
      return failed('the page could not be read');
    }
    const body = { ...readBody(read, doc), ...(silent ? { other_silent: true } : {}) };
    const { r, out } = await post('/voice/look/read', body);
    if (r.status === 403) return { status: 'unavailable' };
    if (!r.ok || !out || !out.status) return failed('the server did not answer');
    return out;
  } catch (_) {
    return failed(stop.signal.aborted ? 'it took too long' : 'the server could not be reached');
  } finally {
    clearTimeout(timer);
  }
}