import os
import time
from pathlib import Path

from claude_agent_sdk import tool, create_sdk_mcp_server

from agent.lib.doc_home import suggest_new_doc


# Resolve the calling instance's next-wake-by path (matches wake.py's
# NEXT_WAKE_BY = INSTANCE_DIR / "next-wake-by.timestamp"). Instance 0 owns
# tracks/<track>/next-wake-by.timestamp; instance n >= 1 owns
# tracks/<track>/.instances/<n>/next-wake-by.timestamp. Before 0.10.271 this
# ignored REFLECT_INSTANCE, so every timed sleep of a sibling also set
# instance 0's timer and started it although it had paused.
def _next_wake_by_path() -> Path:
    from .prompt import PROJECT_ROOT
    track = os.environ.get("REFLECT_TRACK", "main")
    try:
        instance = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")
    except ValueError:
        instance = 0
    track_dir = PROJECT_ROOT / "agent" / "runtime" / "tracks" / track
    if instance >= 1:
        return track_dir / ".instances" / str(instance) / "next-wake-by.timestamp"
    return track_dir / "next-wake-by.timestamp"


# Module-level state so the wake loop can observe whether sleep was called.
# A wake that exits without calling sleep is treated as "ran out of budget /
# iterations" rather than a clean termination.
_sleep_state = {"called": False, "summary": None, "next_wake_at": None}


# Module-level budget state. wake.py increments turns_used as it observes
# AssistantMessages from the SDK; the budget tool reads this state so the
# agent can see how much headroom remains.
_budget_state = {
    "turns_used": 0,
    "max_turns": 100,
    "cost_used_usd": 0.0,
    "max_budget_usd": 5.0,
}


def set_budget_caps(max_turns: int, max_budget_usd: float) -> None:
    _budget_state["max_turns"] = max_turns
    _budget_state["max_budget_usd"] = max_budget_usd
    _budget_state["turns_used"] = 0
    _budget_state["cost_used_usd"] = 0.0


def increment_turn(cost_delta_usd: float = 0.0) -> None:
    _budget_state["turns_used"] += 1
    _budget_state["cost_used_usd"] += cost_delta_usd


def budget_state() -> dict:
    return dict(_budget_state)


@tool(
    "budget",
    "Check how much of this wake's budget is used. Returns turns used/max and "
    "USD cost used/max. Each model call (tool use) is roughly one turn. The "
    "wake terminates when either cap is hit. Use this to decide whether to "
    "start ambitious work or wrap up. Call sparingly — each call itself uses "
    "a turn.",
    {},
)
async def budget_tool(args):
    s = dict(_budget_state)
    turns_remaining = s["max_turns"] - s["turns_used"]
    cost_remaining = s["max_budget_usd"] - s["cost_used_usd"]
    pct_turns = (s["turns_used"] / s["max_turns"]) * 100 if s["max_turns"] else 0
    pct_cost = (s["cost_used_usd"] / s["max_budget_usd"]) * 100 if s["max_budget_usd"] else 0
    return {
        "content": [
            {
                "type": "text",
                "text": (
                    f"Budget: {s['turns_used']}/{s['max_turns']} turns used "
                    f"({turns_remaining} remaining, {pct_turns:.0f}% of cap)\n"
                    f"Cost:   ${s['cost_used_usd']:.4f}/${s['max_budget_usd']:.2f} used "
                    f"(${cost_remaining:.4f} remaining, {pct_cost:.0f}% of cap)\n\n"
                    f"Cost is tracked from observed model usage (input/output/cache "
                    f"tokens × the wake model's pricing) and is approximate; the "
                    f"SDK's hard cap may fire before this estimate hits 100%."
                ),
            }
        ]
    }


