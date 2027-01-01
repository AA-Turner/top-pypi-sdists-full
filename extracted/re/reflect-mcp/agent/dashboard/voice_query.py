# @scry.entry
# id: code.voice-query-tool~88d571b2
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:scry", "scry", "topic:weblab", "weblab", "query",
#        "voice-scry-sql", "haiku", "scope:dashboard", "dashboard"]
# summary: >
#   The /voice Overseer's query tool, offered only to users on weblab
#   voice-scry-sql T2 (originator request ecfb89fa and addendum e8a0621e,
#   2026-12-20). query(question) takes the originator's question in their
#   own words. One model call writes five different read-only scry
#   queries; all five run at once, each on its own read-only connection
#   with the scry_sql caps (voice_scry_sql.run: one SELECT, 3-second
#   stop); the queries that fail are fixed together in one more model
#   call and run again together; a last model call picks the relevant
#   docs from the merged hits. The model is the query role's model in
#   providers.yaml (directive 306ab606 addendum a7f9095b), read per call
#   through provider.role_model("query", MODEL); with no role entry it
#   is MODEL, claude-haiku-4-5. Each call's cost comes from the call
#   itself (llm.py prices provider-qualified slugs at the provider's
#   pricing table); the hardcoded haiku prices are only the fallback
#   for a call path that reports no cost. It returns up to five docs
#   with scry ID, kind, path and the index's own summary (copied, never
#   rewritten), plus the IDs to read. The whole tool stops after 8
#   seconds and says to offer an ask instead. PROMPT is the T2 prompt
#   section with the originator's routing rule (lookup to query,
#   judgement to query and an ask, action to an ask only). Also: Haiku
#   scry search, five parallel scry queries, query tool, prompt open,
#   lookup vs ask routing, correction rule, voice-query-log.jsonl, T2,
#   query role, providers.yaml, REFLECT_QUERY_MODEL, sub-LLM model,
#   per-call cost, OpenRouter.
# rationale: >
#   Writing SQL in a voice turn is slow and the Overseer's single query
#   often misses. Handing the question to Haiku for several query shapes
#   run in parallel is tried against T1's raw scry_sql in one weblab.
# applies: >
#   changing the Overseer's query tool, debugging a query answer,
#   changing the voice-scry-sql weblab T2, tuning the query prompt,
#   changing how the Overseer routes lookups and asks, switching the
#   query tool's model through the providers.yaml query role
# seeded_questions:
#   - "How does the Overseer's query tool work?"
#   - "voice query tool Haiku five parallel scry queries"
#   - "What is weblab voice-scry-sql T2?"
#   - "Why did the query tool give up after 8 seconds?"
#   - "Where are the generated scry queries logged?"
#   - "Which model does the Overseer's query tool call?"
#   - "query role providers.yaml voice_query model switch"
# @scry.entry.end
"""The Overseer's query tool: weblab voice-scry-sql T2."""
from __future__ import annotations

import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Optional

from agent.dashboard import voice_scry_sql as _sq

ON = "T2"
# The default model, used only when the query role has no entry in
# providers.yaml and no REFLECT_QUERY_MODEL override. Not claude-haiku-5-5:
# it answers 429 on every call through this box's OAuth proxy
# (lesson.claude-haiku-5-5-429-on-oauth-proxy~e549441a).
MODEL = "claude-haiku-4-5"
N_QUERIES = 5
TOTAL_S = 8.0
QUERY_TIMEOUT_S = _sq.TIMEOUT_S
MAX_DOCS = 5
MAX_READ = 3
MAX_CANDIDATES = 20
# Time kept back for the pick step: a retry runs only when at least this
# much is left after it, so a slow query never costs the whole answer.
PICK_RESERVE_S = 2.5
MIN_RETRY_S = 0.5
SUMMARY_CHARS = 700
# Fallback prices, claude-haiku-4-5: 1 US dollar per million input
# tokens, 5 per million output (agent/lib/gate.py). Used only when the
# llm function reports no per-call cost (the default Claude path, or an
# injected 3-tuple test fn). A configured provider model is priced per
# call from the provider's pricing table in agent/lib/llm.py.
USD_PER_TOKEN_IN = 1e-6
USD_PER_TOKEN_OUT = 5e-6

