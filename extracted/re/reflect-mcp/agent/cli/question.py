# @scry.entry
# id: code.cli-question~ff9d4444
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:question-registry", "question-registry",
#        "reflect-question", "questions"]
# summary: >
#   CLI handlers for `reflect question mint|show|answer|withdraw|list|
#   done|defer|undefer`:
#   thin wrappers over agent/lib/questions.py. Prints JSON when stdout is
#   a pipe (or with --json) and a short text form on a terminal. Exit 0
#   when done, 1 when refused (unknown question, unresolved answer token,
#   lock timeout); a failed `answer` or `delivered` also writes one last
#   stderr line that says what was NOT recorded, so it survives
#   `2>&1 | tail -1`. `show` accepts a number, a spoken number ("six
#   eleven"), an option key or phonetic letters ("alpha kilo"). Also:
#   cmd_question_mint, cmd_question_show, cmd_question_answer,
#   cmd_question_withdraw, cmd_question_list, reflect question, look up
#   question 599, answer tokens ak;d;qw, mint a question from a shell.
# rationale: >
#   Shell scripts, hooks and the originator need the registry without
#   importing Python; the MCP tool (B2) and the CLI must return the same
#   JSON, so both call agent/lib/questions.py.
# applies: >
#   minting or looking up a question from a shell, changing the output or
#   exit codes of reflect question
# seeded_questions:
#   - "How do I mint a question from the command line?"
#   - "reflect question show 599"
#   - "reflect question answer tokens"
#   - "reflect question exit codes"
# implements:
#   - "code.questions-registry-lib~ac049a52"
# @scry.entry.end
"""`reflect question mint|show|answer|withdraw|list`."""
from __future__ import annotations

import json
import sys
from typing import Any

from agent.lib import question_requests as REQ
from agent.lib import questions as Q


def _json_mode(as_json: bool | None) -> bool:
    return (not sys.stdout.isatty()) if as_json is None else as_json


def _emit(obj: Any) -> None:
    print(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False))


def _shout(line: str) -> None:
    """The last line of a failed command, on stderr. A session that pipes
    the JSON through ``2>&1 | tail -1`` still reads it: stdout is flushed
    first, so this line comes after the JSON and not before it."""
    sys.stdout.flush()
    print(f"reflect question: {line}", file=sys.stderr, flush=True)


def _fail(exc: Q.QuestionError, as_json: bool, *, shout: bool = False) -> int:
    """``shout`` is set by the commands that record on an answer (answer,
    delivered): their failure must not be mistaken for a record."""
    if as_json:
        _emit({"error": exc.code, "message": str(exc), **exc.extra})
        if shout:
            _shout(f"REFUSED, nothing recorded: {exc}")
    else:
        print(f"reflect question: {exc}", file=sys.stderr)
    return 1


def _answer_failure(res: dict, failed: bool) -> str:
    """One line that says what an answer command did not record."""
    missed = [f"{u['token']} ({u.get('message') or u['reason']})"
              for u in res["unresolved"]]
    missed += [f"{r['token']} for question {r['n']} "
               f"({r.get('message') or r['reason']})" for r in res["rejected"]]
    done = ", ".join(str(a["n"]) for a in res["answered"])
    if missed:
        head = (f"recorded only question {done}; NOT recorded: " if done
                else "NOTHING RECORDED: ")
        return head + "; ".join(missed)
    if not done:
        return "NOTHING RECORDED: no answer token given"
    if failed:
        return (f"recorded question {done}, but a delivery step FAILED: "
                "run reflect question answer --redeliver N")
    return ""


def _line(view: dict) -> str:
    posed = str(view.get("ts") or "")[:10]
    when = f"  posed {posed}" if posed else ""
    return f"{view['n']}  [{view['state']}]{when}  {view['q']}"


def _options(view: dict) -> list[str]:
    rec = view.get("rec")
    return [f"    {o['key']:<3}{o['label']}"
            + ("  (recommended)" if o["key"] == rec else "")
            for o in view["options"]]


def _print_waiters(view: dict, root) -> None:
    """The followups that wait on a record: each with its title, and for a
    request a first line that counts those still waiting."""
    from agent.cli.ops import action_request_lines as lines  # noqa: PLC0415
    tracks = Q.main_root(root) / "agent" / "runtime" / "tracks"
    waiters = view.get("waiters") or []
    open_ = view.get("state") == "open"
    if lines.lists_waiters(view):
        print("  " + lines.heading(lines.rows(tracks, waiters), open_))
    for w in waiters:
        gone = " (left)" if w.get("left") else ""
        print(f"  waits: {w['followup']} [{w.get('work') or 'work not recorded'}]"
              f"{gone}" + (f" {w['criteria']}" if w.get("criteria") else ""))
        for r in lines.rows(tracks, [{**w, "left": False}]):
            if r["path"]:
                print(f"         {r['unit'] + ': ' if r['unit'] else ''}{r['title']}")


def cmd_question_mint(*, items: list[dict], request_id: str | None,
                      root: str | None = None,
                      as_json: bool | None = None,
                      ask_id: str | None = None) -> int:
    js = _json_mode(as_json)
    try:
        res = Q.mint(items, request_id=request_id, root=root,
                     actor_env=Q.poser_env(ask_id))
    except Q.QuestionError as exc:
        return _fail(exc, js)
    if js:
        _emit(res)
        return 0
    for r, it in zip(res, items):
        tag = " (already open)" if r["existing"] else ""
        print(f"{r['n']}  {it['q'] if isinstance(it, dict) else it}{tag}")
        for o in r["options"]:
            print(f"    {o['key']:<3}{o['label']}")
        if r.get("superseded"):
            print("    superseded: " + ", ".join(map(str, r["superseded"])))
        if r["similar"]:
            print("    similar open: " + ", ".join(map(str, r["similar"])))
        for warning in r.get("warnings") or ():
            print(f"    warning: {warning}")
    return 0


def cmd_question_mint_for_followup(args: dict, *, as_json: bool | None = None,
                                   root: str | None = None) -> int:
    """``mint --followup``: file, block the followup, tell the originator."""
    from agent.cli.ops.question_filing import mint_for_followup
    js = _json_mode(as_json)
    res = mint_for_followup(args, questions_root=root)
    if js:
        _emit(res)
    elif not res.get("ok"):
        print(f"reflect question: {res.get('message') or res.get('error')}", file=sys.stderr)
    else:
        for q in res["questions"]:
            print(f"{q['n']}  blocks {res['followup']}")
            for o in q["options"]:
                print(f"    {o['key']:<3}{o['text']}")
        if res.get("message_id"):
            print(f"message {res['message_id']}")
        for warning in res.get("warnings") or ():
            print(f"warning: {warning}", file=sys.stderr)
    return 0 if res.get("ok") else 1


def cmd_question_show(*, ref: str | None, open_list: bool,
                      find: str | None, fmt: str, reopen: bool,
                      limit: int | None = None, root: str | None = None,
                      as_json: bool | None = None) -> int:
    js = _json_mode(as_json)
    try:
        if find is not None:
            out = Q.show(find=find, limit=limit, root=root)
        elif ref is None:
            out = Q.list_questions("open", limit=limit, root=root)
        elif REQ.item_number(ref) is not None:
            out = Q.show(n=ref, fmt=fmt, root=root)
        else:
            parsed = Q.parse_ref(ref or "")
            if parsed is None:
                print(f"reflect question: not a number or key: {ref!r}",
                      file=sys.stderr)
                return 1
            kind, val = parsed
            if kind == "n":
                if reopen:
                    Q.reopen(val, root=root)
                out = Q.show(n=val, fmt=fmt, root=root)
            else:
                out = Q.show(key=val, fmt=fmt, root=root)
    except Q.QuestionError as exc:
        return _fail(exc, js)
    missing = out.get("found") is False
    if js:
        _emit(out)
        return 1 if missing else 0
    if missing:
        print(f"No question {out['n']}.")
        return 1
    if "text" in out:
        print(out["text"])
        return 0
    if "questions" in out:
        print(f"{out['count']} {out['state']} question(s)")
        for v in out["questions"]:
            print(_line(v))
        return 0
    if "matches" in out:
        for v in out["matches"]:
            print(_line(v))
        return 0 if out["matches"] else 1
    if "key" in out:
        v = out["open"] or out["last_holder"]
        if v is None:
            print(f"Key {out['key']} has never been given out.")
            return 1
        print(("Held by" if out["open"] else "Free; last held by"), _line(v))
        for ln in _options(v):
            print(ln)
        return 0
    v = out["question"]
    print(_line(v))
    if v.get("kind") == "do" or v.get("need_type"):
        print("  " + " ".join(filter(None, [
            "request to do something" if v.get("kind") == "do" else "decision",
            f"({v['need_type']})" if v.get("need_type") else "",
            f"act {v['act']}" if v.get("act") else "",
            f"due {v['due']}" if v.get("due") else "",
            "closes on evidence" if v.get("done_by_evidence") else ""])))
    if v.get("deferred_until"):
        print(f"  deferred until {v['deferred_until']}")
    _print_waiters(v, root)
    if v["context"]:
        print(f"  {v['context']}")
    for ln in _options(v):
        print(ln)
    if v.get("cares"):
        print("  cares: " + ", ".join(v["cares"]))
    if v.get("watchers"):
        print("  watched by: " + ", ".join(
            str(w.get("track")) for w in v["watchers"]))
    d = v.get("delivery") or {}
    if d.get("state") in ("delivered", "undelivered"):
        from agent.lib import question_delivery as QD
        old = "" if d.get("tracked") else "  (from before answers were tracked)"
        print(f"  delivery: {QD.describe(d)}{old}")
    for h in out["history"]:
        print(f"  {h['ts']}  {h['ev']}"
              + (f"  {','.join(h['keys'])}" if h.get("keys") else ""))
    return 0


def _print_steps(steps: list[dict]) -> None:
    for st in steps:
        if st.get("ok"):
            where = st.get("msg") or ", ".join(
                f"{t.get('name')} {t.get('action')}"
                for t in st.get("touched") or []) or "nothing waiting"
            print(f"  delivered {st['id']}: {where}")
        else:
            print(f"  FAILED {st['id']}: {st.get('error')}", file=sys.stderr)


def cmd_question_answer(*, tokens: str | None, n: int | str | None,
                        keys: list[str], text: str | None, via: str | None,
                        note: str | None, change: bool, reopen: bool,
                        followups: str = "release",
                        redeliver: int | None = None,
                        outcome: str | None = None,
                        evidence: str | None = None,
                        root: str | None = None,
                        as_json: bool | None = None) -> int:
    js = _json_mode(as_json)
    try:
        if redeliver is not None:
            res = Q.redeliver(redeliver, followups=followups, root=root)
            if js:
                _emit(res)
            else:
                print(f"{redeliver}: redelivered {len(res['steps'])} step(s)")
                _print_steps(res["steps"])
            return 0 if res["ok"] else 1
        res = Q.answer(tokens, n=n, keys=keys or None, text=text, via=via,
                       note=note, change=change, reopen=reopen,
                       followups=followups, outcome=outcome,
                       evidence=evidence, root=root)
    except Q.QuestionError as exc:
        return _fail(exc, js, shout=True)
    if js:
        _emit(res)
    else:
        for a in res["answered"]:
            what = ", ".join(f"{k} ({lab})" for k, lab in
                             zip(a["keys"], a["labels"]))
            extra = f" {a['text']}" if a["text"] else ""
            if a.get("dropped"):
                what = f"dropped ({what})" if what else "dropped"
            elif a.get("deferred_until"):
                what = f"deferred until {a['deferred_until']}"
            elif a.get("outcome") and not what:
                what = a["outcome"]
            print(f"{a['n']}: {what}{extra}")
            _print_steps(a["delivered"])
            if a.get("note"):
                print(f"  {a['note']}")
        for u in res["unresolved"]:
            lh = u.get("last_holder")
            more = (f" ({u['message']})" if u.get("message")
                    else f" (last held by {lh['n']}, {lh['state']})" if lh
                    else f" ({u['reason']})")
            print(f"unresolved: {u['token']}{more}", file=sys.stderr)
        for r in res["rejected"]:
            print(f"rejected: {r['token']} -> {r['n']}: "
                  f"{r.get('message') or r['reason']}", file=sys.stderr)
    failed = any(not st.get("ok") for a in res["answered"]
                 for st in a["delivered"])
    if res["ok"] and not failed:
        return 0
    _shout(_answer_failure(res, failed))
    return 1


def cmd_question_withdraw(*, n: int, reason: str, why: str | None,
                          superseded_by: int | None, root: str | None = None,
                          as_json: bool | None = None) -> int:
    js = _json_mode(as_json)
    try:
        res = Q.withdraw(n, reason=reason, why=why,
                         superseded_by=superseded_by, root=root)
    except Q.QuestionError as exc:
        return _fail(exc, js)
    if js:
        _emit(res)
    else:
        print(f"{n}: {res['reason']}; freed {', '.join(res['freed_keys']) or 'no keys'}")
    return 0


def cmd_question_defer(*, n: str, until: str | None,
                       root: str | None = None,
                       as_json: bool | None = None) -> int:
    """``until`` None brings the request back (undefer)."""
    js = _json_mode(as_json)
    try:
        res = (REQ.undefer(n, root=root) if until is None
               else REQ.defer(n, until, root=root))
    except Q.QuestionError as exc:
        return _fail(exc, js)
    if js:
        _emit(res)
    elif res["deferred_until"]:
        print(f"{res['n']}: deferred until {res['deferred_until']}")
    else:
        print(f"{res['n']}: shown again")
    return 0


def cmd_question_watch(*, n: int, track: str | None,
                       root: str | None = None,
                       as_json: bool | None = None) -> int:
    js = _json_mode(as_json)
    try:
        res = Q.watch(n, track=track, root=root)
    except Q.QuestionError as exc:
        return _fail(exc, js)
    if js:
        _emit(res)
    else:
        print(f"{n}: {res['track']} will be sent the answer"
              + ("" if res["new"] else " (it was already watching)"))
    return 0


def cmd_question_delivered(*, n: int, no_action: str | None,
                           clarification: str | None,
                           root: str | None = None,
                           as_json: bool | None = None) -> int:
    from agent.lib import question_delivery as QD
    js = _json_mode(as_json)
    try:
        if no_action is not None and clarification is not None:
            raise Q.QuestionError("bad_call", "give --no-action or "
                                  "--clarification, not both")
        if no_action is not None:
            d = QD.record_note(n, "no-action", no_action, root=root)
        elif clarification is not None:
            d = QD.record_note(n, "clarification", clarification, root=root)
        else:
            got = Q.show(n=n, root=root)
            if not got.get("found"):
                raise Q.QuestionError("unknown_question", f"no question {n}")
            d = got["question"]["delivery"]
    except Q.QuestionError as exc:
        return _fail(exc, js, shout=True)
    if js:
        _emit({"n": n, "delivery": d})
    else:
        print(f"{n}: {QD.describe(d)}")
    return 0 if d.get("state") == "delivered" else 1


def cmd_question_list(*, state: str, limit: int | None, poser: str | None,
                      undelivered: bool = False, kind: str | None = None,
                      need_type: str | None = None,
                      waiting: bool | None = None,
                      deferred: bool | None = None,
                      root: str | None = None,
                      as_json: bool | None = None) -> int:
    js = _json_mode(as_json)
    try:
        if undelivered:
            from agent.lib import question_delivery as QD
            from agent.lib import question_delivery_sweep as QS
            rows = QS.undelivered(root)
            if js:
                _emit({"count": len(rows), "state": "undelivered",
                       "questions": [{**v, "delivery": d} for v, d in rows]})
            else:
                print(f"{len(rows)} answer(s) not delivered")
                for v, d in rows:
                    print(f"{_line(v)}\n    {QD.describe(d)}")
            return 0
        res = Q.list_questions(state, limit=limit, poser=poser, kind=kind,
                               need_type=need_type, waiting=waiting,
                               deferred=deferred, root=root)
    except Q.QuestionError as exc:
        return _fail(exc, js)
    if js:
        _emit(res)
    else:
        print(f"{res['count']} {state} question(s)")
        for v in res["questions"]:
            keys = " ".join(o["key"] for o in v["options"])
            print(f"{_line(v)}   [{keys}]")
    return 0


def cmd_question_lint(*, file: str, root: str | None = None,
                      as_json: bool | None = None) -> int:
    """Lint a file's question blocks: exit 1 when any is not registered."""
    js = _json_mode(as_json)
    try:
        text = (sys.stdin.read() if file == "-"
                else open(file, encoding="utf-8", errors="replace").read())
    except OSError as exc:
        print(f"reflect question lint: {exc}", file=sys.stderr)
        return 1
    from agent.lib import question_lint  # noqa: PLC0415
    res = question_lint.lint(text, root=root)
    if js:
        _emit(res)
    elif res["ok"]:
        print(f"{res['blocks']} question block(s), all registered")
    else:
        for v in res["violations"]:
            print(question_lint.describe(v))
        print(f"{len(res['violations'])} of {res['blocks']} question "
              "block(s) not registered; mint with `reflect question mint`")
    return 0 if res["ok"] else 1


def cmd_question_import(*, dry_run: bool, ledger: str | None,
                        max_age_hours: float | None,
                        root: str | None = None,
                        as_json: bool | None = None,
                        now: float | None = None) -> int:
    """`reflect question import`: bring the open legacy questions into the
    registry (unit B4). Exit 0 when done, 1 when refused."""
    from agent.lib import question_importer as QI  # noqa: PLC0415
    js = _json_mode(as_json)
    try:
        rep = QI.run(root=root, ledger=ledger, dry_run=dry_run, now=now,
                     max_age_hours=max_age_hours)
    except Q.QuestionError as exc:
        return _fail(exc, js)
    if js:
        _emit(rep)
    else:
        print(QI.render_report(rep))
    return 0