def _open_work_refusal() -> str:
    """Return a refusal message when the wake's report lists open work no followup holds."""
    from . import open_work
    from .prompt import PROJECT_ROOT
    track = os.environ.get("REFLECT_TRACK", "main")
    try:
        instance = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")
    except ValueError:
        instance = 0
    track_dir = PROJECT_ROOT / "agent" / "runtime" / "tracks" / track
    inst_dir = track_dir / ".instances" / str(instance) if instance >= 1 else track_dir
    wake_dir = os.environ.get("REFLECT_WAKE_DIR", "")
    try:
        res = open_work.check(
            inst_dir, track_dir, os.environ.get("REFLECT_WAKE_ID", ""), instance,
            wake_dir=Path(wake_dir) if wake_dir else None,
        )
    except Exception:
        return ""  # fail open: a broken check must not trap a wake
    return "" if res.ok else res.message


@tool(
    "sleep",
    "Exit the wake cleanly. Call this exactly once when your work for this wake is "
    "done (including the case where no substantive work surfaced). Provide a "
    "one-line summary of what happened. Optionally pass next_wake_in_seconds to "
    "schedule the next wake atomically (0 or omitted = no automatic next wake; "
    "loop pauses until external signal). This is the preferred way to schedule "
    "the next wake — it is atomic with the sleep call and cannot drift.",
    {"summary": str, "next_wake_in_seconds": int},
)
async def sleep_tool(args):
    refusal = _open_work_refusal()
    if refusal:
        return {"content": [{"type": "text", "text": refusal}], "is_error": True}
    _sleep_state["called"] = True
    _sleep_state["summary"] = args["summary"]
    delta = int(args.get("next_wake_in_seconds") or 0)
    if delta > 0:
        next_wake_ts = int(time.time()) + delta
        _sleep_state["next_wake_at"] = next_wake_ts
        try:
            path = _next_wake_by_path()
            path.write_text(f"{next_wake_ts}\n")
        except Exception as exc:
            # Non-fatal: the cadence floor in wake.py will catch actionable work;
            # log the failure for the originator to see in the cron log.
            import sys
            print(f"⚠️  sleep_tool: failed to write next-wake-by: {exc}", file=sys.stderr)
    wake_msg = f"in {delta}s" if delta > 0 else "paused (external signal only)"
    return {
        "content": [
            {"type": "text", "text": f"Sleeping. Next wake: {wake_msg}. Summary: {args['summary']}"}
        ]
    }


# ── In-session pause ─────────────────────────────────────────────────────────
#
# The wake can call pause_tool from within its own session to signal that it
# wants to hold at the current checkpoint. The outer wake loop in wake.py
# detects pause.requested at the next message boundary and enters a 1s
# poll-loop without terminating. Resume clears the flag.


@tool(
    "pause",
    "Pause this wake cooperatively at the current checkpoint. Use when you want "
    "to wait for originator review before proceeding — e.g. you've drafted a plan "
    "and want sign-off before executing, or you're blocked waiting for external info. "
    "The wake process stays alive; LLM context is fully preserved. "
    "The originator resumes via `reflect wake resume <track>` or MCP wake(action=resume). "
    "Pass a one-line reason so the originator knows why you paused. "
    "After calling this, do NOT call any further tools — the outer loop will pause "
    "after this tool result returns.",
    {"reason": str},
)
async def pause_tool(args):
    import os
    from .prompt import PROJECT_ROOT
    track = os.environ.get("REFLECT_TRACK", "main")
    pause_file = PROJECT_ROOT / "agent" / "runtime" / "tracks" / track / "pause.requested"
    reason = (args.get("reason") or "").strip()
    try:
        pause_file.touch()
        return {
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"⏸ Pause flag set for track '{track}'.\n"
                        f"Reason: {reason}\n\n"
                        f"The wake loop will enter a hold after this tool call. "
                        f"Do NOT call any further tools — stop here.\n"
                        f"Resume command: `reflect wake resume {track}`"
                    ),
                }
            ]
        }
    except Exception as exc:
        return {
            "content": [
                {"type": "text", "text": f"Failed to set pause flag: {exc}"}
            ]
        }