GAVE_UP = ("The search took longer than 8 seconds and was stopped. Say so "
           "and offer to send the question to reflect with ask_reflect.")
NOT_FOUND = ("Nothing relevant was found by this search. That does not mean "
             "it does not exist: say so and send an ask to reflect.")

TOOL: dict = {
    "name": "query",
    "description": (
        "Look something up in scry, reflect's index of its documents: a "
        "doc, mock, design, report, lesson, a status, a name or an ID. "
        "Pass the originator's question in their own words. It searches "
        "several ways at once (a few seconds) and returns {docs: "
        "[{scry_id, kind, path, summary}], read_ids, note}, or {error}. "
        "Each summary is the index's own words."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "description": "The originator's question, in their words.",
            }
        },
        "required": ["question"],
    },
    "runs_on": "server",
}

# The routing rule is the text the originator approved (addendum
# e8a0621e), with "send an ask" written as ask_reflect, the tool's name.
PROMPT = """\
Scry search rule: scry is reflect's index of its documents. query(question) \
looks things up in it: pass the originator's question in their own words; \
it returns up to five docs, each with its scry ID, kind, path and the \
index's own summary, plus read_ids. Before any ask, decide what kind of \
request it is. If the originator wants a fact, a name, a status, an ID or \
"where is X", call query and answer from its result. If they want a \
judgement, an assessment or a summary, call query and send an ask with \
ask_reflect at the same time; read the query result first and say a \
deeper check is running. If they want something done or changed, send an \
ask only. If query returns nothing relevant, say so and send an ask: an \
empty result means not found by this search, not that it does not exist. \
Never answer from memory when query could check it. When an ask's result \
contradicts what query returned, say "correction:" and state the \
difference, rather than reading a second answer over the first. Say the \
scry ID of what you found and what it is, from the summaries only.\
"""

_SCHEMA = """\
Schema (SQLite):
- scry__doc(id, kind, summary, current_path, weight, status, applies). An \
id looks like kind.slug~8hex, for example design.voice-picker~1a2b3c4d. \
kind is design, report, lesson, code, spec, pattern, research, task, \
internal and so on.
- scry__doc_fts: full-text table over id, summary, applies and \
current_path. Use it exactly in this form: SELECT d.id AS id, d.kind AS \
kind FROM scry__doc d WHERE d.id IN (SELECT id FROM scry__doc_fts WHERE \
scry__doc_fts MATCH 'voice picker') ORDER BY d.weight DESC LIMIT 8. The \
left side of MATCH is always the table name scry__doc_fts, never an \
alias. In MATCH use plain words only: no hyphens, quotes, colons, digits \
joined by hyphens or other punctuation. Words are ANDed; write OR \
between alternatives (voice OR call).
- scry__doc_tag(doc_id, tag). A tag looks like topic:voice or voice. \
Match tags with = or IN on whole values only; never LIKE on tag, it is \
too slow. LIKE on scry__doc.id or current_path is fine.

Every query is one SELECT that returns d.id AS id and d.kind AS kind and \
nothing else, ends with LIMIT 8 or less, and has no semicolon.\
"""

GEN_SYSTEM = f"""\
You write SQLite queries against scry, the index of a software project's \
documents. Write exactly {N_QUERIES} different read-only queries that \
together are most likely to find the documents the question is about. \
Vary them: different phrasings and synonyms in full-text MATCH, a LIKE on \
id or current_path, a tag join, a kind filter.

{_SCHEMA}

Answer with JSON only: {{"queries": ["...", "...", "...", "...", "..."]}}\
"""

FIX_SYSTEM = f"""\
You fix SQLite queries against scry, the index of a software project's \
documents. You get a question and queries that failed, each with its \
error. Write one fixed query for each, in the same order.

{_SCHEMA}

Answer with JSON only: {{"queries": ["...", ...]}}\
"""

