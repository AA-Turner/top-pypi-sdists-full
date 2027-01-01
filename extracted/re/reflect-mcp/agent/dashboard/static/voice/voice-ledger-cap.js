/* @scry.entry
id: code.voice-ledger-cap-js~1654fa17
kind: code
status: active
weight: 0.7
tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:list-reflect-asks", "list_reflect_asks", "scope:dashboard", "dashboard", "size-cap", "413"]
summary: >
  The page-side twin of the size cap of the Overseer's list_reflect_asks answer: at most 20,000
  characters of JSON however many asks the call has. A list holds compact
  entries (running asks first, then unread, then newest), each result cut
  to 200 characters, with total, shown and next_offset when asks are left
  out; ask_id gives one ask's whole result in parts of 12,000 characters
  (result_offset pages on). The summary says what was cut. A cut result is
  not counted as given. Also: 413, response exceeds maximum allowed size,
  ledger too large, cap_ledger, LEDGER_MAX_CHARS, resultTruncated,
  next_offset, ask_id, result_offset, voice provider tool response limit,
  ElevenLabs webhook, Gemini Live client tool.
  Same shaping as voice_ledger_cap.py, for calls whose tools run in the page (Gemini Live).
rationale: >
  A call with dozens of asks made the unbounded ledger answer megabytes
  long and the voice provider refused it with 413 (bug 2026-12-21), so the
  Overseer could not read any ask. The cap keeps every answer small and
  keeps every ask reachable by id.
applies: >
  changing list_reflect_asks, changing what the Overseer is told about
  asks, debugging a tool-response size error, adding a field to the ask
  ledger entry
seeded_questions:
  - "Why did list_reflect_asks fail with 413?"
  - "How big can the list_reflect_asks answer be?"
  - "How does the Overseer read one ask's whole result?"
  - "list_reflect_asks ask_id offset result_offset"
  - "voice ledger size cap"
@scry.entry.end */
/**
 * The size cap of the list_reflect_asks answer, for a call whose tools
 * run in the page (Gemini Live, or ElevenLabs without server tools).
 * The same shaping as voice_ledger_cap.py; change both together. See
 * that file for why: a long call's ledger was megabytes, and the voice
 * provider refused it.
 *
 * A list answer holds compact entries (running asks first, then unread
 * ones, then the newest, as many as fit), each result cut to
 * LIST_RESULT_MAX characters. `ask_id` answers one ask with its whole
 * result in parts of DETAIL_RESULT_MAX characters (`result_offset`).
 * The summary says what was cut and how to get the rest.
 */
export const LEDGER_MAX_CHARS = 20000;
export const LIST_RESULT_MAX = 200;
export const LIST_REQUEST_MAX = 120;
export const LIST_ADDENDA_MAX = 5;
export const DETAIL_RESULT_MAX = 12000;
export const DETAIL_ADDENDA_MAX = 20;
const NOTE_RESERVE = 700;

const _enc = new TextEncoder();
/** Bytes of a string on the wire (UTF-8). */
const size = s => _enc.encode(s).length;

function clip(text, limit) {
  const t = String(text == null ? '' : text);
  return t.length <= limit ? [t, false] : [t.slice(0, limit - 3) + '...', true];
}

function toInt(v) {
  const n = Math.floor(Number(v));
  return Number.isFinite(n) && n > 0 ? n : 0;
}

function ts(a) {
  const t = Date.parse(a.startedAt || '');
  return Number.isFinite(t) ? t : 0;
}

function compact(e) {
  const out = { ...e };
  delete out.addenda;
  const [req, reqCut] = clip(e.request, LIST_REQUEST_MAX);
  out.request = req;
  if (reqCut) out.requestChars = String(e.request || '').length;
  if (e.title) out.title = clip(e.title, 120)[0];
  if (typeof e.result === 'string' && e.result) {
    const [res, cut] = clip(e.result, LIST_RESULT_MAX);
    out.result = res;
    if (cut) {
      out.resultTruncated = true;
      out.resultChars = e.result.length;
    }
  }
  return out;
}

function compactAsk(a, addendaMax) {
  const out = compact(a);
  const added = a.addenda || [];
  if (added.length) {
    const keep = added.slice(-addendaMax);
    out.addenda = keep.map(compact);
    if (added.length > keep.length) out.addendaOmitted = added.length - keep.length;
  }
  return out;
}

function priority(a) {
  if (a.status === 'pending') return 0;
  return a.readState === 'unread' ? 1 : 2;
}