# ── Track status writers (focus/plan/blocked_on) ─────────────────────────────
#
# Mid-wake writers for the three track-declared status fields on
# agent/runtime/tracks/<track>/status.yaml. The dashboard polls these per
# second and surfaces them so the originator can see what each track is
# doing right now without reading transcripts.
#
# These tools wrap the canonical writers in agent.lib.status (spec
# spec.track-status-surface~3f9fe56b FR5 single-path writers). They resolve
# the track from REFLECT_TRACK at call time, so a wake on track X always
# writes to X's status.yaml — never another track's.
#
# Lifecycle (spec FR3 / FR4):
#   - BOOT clears focus/plan/blocked_on atomically with state=running.
#   - Clean sleep clears them again atomically with state=idle.
# So setting any of these is a within-wake declaration; it disappears
# automatically when the wake exits.
#
# Values are capped per-field by FIELD_MAX_LENS in agent.lib.status:
#   focus       — 200 codepoints (one-liner)
#   plan        — 4000 codepoints (multi-line list of steps)
#   blocked_on  — 200 codepoints (one-liner)
# Longer strings are truncated by the writer with a stderr warning.


@tool(
    "set_focus",
    "Set this wake's `focus` field on its track's status.yaml — a short "
    "string describing what the wake is doing right now. The dashboard "
    "surfaces this in near-real-time (per-second poll). Cleared "
    "automatically when the wake exits, so this is a within-wake "
    "declaration. Call once near wake-start after deciding intent, and "
    "again whenever the focus shifts substantially. Pass an empty string "
    "to clear early. `working_on`: the followup file names you are working "
    "on now. It starts as the mail this wake read; pass it whenever you "
    "move to other work, because a thread shows this wake as running only "
    "for a commitment listed here.",
    {"type": "object",
     "properties": {"focus": {"type": "string"},
                    "working_on": {"type": "array", "items": {"type": "string"}}},
     "required": ["focus"]},
)
async def set_focus_tool(args):
    track = os.environ.get("REFLECT_TRACK", "main")
    focus_raw = args.get("focus")
    focus = (focus_raw or "").strip()
    try:
        from agent.lib.status import set_focus, clear_focus, set_working_on
        working_on = args.get("working_on")
        if isinstance(working_on, list):
            set_working_on(track, [str(n) for n in working_on])
        if focus:
            set_focus(track, focus)
            return {"content": [{"type": "text", "text": f"focus set on track '{track}': {focus[:200]}"}]}
        clear_focus(track)
        return {"content": [{"type": "text", "text": f"focus cleared on track '{track}'."}]}
    except Exception as exc:
        return {"content": [{"type": "text", "text": f"set_focus error: {type(exc).__name__}: {exc}"}]}


@tool(
    "set_plan",
    "Set this wake's `plan` field on its track's status.yaml — a brief "
    "multi-line description of the planned steps for this wake. Same "
    "lifecycle as set_focus: surfaces on the dashboard, cleared at wake "
    "exit. Useful when planning multi-step work so the originator can "
    "see the route before any step lands. Pass an empty string to "
    "clear early. `goal` (the end state, one or two sentences) and "
    "`acceptance` (a short list of criteria) say what the wake is trying "
    "to do; the wake page shows them when the message it works from "
    "names no acceptance criteria. Start a met criterion with `[x] `. "
    "A call without `plan` leaves the plan as it is.",
    {"type": "object",
     "properties": {"plan": {"type": "string"}, "goal": {"type": "string"},
                    "acceptance": {"type": "array", "items": {"type": "string"}}}},
)
async def set_plan_tool(args):
    track = os.environ.get("REFLECT_TRACK", "main")
    try:
        from agent.lib.status import set_goal, set_plan, clear_plan
        goal, acceptance = args.get("goal"), args.get("acceptance")
        acceptance = acceptance if isinstance(acceptance, list) else None
        set_goal(track, goal if isinstance(goal, str) else None, acceptance)
        done = [] if goal is None and acceptance is None else ["goal recorded"]
        if "plan" in args or not done:
            plan = (args.get("plan") or "").strip()
            if plan:
                set_plan(track, plan)
                done.insert(0, f"plan set on track '{track}' ({len(plan)} chars)")
            else:
                clear_plan(track)
                done.insert(0, f"plan cleared on track '{track}'")
        return {"content": [{"type": "text", "text": "; ".join(done) + "."}]}
    except Exception as exc:
        return {"content": [{"type": "text", "text": f"set_plan error: {type(exc).__name__}: {exc}"}]}


@tool(
    "set_blocked",
    "Set this wake's `blocked_on` field on its track's status.yaml — a "
    "short string describing what the wake is currently waiting on "
    "(originator answer, third-party credentials, another track's "
    "callback, an external system). Pass an empty string (or call when "
    "unblocked) to clear. Same dashboard surface and same wake-exit "
    "clear as set_focus / set_plan. Setting blocked_on does NOT pause "
    "the wake; for that, use the pause tool.",
    {"blocked_on": str},
)
async def set_blocked_tool(args):
    track = os.environ.get("REFLECT_TRACK", "main")
    blocked_raw = args.get("blocked_on")
    blocked = (blocked_raw or "").strip()
    try:
        from agent.lib.status import set_blocked_on, clear_blocked_on
        if blocked:
            set_blocked_on(track, blocked)
            return {"content": [{"type": "text", "text": f"blocked_on set on track '{track}': {blocked[:200]}"}]}
        clear_blocked_on(track)
        return {"content": [{"type": "text", "text": f"blocked_on cleared on track '{track}'."}]}
    except Exception as exc:
        return {"content": [{"type": "text", "text": f"set_blocked error: {type(exc).__name__}: {exc}"}]}


# ── Headless browser fetch ────────────────────────────────────────────────────
#
# browser_fetch loads pages using a real Chromium browser (via playwright).
# Unlike WebFetch (bare HTTP), it executes JavaScript, follows meta-refreshes,
# accepts cookies, and renders content that requires a browser.
#
# Use cases vs. WebFetch:
#   ✓ JS-rendered pages (React/Vue/Angular frontends)
#   ✓ Sites that 403 bare HTTP but allow real browsers
#   ✓ Pages behind soft login walls (if cookies are accepted)
#   ✓ Pages with dynamic content loaded after DOMContentLoaded
#   ✗ Cloudflare-protected sites (FTC.gov, Congress.gov, NCSL.org) — these
#     detect headless Chromium and still return 403. Workarounds (Reuters,
#     GovTrack) documented in agent/design/source-pipeline.md remain necessary.
#
# Note: playwright + chromium binaries are installed; the chromium binary lives at
# ~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome. If playwright install
# is re-run, the BEWARE warnings about OS support are harmless — the ubuntu24.04
# fallback build works on this system (confirmed 2026-05-06).

_MAX_TEXT_CHARS = 60_000  # ~15k tokens; sufficient for a full legislative page


@tool(
    "browser_fetch",
    "Fetch a web page using a headless Chromium browser. Unlike WebFetch (which "
    "makes a bare HTTP request), browser_fetch loads the page like a real browser: "
    "executes JavaScript, handles redirects, accepts cookies, waits for dynamic "
    "content to render. Use this for pages that WebFetch can't reach — JS-heavy "
    "frontends, sites requiring cookie acceptance, soft paywalls.\n\n"
    "Known limits: Cloudflare bot protection (congress.gov, ncsl.org, ftc.gov) "
    "still blocks headless Chromium. For those sites, use workaround sources "
    "documented in agent/design/source-pipeline.md.\n\n"
    "Args:\n"
    "  url: The URL to fetch.\n"
    "  wait_for_selector: Optional CSS selector to wait for before extracting "
    "text (e.g. 'table.results', '#content'). Useful for pages where the "
    "interesting content loads after DOMContentLoaded.\n"
    "  timeout_ms: Max time to wait for page load in milliseconds (default 30000).\n\n"
    "Returns: page title, final URL after redirects, HTTP status, and the page's "
    "rendered text content (extracted via document.body.innerText — not raw HTML).",
    {
        "url": str,
        "wait_for_selector": str,
        "timeout_ms": int,
    },
)
async def browser_fetch_tool(args):
    url = args.get("url", "")
    wait_for_selector = args.get("wait_for_selector") or None
    timeout_ms = int(args.get("timeout_ms") or 30_000)

    if not url:
        return {
            "content": [{"type": "text", "text": "browser_fetch error: url is required"}]
        }

    try:
        from playwright.async_api import async_playwright  # lazy import; heavy dep

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            ctx = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
                # Accept cookies broadly — helps with GDPR consent walls
                extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
            )
            page = await ctx.new_page()

            response = await page.goto(
                url, timeout=timeout_ms, wait_until="domcontentloaded"
            )
            http_status = response.status if response else "unknown"

            if wait_for_selector:
                try:
                    await page.wait_for_selector(
                        wait_for_selector, timeout=min(timeout_ms, 10_000)
                    )
                except Exception:
                    pass  # Don't fail the whole fetch if the selector never appears

            title = await page.title()
            final_url = page.url
            text = await page.evaluate("() => document.body ? document.body.innerText : ''")

            await browser.close()

        if len(text) > _MAX_TEXT_CHARS:
            text = text[:_MAX_TEXT_CHARS] + f"\n\n[... truncated at {_MAX_TEXT_CHARS} chars ...]"

        result_text = (
            f"URL: {final_url}\n"
            f"HTTP status: {http_status}\n"
            f"Title: {title}\n"
            f"---\n"
            f"{text}"
        )
        return {"content": [{"type": "text", "text": result_text}]}

    except Exception as exc:
        return {
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"browser_fetch error: {type(exc).__name__}: {exc}\n"
                        f"URL attempted: {url}"
                    ),
                }
            ]
        }


# ── scry_mint_with_check ────────────────────────────────────────────────────
#
# Wraps scry_mint with a collision check. Returns the newly-minted ID +
# marker schema (same as raw scry_mint), PLUS:
#   Tier 1 — exact-prefix hits: same prefix~* already in scry__doc
#   Tier 2 — family-slug neighbors: prefix up to last '-' segment
#
# Replicates scry's mint logic directly (sqlite3, no subprocess needed).
# DB path resolved by scanning agent/drivers/@*/scry/data/project.db.

_SCRY_VALID_KINDS = ("entry", "doc", "file", "anchor", "bind")

# kind -> (table holding its ids, columns a warning line shows, order).
# "doc" and "file" are the old names of "entry". A bind's local id is
# file-scoped, so it has no table and no collision check.
_SCRY_ENTRY_IDS = ("scry__doc", "id, summary, status, weight", "weight DESC")
_SCRY_ID_TABLES = {
    "entry": _SCRY_ENTRY_IDS,
    "doc": _SCRY_ENTRY_IDS,
    "file": _SCRY_ENTRY_IDS,
    "anchor": ("scry__anchor", "id, description AS summary", "id"),
}


def _scry_warning_line(row) -> str:
    weighed = f" ({row['status']}, weight {row['weight']})" if "status" in row.keys() else ""
    return f"  • {row['id']}{weighed} — {(row['summary'] or '')[:80]}"


def _scry_db_path() -> Path:
    from .prompt import PROJECT_ROOT
    from agent.lib.scry_path import resolve_project_db
    return resolve_project_db(PROJECT_ROOT)


def _scry_marker_schema(kind: str, ident: str) -> dict:
    # "entry" is the unified kind — replaces legacy "doc" (markdown) and "file" (code).
    # Both legacy kinds still route here for backward compat but generate @scry.entry.
    if kind in ("entry", "doc", "file"):
        return {
            "marker_open": "<!-- @scry.entry",
            "marker_close": "@scry.entry.end -->",
            "fields": {
                "id": ident,
                "kind": "equals the id prefix (e.g. design, spec, lesson, pattern, report, internal, task, milestone, research, code, audit, goal)",
                "summary": "1-2 sentence description (use `>` for folded scalar)",
                "status": "one of: draft, active, approved, stale, complete",
                "weight": "0.0-1.0 importance score",
                "tags": 'YAML list, e.g. ["scope:auth", "topic:security"]',
                "rationale": "why this doc matters (folded scalar OK)",
                "applies": "comma-separated triggers (when to read this)",
                "seeded_questions": "YAML list of starter questions",
            },
            **(suggest_new_doc(ident) if kind in ("entry", "doc")
               else {"suggested_path": f"src/{ident.split('~')[0].split('.')[-1]}.py"}),
        }
    if kind == "anchor":
        return {
            "marker_open": f"<!-- @scry.anchor {ident}",
            "marker_close": "@scry.anchor.end -->",
            "fields": {
                "description": "what this code location represents",
                "seeded_questions": "YAML list",
            },
        }
    if kind == "bind":
        return {
            "marker_line": f"# @scry.bind {ident} <ref>",
            "fields": {
                "id": ident,
                "ref": "target ref, e.g. spec.auth~xyz#FR3 or anchor-name~abc (comma-separate for multiple)",
                "comment": "optional free-form annotation after the ref (single-line form only)",
            },
        }
    return {}