PICK_SYSTEM = f"""\
You pick which documents of a software project's index answer a \
question. You get the question and candidate documents (id, kind, path, \
summary). Keep only the documents relevant to the question, most \
relevant first, at most {MAX_DOCS}; keep none if none is relevant. Then \
list the ids that should be read in full to answer the question, at most \
{MAX_READ}, from the ones you kept. Answer with JSON only: \
{{"keep": ["id", ...], "read": ["id", ...]}}\
"""

_ID_RE = re.compile(r"^[a-z][\w-]*\.[^\s~]+~[0-9a-z]+$")

# llm(system, prompt, max_tokens, timeout_s) ->
#   (text, tokens_in, tokens_out[, cost_usd]). The optional fourth item
#   is what the call cost; without it the tokens are priced at the
#   fallback haiku prices.
LlmFn = Callable[[str, str, int, float], tuple]
# scry(query, timeout_s) -> what voice_scry_sql.run returns
ScryFn = Callable[[str, float], dict]


class _OutOfTime(Exception):
    pass


def enabled(root: Path, email: Optional[str]) -> bool:
    """Whether this user gets the tool: weblab voice-scry-sql is T2."""
    return _sq.mode(root, email) == ON


def log_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "voice-query-log.jsonl"


def haiku(system: str, prompt: str, max_tokens: int, timeout_s: float) -> tuple:
    """One model call through agent.lib.llm, no retries. The model is
    the query role's model in providers.yaml, read per call so a YAML
    edit applies without a restart; with no entry it is MODEL. Returns
    (text, tokens_in, tokens_out, cost_usd), the cost priced per call:
    the call path's own cost when it reports one (the OpenRouter route
    prices at the provider's pricing table), else the provider table's
    prices for a provider-qualified slug, else the fallback haiku
    prices."""
    from agent.lib import llm, provider  # noqa: PLC0415
    model = provider.role_model("query", MODEL)
    with llm.spending_as("query"):
        c = llm.complete_with_usage(prompt, model=model,
                                    max_tokens=max_tokens, timeout_s=timeout_s,
                                    system=system, max_retries=0)
    cost = c.cost_usd
    if not cost:
        if "/" in model:
            cost = llm.model_cost_usd(model, c.input_tokens, c.output_tokens,
                                      c.cache_write_tokens, c.cache_read_tokens)
        else:
            cost = (c.prompt_tokens * USD_PER_TOKEN_IN
                    + c.output_tokens * USD_PER_TOKEN_OUT)
    return c.text, c.prompt_tokens, c.output_tokens, cost


def parse_json(text: str) -> dict:
    """The first JSON object in a model reply (fences allowed), or {}."""
    m = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not m:
        return {}
    try:
        out = json.loads(m.group(0))
    except ValueError:
        return {}
    return out if isinstance(out, dict) else {}


def _strs(value, n: int) -> list[str]:
    out: list[str] = []
    for v in value if isinstance(value, list) else []:
        if isinstance(v, str) and v.strip() and v.strip() not in out:
            out.append(v.strip())
    return out[:n]


def spoken_summary(summary: str) -> str:
    """The index's summary, its own words: the Also: keyword list is left
    off, and a long one is cut on a word boundary and ends with '...'."""
    s = (summary or "").strip()
    cut = s.find("Also:")
    if cut > 0:
        s = s[:cut].rstrip()
    if len(s) > SUMMARY_CHARS:
        s = s[:SUMMARY_CHARS].rsplit(" ", 1)[0].rstrip() + " ..."
    return s


def ids_in(rows: list[dict]) -> list[str]:
    """Scry IDs found in a query's rows: the id or doc_id column, or any
    value shaped like one."""
    out: list[str] = []
    for row in rows or []:
        for k, v in row.items():
            if not isinstance(v, str):
                continue
            if k in ("id", "doc_id") or _ID_RE.match(v):
                if v not in out:
                    out.append(v)
    return out


