// @scry.entry
// id: code.voice-page-capture~9265d62f
// kind: code
// status: active
// weight: 0.7
// tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:screenshot", "screenshot", "look-at-page", "scope:dashboard", "dashboard"]
// summary: >
//   Paints the part of the dashboard tab that is on screen onto a canvas,
//   from each element's real rectangle, and returns JPEG images plus a list
//   of what could not be captured (other sites' images, frames it may not
//   read, video). Then posts them with the originator's question to POST
//   /voice/look, which has a vision model describe them (look_at_page
//   tool, weblab voice-look-at-page). When the originator used another tab
//   or device last, that tab sends its own capture instead
//   (voice_look_tabs.py, lib/look-tab.ts). No permission prompt, works on iPhone
//   Safari (no screen share, no SVG foreignObject). Also: screenshot of the
//   page, DOM to image, look at the page, what's on the page, capture
//   viewport, tainted canvas, masked password field, lookAtPageTool,
//   deviceOf (exported, shared with voice-page-read.js).
// rationale: >
//   Screen-share capture asks every time and does not work on iPhone
//   Safari; drawing from client rects keeps inner scroll, sticky and fixed
//   positions as the eye sees them.
// applies: changing what look_at_page sees, a missing or wrong part in a page description, adding an element type to the capture
// seeded_questions:
//   - "How does the Overseer take a screenshot of the dashboard?"
//   - "Why is something missing from the look_at_page description?"
//   - "look_at_page capture password masked"
// @scry.entry.end

// Long edge of one image, and the most images one look sends. The model
// shrinks anything larger, so a wide screen goes as tiles.
const TILE = 1568;
const MAX_TILES = 3;
const MIN_SCALE = 0.75;
// The most elements and words that are drawn: what is on screen, so a
// long list that is scrolled away does not use it up.
const MAX_ELEMENTS = 20000;
// The most elements looked at, on screen or not.
const MAX_VISITS = 200000;
const MAX_SVGS = 300;
export const LOOK_TIMEOUT_MS = 18000;

const SECRET_NAME = /pass|secret|token|api.?key|otp|one-time/i;

function intersect(a, b) {
  const x = Math.max(a.x, b.x);
  const y = Math.max(a.y, b.y);
  return { x, y, w: Math.min(a.x + a.w, b.x + b.w) - x, h: Math.min(a.y + a.h, b.y + b.h) - y };
}
const empty = (r) => r.w <= 0 || r.h <= 0;
const overlaps = (r, clip) => !empty(intersect({ x: r.left, y: r.top, w: r.width, h: r.height }, clip));
// Alpha 0 only: rgb(0, 0, 0) is black.
const visibleColor = (c) => !!c && c !== 'transparent' && !/(^rgba\([^)]*,\s*0\)$)|(\/\s*0%?\)$)/.test(c);

function hostOf(url, base) {
  try { return new URL(url, base).host || 'another site'; } catch (_) { return 'another site'; }
}

// True when the canvas may still be read after drawing ``source``.
function drawable(source) {
  try {
    const c = document.createElement('canvas');
    c.width = c.height = 1;
    const g = c.getContext('2d');
    g.drawImage(source, 0, 0, 1, 1);
    g.getImageData(0, 0, 1, 1);
    return true;
  } catch (_) { return false; }
}

function placeholder(ctx, r, label) {
  ctx.fillStyle = '#d0d0d0';
  ctx.fillRect(r.left, r.top, r.width, r.height);
  ctx.strokeStyle = '#666';
  ctx.strokeRect(r.left, r.top, r.width, r.height);
  ctx.fillStyle = '#000';
  ctx.font = '12px sans-serif';
  ctx.textBaseline = 'top';
  ctx.fillText(`not captured: ${label}`, r.left + 4, r.top + 4, Math.max(0, r.width - 8));
}

// An inline icon or chart as an image: its computed paint is written onto
// a copy, since class styles do not travel with serialized SVG.
function svgImage(el, r) {
  const copy = el.cloneNode(true);
  const from = [el, ...el.querySelectorAll('*')].slice(0, 400);
  const to = [copy, ...copy.querySelectorAll('*')];
  from.forEach((node, i) => {
    const cs = node.ownerDocument.defaultView.getComputedStyle(node);
    for (const p of ['fill', 'stroke', 'stroke-width', 'opacity', 'color', 'font-size', 'font-family', 'display', 'visibility']) {
      to[i].style.setProperty(p, cs.getPropertyValue(p));
    }
  });
  copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  copy.setAttribute('width', String(r.width));
  copy.setAttribute('height', String(r.height));
  const url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copy));
  return new Promise((resolve) => {
    const img = new Image();
    const done = (ok) => resolve(ok ? img : null);
    img.onload = () => done(true);
    img.onerror = () => done(false);
    setTimeout(() => done(false), 1000);
    img.src = url;
  });
}

function fieldText(el, cs) {
  const tag = el.tagName;
  if (tag === 'SELECT') return { text: el.selectedOptions[0] ? el.selectedOptions[0].text : '' };
  if (el.type === 'checkbox' || el.type === 'radio') return { text: el.checked ? '[x]' : '[ ]' };
  if (el.type === 'hidden' || el.type === 'file') return { text: '' };
  if (!el.value) return { text: el.placeholder || '', faded: true };
  // A masked field draws its own dots; its real text is transparent.
  const fill = cs.webkitTextFillColor || cs.color;
  if (!visibleColor(cs.color) || !visibleColor(fill)) return { text: '' };
  const hints = `${el.type} ${el.name} ${el.id} ${el.autocomplete || ''}`;
  if (el.type === 'password' || SECRET_NAME.test(hints)) return { text: '••••••' };
  return { text: el.value.slice(0, 2000) };
}

const fontOf = (cs) => `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
const cased = (s, cs) => (cs.textTransform === 'uppercase' ? s.toUpperCase() : s);

// Paint order as CSS stacks it. A layer is the path of stacking contexts
// an element sits in, three numbers each: z-index, 1, page order. A
// context's own content (the shorter path) is z 0 below its z 0 children,
// so a z-index only counts inside its parent's context.
function byLayer(a, b) {
  const n = Math.max(a.layer.length, b.layer.length);
  for (let i = 0; i < n; i++) {
    const d = (a.layer[i] || 0) - (b.layer[i] || 0);
    if (d) return d;
  }
  return 0;
}

/**
 * What is on screen, as drawing steps. Returns {ops, texts, missing}:
 * ops = [{layer, clip, draw(ctx)}], texts = the words that will be drawn.
 */
export async function collectPage(doc = document) {
  const win = doc.defaultView;
  const view = { x: 0, y: 0, w: win.innerWidth, h: win.innerHeight };
  const ops = [];
  const texts = [];
  const missing = [];
  let count = 0;
  let visits = 0;
  let svgs = 0;
  let contexts = 0;
  const miss = (label) => { if (!missing.includes(label) && missing.length < 30) missing.push(label); };

  async function walk(el, clip, layer, at, visibleView) {
    if (++visits > MAX_VISITS || count > MAX_ELEMENTS) { miss('the end of a very long page'); return; }
    const w = el.ownerDocument.defaultView;
    const cs = w.getComputedStyle(el);
    if (cs.display === 'none' || Number(cs.opacity) === 0) return;
    const raw = el.getBoundingClientRect();
    const r = { left: raw.left + at.x, top: raw.top + at.y, width: raw.width, height: raw.height };
    let z = layer;
    let own = clip;
    if (cs.position === 'fixed') own = visibleView;
    const indexed = cs.position !== 'static' && cs.zIndex !== 'auto';
    if (indexed || cs.position === 'fixed' || cs.position === 'sticky') {
      z = [...layer, indexed ? Number(cs.zIndex) || 0 : 0, 1, ++contexts];
    }
    if (empty(own)) return;
    const shown = cs.visibility !== 'hidden' && overlaps(r, own) && !empty(own);
    const add = (draw, c = own) => ops.push({ layer: z, clip: c, draw });
    if (shown) count++;

    if (shown) {
      if (visibleColor(cs.backgroundColor)) {
        const bg = cs.backgroundColor;
        add((ctx) => { ctx.fillStyle = bg; ctx.fillRect(r.left, r.top, r.width, r.height); });
      }
      for (const [side, x, y, bw, bh] of [['Top', 0, 0, 1, 0], ['Bottom', 0, 1, 1, 0], ['Left', 0, 0, 0, 1], ['Right', 1, 0, 0, 1]]) {
        const size = parseFloat(cs[`border${side}Width`]) || 0;
        const color = cs[`border${side}Color`];
        if (!size || cs[`border${side}Style`] === 'none' || !visibleColor(color)) continue;
        add((ctx) => {
          ctx.fillStyle = color;
          ctx.fillRect(r.left + x * (r.width - size), r.top + y * (r.height - size), bw ? r.width : size, bh ? r.height : size);
        });
      }
    }

    const tag = el.tagName.toUpperCase();
    if (tag === 'IFRAME' || tag === 'FRAME') {
      if (!shown) return;
      let inner = null;
      try { inner = el.contentDocument; } catch (_) { inner = null; }
      if (inner && inner.body) {
        const box = intersect(own, { x: r.left, y: r.top, w: r.width, h: r.height });
        await walk(inner.body, box, z, { x: r.left + el.clientLeft, y: r.top + el.clientTop }, box);
      } else {
        const label = `frame "${el.title || el.name || hostOf(el.src, doc.baseURI)}"`;
        miss(label);
        add((ctx) => placeholder(ctx, r, label));
      }
      return;
    }
    if (tag === 'VIDEO' || tag === 'OBJECT' || tag === 'EMBED') {
      if (!shown) return;
      const label = tag === 'VIDEO' ? 'video' : 'embedded content';
      miss(label);
      add((ctx) => placeholder(ctx, r, label));
      return;
    }
    if (tag === 'IMG' || tag === 'CANVAS') {
      if (!shown) return;
      const ready = tag === 'CANVAS' ? el.width > 0 : el.complete && el.naturalWidth > 0;
      if (ready && drawable(el)) {
        add((ctx) => ctx.drawImage(el, r.left, r.top, r.width, r.height));
      } else {
        const src = el.currentSrc || el.src || '';
        const where = tag === 'CANVAS' ? 'drawing' : ready ? `image from ${hostOf(src, doc.baseURI)}` : 'image not loaded';
        const label = el.alt ? `${where} ("${el.alt}")` : where;
        miss(label);
        add((ctx) => placeholder(ctx, r, label));
      }
      return;
    }
    if (tag === 'SVG') {
      if (!shown || svgs++ >= MAX_SVGS) return;
      const img = await svgImage(el, r);
      if (img && drawable(img)) add((ctx) => ctx.drawImage(img, r.left, r.top, r.width, r.height));
      return;
    }
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
      if (!shown) return;
      const field = fieldText(el, cs);
      if (!field.text) return;
      texts.push(field.text);
      const font = fontOf(cs);
      const color = field.faded || !visibleColor(cs.color) ? '#888' : cs.color;
      const pad = parseFloat(cs.paddingLeft) || 0;
      const size = parseFloat(cs.fontSize) || 12;
      const lines = tag === 'TEXTAREA' ? field.text.split('\n').slice(0, 40) : [field.text];
      add((ctx) => {
        ctx.font = font;
        ctx.fillStyle = color;
        ctx.textBaseline = 'middle';
        lines.forEach((line, i) => {
          const y = tag === 'TEXTAREA' ? r.top + size + i * size * 1.4 : r.top + r.height / 2;
          ctx.fillText(line, r.left + pad, y);
        });
      }, intersect(own, { x: r.left, y: r.top, w: r.width, h: r.height }));
      return;
    }

    const clips = cs.overflowX !== 'visible' || cs.overflowY !== 'visible';
    // The page's own scroll is not a clip: html and body reach past it.
    const root = el === el.ownerDocument.body || el === el.ownerDocument.documentElement;
    const inside = clips && !root ? intersect(own, { x: r.left, y: r.top, w: r.width, h: r.height }) : own;
    const range = el.ownerDocument.createRange();
    for (const node of el.childNodes) {
      if (node.nodeType === 1) {
        await walk(node, inside, z, at, visibleView);
      } else if (node.nodeType === 3 && cs.visibility !== 'hidden' && !empty(inside)) {
        drawText(node, range, cs, inside, at, z);
      }
    }
    if (el.shadowRoot) {
      for (const child of el.shadowRoot.children) await walk(child, inside, z, at, visibleView);
    }
  }

  function drawText(node, range, cs, clip, at, layer) {
    if (!visibleColor(cs.color)) return;
    const font = fontOf(cs);
    const color = cs.color;
    // Text that is wholly off screen is passed over without measuring
    // each of its words.
    range.selectNodeContents(node);
    const whole = range.getBoundingClientRect();
    if (!overlaps({ left: whole.left + at.x, top: whole.top + at.y, width: whole.width, height: whole.height }, clip)) return;
    const word = /\S+/g;
    let m;
    while ((m = word.exec(node.data)) !== null) {
      range.setStart(node, m.index);
      range.setEnd(node, m.index + m[0].length);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const b = rects[0];
      const r = { left: b.left + at.x, top: b.top + at.y, width: b.width, height: b.height };
      if (!r.width || !overlaps(r, clip)) continue;
      if (++count > MAX_ELEMENTS * 2) { miss('the end of a very long page'); return; }
      const text = cased(m[0], cs);
      // A word broken over lines is drawn once, at its full width.
      const width = rects.length > 1 ? undefined : r.width;
      texts.push(text);
      ops.push({
        layer,
        clip,
        draw: (ctx) => {
          ctx.font = font;
          ctx.fillStyle = color;
          ctx.textBaseline = 'middle';
          ctx.fillText(text, r.left, r.top + r.height / 2, width);
        },
      });
    }
  }

  await walk(doc.body, view, [], { x: 0, y: 0 }, view);
  return { ops, texts, missing, width: view.w, height: view.h };
}

/** The screen as JPEG data URLs: {images, missing, width, height}. */
export async function capturePage(doc = document) {
  const { ops, missing, width, height } = await collectPage(doc);
  const win = doc.defaultView;
  const long = Math.max(width, height);
  const scale = Math.min(2, Math.max(TILE / long, Math.min(MIN_SCALE, (TILE * MAX_TILES) / long)));
  const canvas = doc.createElement('canvas');
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  const ctx = canvas.getContext('2d');
  const rootBg = [doc.body, doc.documentElement]
    .map((el) => win.getComputedStyle(el).backgroundColor).find(visibleColor);
  ctx.fillStyle = rootBg || '#ffffff';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.scale(scale, scale);
  // Stable sort: page order within one context.
  for (const op of [...ops].sort(byLayer)) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(op.clip.x, op.clip.y, op.clip.w, op.clip.h);
    ctx.clip();
    try { op.draw(ctx); } catch (_) { /* one element that cannot be drawn */ }
    ctx.restore();
  }
  const wide = canvas.width >= canvas.height;
  const tiles = Math.min(MAX_TILES, Math.max(1, Math.ceil(Math.max(canvas.width, canvas.height) / TILE - 0.01)));
  const images = [];
  for (let i = 0; i < tiles; i++) {
    const part = doc.createElement('canvas');
    part.width = wide ? Math.ceil(canvas.width / tiles) : canvas.width;
    part.height = wide ? canvas.height : Math.ceil(canvas.height / tiles);
    part.getContext('2d').drawImage(canvas, wide ? -i * part.width : 0, wide ? 0 : -i * part.height);
    images.push(part.toDataURL('image/jpeg', 0.82));
  }
  return { images, missing, width, height };
}

/** What kind of screen this tab is on, in words to say. */
export function deviceOf(win) {
  const ua = (win.navigator && win.navigator.userAgent) || '';
  if (/iPhone|Android.+Mobile/.test(ua)) return 'phone';
  if (/iPad|Android/.test(ua)) return 'tablet';
  return 'computer';
}

const failed = (why) => ({ status: 'failed', say: `I couldn't look at the page: ${why}.` });

