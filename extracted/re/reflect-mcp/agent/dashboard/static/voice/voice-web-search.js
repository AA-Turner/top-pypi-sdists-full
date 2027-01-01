/* @scry.entry
id: code.voice-web-search-js~374e588a
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:web-search", "web-search", "topic:overseer", "overseer", "scope:dashboard", "dashboard", "client-tool"]
summary: >
  The web_search client tool on /voice. webSearch({query}) POSTs to
  /voice/search (same origin, behind the dashboard login), waits at
  most 8 s, and returns the server's {status, query, results} as the
  tool result. A timeout, a network failure or a non-200 returns
  {status: "error", message} so the Overseer says search is not
  available instead of claiming it searched. The Brave key never reaches
  the browser. Also: voice-web-search.js, webSearch, web_search tool,
  /voice/search, search timeout, AbortController, Overseer quick facts.
rationale: >
  Keeps the search fetch, its timeout and its error shape out of
  voice-session.js, which only maps the tool name to this function.
applies: >
  changing the web_search client tool, debugging a web_search timeout,
  changing the search timeout
seeded_questions:
  - "How does the browser call the /voice web search?"
  - "voice web_search client tool timeout"
@scry.entry.end */

const SEARCH_TIMEOUT_MS = 8000;

/** web_search client tool. Never throws: errors come back as a status. */
export async function webSearch({ query = '' } = {}, fetchFn = fetch) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), SEARCH_TIMEOUT_MS);
  try {
    const r = await fetchFn('/voice/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query }),
      signal: ctl.signal,
    });
    if (!r.ok) throw new Error('search returned ' + r.status);
    const data = await r.json();
    if (!data || !data.status) throw new Error('empty search answer');
    return data;
  } catch (err) {
    console.warn('[voice] web_search failed', err);
    return { status: 'error', message: 'The web search did not answer.' };
  } finally {
    clearTimeout(timer);
  }
}
