/* <!-- @scry.entry
id: code.voice-go-to-match~eca794bd
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:navigation", "navigation", "topic:weblab", "weblab", "voice-go-to", "go-to", "scope:dashboard", "dashboard"]
summary: >
  The exact-phrase matcher of the voice "go to <page>" feature (weblab
  voice-go-to). matchGo(text, pages) is the wider matcher for the closed
  verb list to, open, show, filter, clear, close, next, previous, retry (go try again), reload; it
  returns {verb, rest, page?} and is not yet called by the live listener
  (Threads MVP T2). matchGoTo(text, pages) takes one transcribed line of the
  originator and returns {page, rest} when the line starts with "go to"
  (or "goto", "go-to") followed by the name of a known page, or null.
  Leading filler (ok, hey, please, and, so) and an article (the, my) are
  allowed, and a trailing "page", "screen" or "tab" after the name is
  dropped. rest is whatever follows the page name, kept for the page
  actions that come later ("go to tracks and filter for architect"
  gives page tracks, rest "filter for architect"). "go to the store"
  matches no page and returns null. Pure functions, no DOM, so the
  engine and the tests share it. Also: matchGo, go open, go show, go filter, go ahead excluded, go verbs, go to threads, goto inbox,
  trigger phrase, exact phrase listener, spoken page name, loose
  phrasing, page names for voice, leftover words, rest of the request.
rationale: >
  The originator wants "go to <page>" said mid-call to open the page at
  once, with no Overseer turn, and not to fire on ordinary sentences.
  A pure matcher keeps that rule testable apart from the browser.
applies: >
  changing which spoken phrases open a dashboard page, adding a page to
  the voice go-to list, passing the words after a page name to a page
  action
seeded_questions:
  - "How does the go to phrase match?"
  - "Why does go to the store not open a page?"
  - "Where are the words after the page name kept?"
  - "voice go to listener matchGoTo"
@scry.entry.end --> */
// A page is {key, names: [spoken names]}. Names are compared in lower
// case with punctuation turned into spaces, longest name first, so
// "action items" wins over a shorter name that starts the same way.

// The words that may come before "go to": "ok go to threads".
const FILLER = '(?:(?:ok|okay|hey|please|and|so|now|um|uh|alright|right)\\b[\\s,.!?-]*)*';
// "go back to inbox" names a page, so it opens it like "go to inbox" (matchGoBack leaves it alone).
const LEAD = new RegExp('^' + FILLER + 'go[\\s-]*(?:back\\s+)?to\\b[\\s,:-]*');
// "go <verb> <rest>" for the verbs other than "to" (matchGo).
const GO_VERB = new RegExp(
  '^' + FILLER + 'go\\s+(open|expand|collapse|select|preview|click|press|choose|pick|tap|hit|show|filter|clear|close|next|previous|try\\s+again|retry|reload)\\b\\s*(.*)$');
// Second words for "select": "preview", and the six of question 766.
const SELECT_WORDS = new Set(['preview', 'click', 'press', 'choose', 'pick', 'tap', 'hit']);
// Verbs that need words after them to be a command ("go open" alone is
// not one), and verbs that mean exactly one thing and take no words.
const NEEDS_REST = new Set(['open', 'expand', 'collapse', 'select', 'show', 'filter']);
const TAKES_NO_REST = new Set(['close', 'next', 'previous', 'retry', 'reload']);
// Politeness after a verb that takes no words: "go next please".
const POLITE_TAIL = /^(?:please|now|thanks|thank you)$/;
const ARTICLE = /^(?:the|my|our)\s+/;
// What may follow the page's name before the rest of the request.
const PAGE_WORD = /^(?:page|screen|tab|view|list)\b\s*/;
const JOINER = /^(?:and|then|please|now|so)\b[\s,.:;-]*/;

// Words the device recognizer wrote in place of a go verb, each one seen in
// a real call (question 764, option oz: a fixed table, nothing matched by
// sound). A word that is not listed stays unknown and the line is refused.
export const GO_MISHEARD = {
  // "Now uh go two threads" (2026-12-21 05:34Z, conv_6001mabhg6x4fzfsxftb7rf2zv19)
  // "... can you go two threads and show me ..." (2026-12-22 06:46Z, conv_8301mae7x7prepfsmgg7gz4npd08)
  two: 'to',
};
const MISHEARD_LEAD = new RegExp('^(' + FILLER + 'go\\s+)(' + Object.keys(GO_MISHEARD).join('|') + ')\\b');

/** A plain() line with the word after "go" repaired from GO_MISHEARD. */
function goLine(text) {
  return plain(text).replace(MISHEARD_LEAD, (_, lead, word) => lead + GO_MISHEARD[word]);
}

/** Lower case, punctuation and quotes to spaces, one space between words. */
export function plain(text) {
  return String(text || '')
    .toLowerCase()
    .replace(/[\u2018\u2019]/g, "'")
    .replace(/'s\b/g, 's')
    .replace(/[^a-z0-9\s]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

/**
 * The names of the pages, as {key, name} pairs, longest name first.
 * @param {Array<{key: string, names: string[]}>} pages
 */
function nameTable(pages) {
  const rows = [];
  for (const p of pages || []) {
    for (const n of p.names || []) {
      const name = plain(n);
      if (name) rows.push({ key: p.key, name });
    }
  }
  return rows.sort((a, b) => b.name.length - a.name.length);
}

/**
 * Match one line of the originator against the known pages.
 * Returns {page: key, name, rest} or null. `rest` is the words after
 * the page name, with a joining "and" or "then" removed, or ''.
 */
export function matchGoTo(text, pages) {
  const line = goLine(text);
  const lead = LEAD.exec(line);
  if (!lead) return null;
  let tail = line.slice(lead[0].length).replace(ARTICLE, '');
  if (!tail) return null;
  for (const { key, name } of nameTable(pages)) {
    if (tail !== name && !tail.startsWith(name + ' ')) continue;
    let rest = tail.slice(name.length).trim();
    rest = rest.replace(PAGE_WORD, '').replace(JOINER, '').trim();
    return { page: key, name, rest };
  }
  return null;
}

// "Go back" and its close wordings: the whole line, nothing else. "go
// back to threads" is not one (it names a page), "back" inside a sentence
// is not one. Words after it are only politeness.
const BACK_LINE = new RegExp(
  '^' + FILLER + '(?:'
  + '(?:go\\s+)?back(?:\\s+(?:a|one|1)\\s+(?:page|screen))?'
  + '|(?:go\\s+(?:to\\s+)?|take\\s+me\\s+(?:to\\s+)?|bring\\s+me\\s+(?:to\\s+)?)?(?:the\\s+)?(?:previous|last|prior)\\s+(?:page|screen)'
  + '|(?:take|bring)\\s+me\\s+back'
  + ')(?:\\s+(?:please|now|thanks|thank you))?$');

/**
 * True when one line of the originator asks to go back a page: "go back",
 * "back", "go back a page", "previous page", "go to the last page",
 * "take me back". The page before the current one is the browser's back
 * (voice-session.js, goBack). Pure; it only reads the line.
 */
export function matchGoBack(text) {
  return BACK_LINE.test(plain(text));
}

// "Go forward" and its close wordings: the whole line, nothing else, the
// mirror of BACK_LINE. "go forward to threads" is not one (it names a
// page), "forward" inside a sentence is not one ("forward it to Sam"),
// and "go next" belongs to the go verbs (matchGo), not to this.
const FORWARD_LINE = new RegExp(
  '^' + FILLER + '(?:'
  + '(?:go\\s+)?forwards?(?:\\s+(?:a|one|1)\\s+(?:page|screen))?'
  + '|(?:go\\s+(?:to\\s+)?|take\\s+me\\s+(?:to\\s+)?|bring\\s+me\\s+(?:to\\s+)?)?(?:the\\s+)?next\\s+(?:page|screen)'
  + '|(?:take|bring)\\s+me\\s+forwards?'
  + ')(?:\\s+(?:please|now|thanks|thank you))?$');

/**
 * True when one line of the originator asks to go forward a page: "go
 * forward", "forward", "go forwards", "go forward a page", "next page",
 * "go to the next page", "take me forward". It undoes a go back
 * (voice-session.js, goForward). Pure; it only reads the line.
 */
export function matchGoForward(text) {
  return FORWARD_LINE.test(plain(text));
}

// The chat (the Overseer drawer) and the page's scroll, said as they are,
// with no "go" (originator requests e33d2124 and 8b24aa6e, 2026-12-30). The
// whole line, as with go back: "open the chat about billing" is not one.
const POLITE = '(?:\\s+(?:please|now|thanks|thank you|for me))*';
const PANEL_NAME = '(?:(?:the|my|our)\\s+)?(?:(?:over\\s?seer(?:\'s)?\\s+)?chat(?:\\s+(?:panel|drawer|window))?|over\\s?seer(?:\\s+(?:panel|drawer|window))?)';
const PANEL_OPEN = new RegExp(
  '^' + FILLER + '(?:go\\s+)?(?:open(?:\\s+up)?|show(?:\\s+me)?|expand|bring\\s+up)\\s+' + PANEL_NAME + POLITE + '$');
const PANEL_CLOSE = new RegExp(
  '^' + FILLER + '(?:go\\s+)?(?:close|hide|collapse|contract|fold|minimi[sz]e)(?:\\s+down)?\\s+' + PANEL_NAME + POLITE + '$');

/**
 * 'open' or 'close' when one line of the originator asks for the chat to
 * be opened or closed ("open chat", "show the chat", "expand the
 * Overseer", "close Overseer", "hide the chat"), else null. Pure.
 */
export function matchPanel(text) {
  const line = plain(text);
  return PANEL_OPEN.test(line) ? 'open' : PANEL_CLOSE.test(line) ? 'close' : null;
}

// Any line that starts with "scroll" scrolls: it never pages and never
// reaches the next or previous verbs (originator addendum 959e5b4a,
// 2026-12-30, after "scroll list down" paged the Questions list).
const SCROLL_LEAD = new RegExp('^' + FILLER + '(?:go\\s+)?(?:scroll\\b|page\\s+(?:down|up)\\b|jump\\s+to\\s+(?:the\\s+)?(?:top|bottom|end)\\b|go\\s+to\\s+the\\s+top\\s+of\\b|go\\s+to\\s+the\\s+(?:bottom|end)\\s+of\\b)');

/**
 * {to, area} when one line of the originator asks to scroll, else null.
 * `area` is 'list', 'content' or 'outline' when the line names one, else
 * 'page'; `to` is 'down' unless the line says up, the top or the bottom.
 * Pure.
 */
export function matchScroll(text) {
  const line = plain(text);
  if (!SCROLL_LEAD.test(line)) return null;
  const named = /\b(list|content|outline)\b/.exec(line);
  const area = named ? named[1] : 'page';
  const to = /\ball the way down\b|\b(?:bottom|end)\b/.test(line) ? 'bottom'
    : /\ball the way up\b|\btop\b/.test(line) ? 'top'
      : /\bup\b/.test(line) ? 'up' : 'down';
  return { to, area };
}

// The words that turn a list's page. "Next page" and "previous page" still
// step forward and back through history on a page with no pages.
const PAGING = new RegExp(
  '^' + FILLER + '(?:go\\s+)?(?:to\\s+)?(?:the\\s+)?(?:(next|older)(?:\\s+page)?|(previous|newer)(?:\\s+page)?)' + POLITE + '$');

/**
 * 'next' or 'previous' when one line asks to turn a list's page: "next
 * page", "older", "previous page", "newer". A bare "next" or "previous"
 * is left to the Overseer. Pure.
 */
export function matchPaging(text) {
  const line = plain(text);
  const m = PAGING.exec(line);
  if (!m || /^(?:next|previous)$/.test(line)) return null;
  return m[1] ? 'next' : 'previous';
}

/**
 * Match one line against the closed list of "go" verbs: to, open, select, show,
 * filter, clear, close, next, previous, retry, reload (design.page-action-language-
 * threads-mvp, "The go trigger"). Pure; it only reads the line.
 * Returns {verb, rest} (and {page, name} for "to") or null. A line is a
 * command only when "go" is its first word after filler, the next word
 * is one of the verbs as a whole word, and the verb has what it needs:
 * open, show and filter need words after them; close, next, previous, retry
 * ("go try again") and reload
 * take none. "go ahead", "go open" alone and "I'd go open that" return
 * null so the line goes on to the Overseer unchanged.
 */
export function matchGo(text, pages) {
  const to = matchGoTo(text, pages);
  if (to) return { verb: 'to', page: to.page, name: to.name, rest: to.rest };
  const m = GO_VERB.exec(goLine(text));
  if (!m) return null;
  // "try again" and "retry" are one verb: ask the failed reads again.
  // The words of SELECT_WORDS are second words for "select" (go preview reflect worker); the verb list stays closed.
  const verb = /^(try|retry)/.test(m[1]) ? 'retry' : SELECT_WORDS.has(m[1]) ? 'select' : m[1];
  let rest = m[2].trim();
  if (NEEDS_REST.has(verb) && !rest) return null;
  if (TAKES_NO_REST.has(verb)) {
    if (rest && !POLITE_TAIL.test(rest)) return null;
    rest = '';
  }
  return { verb, rest };
}

// The words "go to the <name> tab" and "go to <name>" (no page has that
// name): the name of a tab of the page in view. The page's descriptor, not
// this file, says which tabs exist; this only cuts the name out of the line.
const TAB_LEAD = new RegExp(
  '^' + FILLER + 'go[\\s-]*(?:back\\s+)?(?:to\\b|open\\b|show\\b|filter\\b)?[\\s,:-]*(?:(?:the|my|our)\\s+)?');
const TAB_TAIL = /^(.+?)\s+tab(?:\s+(?:please|now|thanks|thank you))?$/;
const NAME_TAIL = /\s+(?:please|now|thanks|thank you)$/;

/**
 * Cut the name of a tab out of a line. Returns {name, explicit} or null.
 * explicit is true when the line says the word "tab" ("go open wakes tab",
 * "go to the instances tab", "go instances tab"): the originator means the
 * tab, never a page that has the same name. Otherwise only "go to <words>"
 * gives a name, and the caller reads it as a tab only when no page has that
 * name and the page in view has such a tab ("go to instances"). Names are
 * at most four words, so a sentence that starts with "go to" is left alone.
 * Pure; it only reads the line.
 */
export function matchGoTab(text) {
  const line = goLine(text);
  const lead = TAB_LEAD.exec(line);
  if (!lead) return null;
  const tail = line.slice(lead[0].length);
  const said = lead[0];
  const short = (s) => s.split(' ').length <= 4;
  const tab = TAB_TAIL.exec(tail);
  if (tab && short(tab[1])) return { name: tab[1], explicit: true };
  // Without the word "tab" only "go to <name>" counts (not "go open x").
  if (!/\bto\b/.test(said)) return null;
  const name = tail.replace(NAME_TAIL, '').trim();
  return name && short(name) ? { name, explicit: false } : null;
}

// ── Slash commands ────────────────────────────────────────────────────
// A typed "/" or a spoken "slash" starts a slash command. Slash commands
// work like skills, not like page verbs: "/go <words>" is the same as
// "go <words>", and "/clear" starts Reflect fresh. (Originator, 2026-12-21:
// "/go equals go, and slash something is a command.")
export const SLASH_COMMANDS = ['go', 'clear'];

// After the filler: the word "slash" or a "/" (speech-to-text may write
// either, and may repeat it: "slash /clear").
const SLASH_LEAD = new RegExp('^' + FILLER + '(?:slash\\b|/)[\\s,.:;-]*(?:(?:slash\\b|/)[\\s,.:;-]*)?');
const SLASH_TYPED = /^\/[\s,.:;-]*/;
// A command name ends at a space, punctuation or the end of the line, so a
// path such as "/mnt/ext/foo" is not a command.
const SLASH_NAME = /^([a-z][a-z0-9-]*)(?=$|[\s,.:;!?])/;

/**
 * Match one line against the slash form. `opts.typed` is true for a line
 * typed in the chat, where only a "/" starts a command (a typed line that
 * begins with the word "slash" is ordinary text). Returns null when the
 * line is not a slash command; otherwise {name, rest, known}:
 * name is the command word ('' for a bare "/" or "slash"), rest the words
 * after it (lower case, punctuation turned to spaces), and known is true
 * when name is one of SLASH_COMMANDS. Pure; it only reads the line.
 */
export function matchSlash(text, opts) {
  const line = String(text == null ? '' : text).trim().toLowerCase().replace(/[\u2018\u2019]/g, "'");
  const lead = (opts && opts.typed ? SLASH_TYPED : SLASH_LEAD).exec(line);
  if (!lead) return null;
  const tail = line.slice(lead[0].length);
  if (!tail) return { name: '', rest: '', known: false };
  const m = SLASH_NAME.exec(tail);
  if (!m) return null;
  const name = m[1];
  return { name, rest: plain(tail.slice(name.length)), known: SLASH_COMMANDS.includes(name) };
}

/** The note that names the commands, for a bare or unknown slash command. */
export function slashHelp(name) {
  const list = 'Slash commands: /go (the same as go, for example /go to inbox) and /clear (starts reflect fresh).';
  return name ? 'There is no /' + name + ' command. ' + list : list;
}