/** What one capture sends the server about this tab. */
export function shotBody(shot, doc) {
  return {
    images: shot.images,
    missing: shot.missing,
    page: doc.defaultView.location.pathname + doc.defaultView.location.search,
    device: deviceOf(doc.defaultView),
    hidden: doc.visibilityState === 'hidden',
    tiles: shot.images.length,
    title: doc.title,
    width: shot.width,
    height: shot.height,
  };
}

/**
 * The look_at_page client tool: capture the screen, have the server
 * describe it, and answer {status, description, missing}. When the app
 * reports which tab is used (data-look-tabs), the server is first asked for
 * the tab used last, which sends its own capture when it is not this one.
 * A server that does not answer is given up on after ``timeoutMs``, for
 * both together.
 */
export async function lookAtPageTool(params = {}, { fetchFn = fetch, doc = document, timeoutMs = LOOK_TIMEOUT_MS } = {}) {
  const question = String((params || {}).question || '');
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
        const { r, out } = await post('/voice/look/other', { question, tab });
        if (r.ok && out && out.status) return out;
        silent = !!(out && out.silent);
      } catch (_) { /* this tab is looked at instead */ }
      if (stop.signal.aborted) return failed('it took too long');
    }
    let shot;
    try {
      shot = await capturePage(doc);
    } catch (_) {
      return failed('the screen could not be drawn');
    }
    const body = { question, ...shotBody(shot, doc), ...(silent ? { other_silent: true } : {}) };
    const { r, out } = await post('/voice/look', body);
    if (r.status === 403) return { status: 'unavailable' };
    if (!r.ok || !out || !out.status) return failed('the server did not answer');
    return out;
  } catch (_) {
    return failed(stop.signal.aborted ? 'it took too long' : 'the server could not be reached');
  } finally {
    clearTimeout(timer);
  }
}

const IMAGE_LINE = /Attached \(drop \d{4,8}\): [^\n]*\.(png|jpe?g|gif|webp|heic|heif|bmp)\b/i;

/** True when `text` carries an image file and this page is on the weblab
 *  voice-look-at-page (<html data-look-tabs="T1">): the typed line then
 *  waits for the image's description (voice_images.py). */
export function hasAttachedImage(text, doc = globalThis.document) {
  return doc?.documentElement?.getAttribute?.('data-look-tabs') === 'T1'
    && IMAGE_LINE.test(String(text || ''));
}