def run_parallel(queries: list[str], scry: ScryFn, deadline: float) -> list[dict]:
    """Every query at once, each on its own thread and connection; the
    answers in the order of the queries. Each stops at 3 seconds or at
    ``deadline``, whichever is sooner."""
    if not queries:
        return []
    left = deadline - time.monotonic()
    if left <= 0:
        raise _OutOfTime()
    t = min(QUERY_TIMEOUT_S, left)
    with ThreadPoolExecutor(max_workers=len(queries),
                            thread_name_prefix="voice-query") as pool:
        return list(pool.map(lambda q: scry(q, t), queries))


def fetch_docs(path: Path, ids: list[str]) -> dict[str, dict]:
    """id -> {id, kind, summary, current_path} from the index, read-only."""
    if not ids:
        return {}
    conn = _sq.connect_ro(path)
    try:
        marks = ",".join("?" * len(ids))
        cur = conn.execute(
            "SELECT id, kind, summary, current_path FROM scry__doc "
            f"WHERE id IN ({marks})", ids)
        return {r[0]: {"id": r[0], "kind": r[1], "summary": r[2] or "",
                       "current_path": r[3] or ""} for r in cur.fetchall()}
    finally:
        conn.close()


class _Run:
    """One query call: the clock, the model spend and what each step did."""

    def __init__(self, llm: LlmFn, total_s: float):
        self.llm = llm
        self.t0 = time.monotonic()
        self.deadline = self.t0 + total_s
        self.tokens_in = 0
        self.tokens_out = 0
        self._cost_usd = 0.0
        self.steps: dict = {}

    def left(self) -> float:
        left = self.deadline - time.monotonic()
        if left <= 0.05:
            raise _OutOfTime()
        return left

    def ask(self, system: str, prompt: str, max_tokens: int) -> dict:
        res = self.llm(system, prompt, max_tokens, self.left())
        text, t_in, t_out = res[0], res[1], res[2]
        t_in, t_out = int(t_in or 0), int(t_out or 0)
        self.tokens_in += t_in
        self.tokens_out += t_out
        if len(res) > 3 and res[3] is not None:
            self._cost_usd += float(res[3])
        else:
            self._cost_usd += (t_in * USD_PER_TOKEN_IN
                               + t_out * USD_PER_TOKEN_OUT)
        return parse_json(text)

    def mark(self, step: str) -> None:
        self.steps[step + "_ms"] = int((time.monotonic() - self.t0) * 1000)

    @property
    def cost_usd(self) -> float:
        return round(self._cost_usd, 6)