@tool(
    "scry_mint_with_check",
    "PREFERRED over raw scry_mint. Generates a collision-free scry marker ID "
    "(same as scry_mint) and augments the response with existing-marker warnings:\n\n"
    "  Tier 1 — exact-prefix collision: markers with the same prefix already in "
    "scry__doc. If any tier-1 hit is the same logical concept, ABANDON the new ID "
    "and reference the existing marker instead — stranded IDs pollute scry.\n\n"
    "  Tier 2 — family-slug neighbors: related markers in the same slug family "
    "(informational; may reveal related prior work).\n\n"
    "Args:\n"
    "  kind: 'entry', 'anchor', or 'bind' ('doc' and 'file' are old names "
    "for 'entry')\n"
    "  prefix: Human-readable prefix. entry MUST contain a dot "
    "(e.g. 'design.auth-flow', 'task.fix-bug'). anchor/bind must NOT.\n\n"
    "Returns: id, marker schema (same as scry_mint), plus tier-1/tier-2 collision info.",
    {"kind": str, "prefix": str},
)
async def scry_mint_with_check_tool(args):
    import re
    import secrets
    import sqlite3 as _sqlite3

    # Route project.db opens through the A3 PRAGMA-applying helper so
    # WAL+busy_timeout+FK posture is consistent across reflect-mcp call
    # sites (spec.scry-db-safety-net~867b961d#FR1, #DR1).
    from agent.lib.scry_db import connect as _scry_connect

    kind = (args.get("kind") or "").strip()
    prefix = (args.get("prefix") or "").strip()

    # Validate
    if kind not in _SCRY_VALID_KINDS:
        return {"content": [{"type": "text", "text": f"error: invalid kind {kind!r} (expected one of {_SCRY_VALID_KINDS})"}]}
    prefix_re = re.compile(r"^[A-Za-z0-9._-]+$")
    if not prefix_re.match(prefix):
        return {"content": [{"type": "text", "text": f"error: prefix must match [A-Za-z0-9._-]+ (got {prefix!r})"}]}
    has_dot = "." in prefix
    if kind in ("entry", "doc", "file") and not has_dot:
        return {"content": [{"type": "text", "text": f"error: {kind} prefix must contain a dot (got {prefix!r})"}]}
    if kind in ("anchor", "bind") and has_dot:
        return {"content": [{"type": "text", "text": f"error: {kind} prefix must not contain dots (got {prefix!r})"}]}

    db_path = _scry_db_path()
    table, columns, order_by = _SCRY_ID_TABLES.get(kind, (None, None, None))

    # Generate collision-free ID (replicate scry's logic)
    ident = None
    for _ in range(8):
        candidate = f"{prefix}~{secrets.token_hex(4)}"
        row = None
        if table:
            try:
                conn = _scry_connect(db_path, timeout=5)
                row = conn.execute(f"SELECT 1 FROM {table} WHERE id = ? LIMIT 1", (candidate,)).fetchone()
                conn.close()
            except Exception:
                row = None
        if not row:
            ident = candidate
            break
    if ident is None:
        return {"content": [{"type": "text", "text": "error: failed to mint a unique id after 8 attempts"}]}

    schema = _scry_marker_schema(kind, ident)

    # Collision queries
    tier1_lines: list[str] = []
    tier2_lines: list[str] = []
    if table:
        try:
            conn = _scry_connect(db_path, timeout=5)
            conn.row_factory = _sqlite3.Row
            # Tier 1 — exact-prefix collision
            t1 = conn.execute(
                f"SELECT {columns} FROM {table} WHERE id LIKE ? ORDER BY {order_by}",
                (f"{prefix}~%",)
            ).fetchall()
            tier1_lines = [_scry_warning_line(r) for r in t1]
            # Tier 2 — slug-family siblings
            slug = prefix.split(".", 1)[-1] if "." in prefix else prefix
            if "-" in slug:
                family_prefix = prefix.rsplit("-", 1)[0] + "-"
                t2 = conn.execute(
                    f"SELECT {columns} FROM {table} "
                    f"WHERE id LIKE ? AND id NOT LIKE ? ORDER BY {order_by} LIMIT 10",
                    (f"{family_prefix}%", f"{prefix}~%")
                ).fetchall()
                tier2_lines = [_scry_warning_line(r) for r in t2]
            conn.close()
        except Exception as exc:
            tier1_lines = [f"  (collision check failed: {exc})"]

    # Build response text
    import json as _json
    lines = [
        f"id: {ident}",
        "",
        f"schema: {_json.dumps(schema, indent=2)}",
    ]
    if tier1_lines:
        lines += [
            "",
            f"⚠ Tier 1 — markers with this exact prefix ({prefix}~*) already exist:",
        ] + tier1_lines + [
            "",
            "  If any of the above is the same logical concept, ABANDON this fresh ID",
            "  and reference the existing marker instead. Stranded IDs pollute scry.",
        ]
    elif table:
        lines += ["", "Tier 1: no exact-prefix collision — this prefix is fresh."]
    else:
        lines += ["", "Tier 1: not checked — a bind id is local to its file."]

    if tier2_lines:
        lines += ["", f"Tier 2 — neighbors in {prefix.rsplit('-', 1)[0]}-* family (informational):"] + tier2_lines
    elif table:
        lines += ["", "Tier 2: no family-slug neighbors."]

    return {"content": [{"type": "text", "text": "\n".join(lines)}]}


def reflect_mcp_server():
    return create_sdk_mcp_server(
        name="reflect-wake", version="0.1.0",
        tools=[
            sleep_tool,
            budget_tool,
            pause_tool,
            set_focus_tool,
            set_plan_tool,
            set_blocked_tool,
            browser_fetch_tool,
            scry_mint_with_check_tool,
        ]
    )


def sleep_state():
    return dict(_sleep_state)


def reset_sleep_state():
    from . import open_work
    open_work.reset()
    _sleep_state["called"] = False
    _sleep_state["summary"] = None
    _sleep_state["next_wake_at"] = None