function byPriority(x, y) {
  return priority(x) - priority(y) || ts(y) - ts(x)
    || String(x.id).localeCompare(String(y.id));
}

function anyCut(entries) {
  return entries.some(e => [e, ...(e.addenda || [])]
    .some(x => x.resultTruncated || x.requestChars));
}

function find(asks, id) {
  for (const a of asks) {
    if (String(a.id) === id) return a;
    for (const ad of (a.addenda || [])) if (String(ad.id) === id) return ad;
  }
  return null;
}

function cleanId(v) {
  return String(v == null ? '' : v).trim().replace(/^[\[\]"']+|[\[\]"']+$/g, '')
    .trim().toLowerCase();
}

/**
 * The answer of list_reflect_asks for `asks`: {asks, summary, total,
 * shown, next_offset?}. `deps` = {summary(asks), readWords(a), cut(s)},
 * the page's own ledger wording.
 */
export function capLedger(asks, params, deps, maxChars = LEDGER_MAX_CHARS) {
  const p = params && typeof params === 'object' ? params : {};
  const id = cleanId(p.ask_id);
  if (id) return detail(asks, id, toInt(p.result_offset), deps);
  const offset = toInt(p.offset);
  const order = [...asks].sort(byPriority).slice(offset);
  const chosen = [];
  let used = NOTE_RESERVE;
  for (const a of order) {
    const c = compactAsk(a, LIST_ADDENDA_MAX);
    const cost = size(JSON.stringify(c)) + size(deps.summary([c])) + 4;
    if (chosen.length && used + cost > maxChars) break;
    chosen.push(c);
    used += cost;
  }
  chosen.sort((x, y) => ts(x) - ts(y) || String(x.id).localeCompare(String(y.id)));
  const total = asks.length;
  const out = { asks: chosen };
  const lines = [deps.summary(chosen)];
  const notes = [];
  const nxt = offset + chosen.length;
  if (chosen.length < total) {
    out.total = total;
    out.shown = chosen.length;
    notes.push(`Showing ${chosen.length} of ${total} asks: running ones first, `
      + 'then unread ones, then the newest.');
    if (nxt < total) {
      out.next_offset = nxt;
      notes.push(`${total - nxt} more are not shown: call list_reflect_asks `
        + `with offset=${nxt} for the next ones.`);
    }
  }
  if (anyCut(chosen)) {
    notes.push('A result or request that ends in ... is cut: call '
      + 'list_reflect_asks with ask_id for the whole of it.');
  }
  if (notes.length) lines.push(notes.join(' '));
  out.summary = lines.join('\n');
  return out;
}

function detail(asks, id, resultOffset, deps) {
  const target = find(asks, id);
  if (!target) {
    return {
      asks: [], total: asks.length, shown: 0,
      summary: `No ask with id ${id} in this call's list. Call `
        + 'list_reflect_asks without ask_id to see the asks.',
    };
  }
  const entry = compactAsk(target, DETAIL_ADDENDA_MAX);
  entry.request = String(target.request || '');
  delete entry.requestChars;
  delete entry.resultTruncated;
  delete entry.resultChars;
  const res = target.result;
  let where = '';
  if (typeof res === 'string' && res) {
    const part = res.slice(resultOffset, resultOffset + DETAIL_RESULT_MAX);
    entry.result = part;
    const end = resultOffset + part.length;
    if (resultOffset) entry.resultOffset = resultOffset;
    if (end < res.length) {
      entry.resultTruncated = true;
      entry.resultChars = res.length;
      entry.nextResultOffset = end;
      where = ` Characters ${resultOffset} to ${end} of ${res.length} are in `
        + `the result. For the rest call list_reflect_asks with ask_id=${id} `
        + `and result_offset=${end}.`;
    } else {
      where = ' The whole of the result is in the answer.';
    }
  }
  const line = `[${target.id}] ${deps.readWords(target)}`
    + `"${deps.cut(String(target.request || ''))}"`;
  return {
    asks: [entry], total: asks.length, shown: 1,
    summary: `${line} -> ${target.status}.${where}`,
  };
}

/** Ids of the asks and addenda whose finished result was given whole. */
export function givenIds(asks) {
  const out = [];
  for (const a of asks) {
    for (const e of [a, ...(a.addenda || [])]) {
      if (e.status !== 'pending' && e.result && !e.resultTruncated) out.push(e.id);
    }
  }
  return out;
}