def _pipeline(question: str, path: Path, r: _Run, scry: ScryFn) -> dict:
    gen = r.ask(GEN_SYSTEM, f"Question: {question}", 700)
    queries = _strs(gen.get("queries"), N_QUERIES)
    r.steps["queries"] = list(queries)
    r.mark("generate")
    if not queries:
        return {"error": "No scry queries could be written for this. Offer "
                         "to send the question to reflect with ask_reflect."}
    results = run_parallel(queries, scry, r.deadline)
    r.mark("search")
    failed = [i for i, res in enumerate(results) if "error" in res]
    r.steps["errors"] = [results[i]["error"] for i in failed]
    # A retry needs a Haiku call and a search, and must leave time to pick.
    retry_by = r.deadline - PICK_RESERVE_S
    if failed and retry_by - time.monotonic() < MIN_RETRY_S + 1.0:
        r.steps["retry_skipped"] = "not enough time left"
        failed = []
    if failed:
        listing = "\n".join(f"{n + 1}. {queries[i]}\n   error: {results[i]['error']}"
                            for n, i in enumerate(failed))
        fix = r.ask(FIX_SYSTEM, f"Question: {question}\n\nFailed queries:\n"
                                f"{listing}", 700)
        fixed = _strs(fix.get("queries"), len(failed))
        r.steps["retried"] = list(fixed)
        if retry_by - time.monotonic() < MIN_RETRY_S:
            fixed = []
            r.steps["retry_skipped"] = "not enough time left after the fix"
        again = run_parallel(fixed, scry, retry_by)
        for i, res in zip(failed, again):
            results[i] = res
        r.steps["retry_errors"] = [res["error"] for res in again if "error" in res]
        r.mark("retry")
    # Merge: a doc found by more queries comes first, then first found.
    count: dict[str, int] = {}
    for res in results:
        for doc_id in ids_in(res.get("rows") or []):
            count[doc_id] = count.get(doc_id, 0) + 1
    ranked = sorted(count, key=lambda d: -count[d])[:MAX_CANDIDATES]
    docs = fetch_docs(path, ranked)
    ranked = [d for d in ranked if d in docs]
    r.steps["hits"] = len(ranked)
    if not ranked:
        return {"docs": [], "read_ids": [], "note": NOT_FOUND}
    listing = "\n".join(
        json.dumps({"id": d, "kind": docs[d]["kind"],
                    "path": docs[d]["current_path"],
                    "summary": docs[d]["summary"][:600]}, ensure_ascii=False)
        for d in ranked)
    pick = r.ask(PICK_SYSTEM, f"Question: {question}\n\nCandidates:\n{listing}",
                 300)
    r.mark("pick")
    keep = [d for d in _strs(pick.get("keep"), MAX_DOCS) if d in docs]
    read = [d for d in _strs(pick.get("read"), MAX_READ) if d in docs]
    r.steps["kept"] = list(keep)
    if not keep:
        return {"docs": [], "read_ids": [], "note": NOT_FOUND}
    out = [{"scry_id": d, "kind": docs[d]["kind"],
            "path": docs[d]["current_path"],
            "summary": spoken_summary(docs[d]["summary"])} for d in keep]
    return {"docs": out, "read_ids": read or keep[:1],
            "note": "Summaries are the index's own words. Read a doc with "
                    "read(id) or send an ask for more."}


def run(question: str, path: Path, *, llm: Optional[LlmFn] = None,
        scry: Optional[ScryFn] = None, total_s: float = TOTAL_S,
        log: Optional[Path] = None) -> dict:
    """Answer one query call. Never raises; gives up after ``total_s``."""
    if not isinstance(question, str) or not question.strip():
        return {"error": "No question was given. Pass the originator's "
                         "question in their own words."}
    question = question.strip()[:500]
    if not path.exists():
        return {"error": "The scry index was not found on this box."}
    r = _Run(llm or haiku, total_s)
    scry = scry or (lambda q, t: _sq.run(q, path, timeout_s=t))
    box: dict = {}

    def work() -> None:
        try:
            box["out"] = _pipeline(question, path, r, scry)
        except _OutOfTime:
            box["out"] = {"error": GAVE_UP, "gave_up": True}
        except Exception as exc:  # noqa: BLE001 — the Overseer gets a sentence
            box["exc"] = repr(exc)[:300]
            if time.monotonic() >= r.deadline - 0.5:
                # A model call that hit the clock: the time limit, not a fault.
                box["out"] = {"error": GAVE_UP, "gave_up": True}
                return
            box["out"] = {"error": f"The search failed ({type(exc).__name__}). "
                                   "Offer to send the question to reflect "
                                   "with ask_reflect."}

    t = threading.Thread(target=work, daemon=True, name="voice-query-run")
    t.start()
    t.join(total_s + 0.2)
    out = box.get("out") or {"error": GAVE_UP, "gave_up": True}
    ms = int((time.monotonic() - r.t0) * 1000)
    out = {**out, "ms": ms}
    if log is not None:
        _log(log, {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "question": question, "ms": ms, "cost_usd": r.cost_usd,
                   "tokens_in": r.tokens_in, "tokens_out": r.tokens_out,
                   **r.steps, "docs": [d["scry_id"] for d in out.get("docs", [])],
                   "error": out.get("error"), "exc": box.get("exc")})
    return out


def _log(path: Path, row: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass
