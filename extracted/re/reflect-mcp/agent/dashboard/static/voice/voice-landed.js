/* @scry.entry
id: code.voice-landed-cue~e67e1874
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:overseer", "overseer", "landed-cue", "wake-monitoring", "scope:dashboard", "dashboard"]
summary: >
  /voice landed-report cue (unit U4 of design.overseer-wake-monitoring,
  mock 2 "transcript rows"). Builds one muted transcript row per report
  a track sent the originator, and one closed <details> rollup for the
  session-start seed. Rows are silent: no sound, no spoken turn, no
  user message. Knows the feed item shape; has no provider call, fetch or
  session code. Also: voice-landed.js, renderLanded, buildLandedRow,
  buildRollup, landed row, needs you tag, reports landed rollup,
  Overseer background notes, transcript cue, voice feed onItems.
rationale: >
  Gives the originator a visible, quiet record in the /voice transcript
  of each report the Overseer was told about, without interrupting the
  conversation.
applies: changing the /voice landed cue, rendering voice feed items, debugging landed rows or the rollup, styling tx-landed rows
seeded_questions:
  - "How does /voice show that a report landed?"
  - "voice landed row rollup renderLanded"
  - "Where is the needs you tag on the voice transcript built?"
@scry.entry.end */
// @scry.bind voice-landed-implements-d7~16b76387 design.overseer-wake-monitoring~c7cb7964#D7 U4 landed cue, mock 2

/**
 * voice-landed.js — landed-report cue for the /voice transcript.
 *
 * Exports:
 *   renderLanded(items, meta)        — feed onItems callback; appends rows
 *   buildLandedRow(item)             — one live row element
 *   buildRollup(items, opts)         — seed rollup <details> element
 *
 * Item shape (from GET /voice/feed):
 *   { id, at, track, kind, needs_originator, subject, summary, path }
 * meta: { isSeed, windowHours, earlierCount }
 */

import { appendElement } from './voice-transcript.js';
import { formatLocalTime } from './voice-feed.js';

const SVG_NS = 'http://www.w3.org/2000/svg';

/** Lucide "inbox" icon, 13px, matching the approved mock. */
function _inboxIcon() {
  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.setAttribute('width', '13');
  svg.setAttribute('height', '13');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('aria-hidden', 'true');
  const pl = document.createElementNS(SVG_NS, 'polyline');
  pl.setAttribute('points', '22 12 16 12 14 15 10 15 8 12 2 12');
  const path = document.createElementNS(SVG_NS, 'path');
  path.setAttribute('d',
    'M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89' +
    'A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z');
  svg.appendChild(pl);
  svg.appendChild(path);
  return svg;
}

/** Lucide "chevron-down" icon, rotated by CSS when the rollup is open. */
function _chevronIcon() {
  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.setAttribute('class', 'chev');
  svg.setAttribute('width', '13');
  svg.setAttribute('height', '13');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS(SVG_NS, 'path');
  path.setAttribute('d', 'm6 9 6 6 6-6');
  svg.appendChild(path);
  return svg;
}

function _span(className, text) {
  const el = document.createElement('span');
  if (className) el.className = className;
  el.textContent = text;
  return el;
}

function _needsTag() {
  return _span('needs-tag', '· needs you');
}

/** One live landed row: icon, "Landed · track · time", subject below. */
export function buildLandedRow(item) {
  const row = document.createElement('div');
  row.className = 'tx-row tx-landed' + (item.needs_originator ? ' needs' : '');
  row.dataset.landedId = item.id || '';

  const label = document.createElement('span');
  label.className = 'tx-label';
  label.appendChild(_inboxIcon());
  label.appendChild(document.createTextNode(
    `Landed · ${item.track} · ${formatLocalTime(item.at)}`));
  if (item.needs_originator) label.appendChild(_needsTag());

  row.appendChild(label);
  row.appendChild(_span('subject', item.subject || ''));
  return row;
}

function _plural(n, one, many) {
  return `${n} ${n === 1 ? one : many}`;
}

/**
 * Seed rollup: a closed <details> whose label counts every report in
 * the window (items.length + earlierCount). Opened, it lists the items
 * oldest first, after a muted "N earlier not shown" line if any.
 */
export function buildRollup(items, { windowHours = 6, earlierCount = 0 } = {}) {
  const det = document.createElement('details');
  det.className = 'tx-row tx-landed tx-rollup';

  const total = items.length + (earlierCount || 0);
  const summary = document.createElement('summary');
  summary.appendChild(_inboxIcon());
  summary.appendChild(document.createTextNode(
    `${_plural(total, 'report', 'reports')} landed in the last ` +
    `${_plural(windowHours, 'hour', 'hours')}`));
  summary.appendChild(_chevronIcon());
  det.appendChild(summary);

  if (earlierCount > 0) {
    det.appendChild(_span('rollup-earlier', `${earlierCount} earlier not shown`));
  }
  for (const item of items) {
    const el = document.createElement('div');
    el.className = 'rollup-item' + (item.needs_originator ? ' needs' : '');
    const who = _span('who', `${item.track} · ${formatLocalTime(item.at)}`);
    if (item.needs_originator) {
      who.appendChild(document.createTextNode(' '));
      who.appendChild(_needsTag());
    }
    el.appendChild(who);
    el.appendChild(_span('subject', item.subject || ''));
    det.appendChild(el);
  }
  return det;
}

/**
 * Feed onItems callback. Called once per poll that returned at least
 * one new item; items are oldest first. A seed becomes one rollup, a
 * live batch becomes one row per item. Never speaks, never plays audio.
 */
export function renderLanded(items, meta = {}) {
  if (!items || items.length === 0) return;
  if (meta.isSeed) {
    appendElement(buildRollup(items, {
      windowHours: meta.windowHours ?? 6,
      earlierCount: meta.earlierCount ?? 0,
    }));
    return;
  }
  for (const item of items) appendElement(buildLandedRow(item));
}
