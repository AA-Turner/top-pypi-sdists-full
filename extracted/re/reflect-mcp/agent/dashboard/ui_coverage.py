# <!-- @scry.entry
# id: code.dashboard-ui-coverage~bbd4b4a7
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:coverage-check"
#   - "coverage-check"
#   - "topic:route-map"
#   - "route-map"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The coverage check of the React dashboard migration (unit M3, design
#   4.3 and 5.6). Puts every route of the FastAPI app in one class: page
#   (a legacy page handler carrying a serve_ui route id), spa-only, the
#   /ui/ asset route, excluded (the music routes, by manifest id),
#   permanent (section 3's server routes), endpoint (JSON or bytes kept
#   as they are, /api/v1) or legacy-only (deleted with the legacy
#   dashboard). check() reports a route in no class, a manifest covered
#   id that names no page, an excluded id that names no route, and a
#   spa_only entry that clashes with a page. uncovered_pages() lists the
#   page ids React does not cover yet, which cutover (X1) needs empty.
#   Also: route classification, coverage manifest check, covered ids,
#   excluded music routes, permanent server routes, legacy only routes,
#   route map 5.6, uncovered pages, cutover precondition, React
#   migration M3.
# rationale: >
#   A route added without a class, or a manifest id that names nothing,
#   would let the two UIs drift apart silently; the test that runs this
#   fails the land instead.
# applies: >
#   adding a dashboard route, deleting a legacy route, porting a page to
#   React, checking cutover readiness, debugging a coverage test failure
# seeded_questions:
#   - "Why does the dashboard coverage test fail after I added a route?"
#   - "Which dashboard pages are not yet covered by React?"
#   - "route classes page permanent endpoint legacy-only"
#   - "manifest covered id names no route"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end -->
"""Coverage check: every dashboard route has exactly one class.

When you add a route, add it to the table that fits below (or give a
page handler ``@serve_ui("<id>")``). The test in
tests/test_dashboard_ui_gate.py fails on any route in no class.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from agent.dashboard import icons, ui_gate

API_PREFIX = "/api/v1"

# Section 3: server routes for good, never React pages.
PERMANENT: frozenset[tuple[str, str]] = frozenset({
    *icons.ROUTES, ("GET", "/healthz"),
    # A redirect to /w/<install-id>/<wake> (split CS16), no page of its own.
    ("GET", "/w/{track}/{install}/{wake}"),
    ("GET", "/login"), ("POST", "/login"), ("POST", "/login/verify"),
    # A demo box's emailed sign-in link, and the originator's send page for
    # the demo boxes (agent/lib/demo_boxes): Python pages, no React twin.
    ("GET", "/login/link"), ("POST", "/login/link"),
    ("GET", "/demo-boxes"), ("POST", "/demo-boxes"),
    ("POST", "/api/inbox-reply"), ("POST", "/api/external-inbox"),
    # Called by the voice provider with the webhook secret, never by a page.
    ("POST", "/voice/tools/ask_reflect"),
    ("POST", "/voice/tools/list_reflect_asks"),
    ("POST", "/voice/tools/dashboard_help"),
    ("POST", "/voice/tools/now"),
    ("POST", "/voice/tools/claude_limits"),
    ("POST", "/voice/tools/box_status"),
    ("POST", "/voice/tools/hypermock"),
    ("POST", "/voice/tools/wake_brief"),
    ("POST", "/voice/tools/running_wakes"),
    ("POST", "/voice/tools/list_open_questions"),
    ("POST", "/voice/tools/show_question"),
    ("POST", "/voice/tools/check_already_answered"),
    ("POST", "/voice/tools/answer_question"),
    ("POST", "/voice/tools/withdraw_question"),
    ("POST", "/voice/tools/channel_info"),
    ("POST", "/voice/tools/track_config"),
    ("POST", "/voice/tools/look_at_image"),
    ("POST", "/voice/tools/scry_sql"),
    ("POST", "/voice/tools/query"),
    ("POST", "/voice/tools/find_document"),
    ("POST", "/voice/tools/post_link"),
    ("POST", "/voice/tools/add_to_reflect_ask"),
    ("POST", "/voice/tools/list_activity"),
    ("POST", "/voice/tools/read"),
    ("POST", "/voice/tools/mark_read"),
    ("GET", "/scry/{scry_id:path}"), ("GET", "/doc/{scry_id}"),
    ("GET", "/msg/{msg_id}"),
    ("GET", "/mocks/{scry_id:path}"),
    ("GET", "/preview/{project}"), ("GET", "/preview/{project}/{path:path}"),
    ("GET", "/files/{n_str}/{filename}"),
    # Old link to the Commitments list: answers 301 to /commitments
    # (originator request d7242f07, 2026-12-18).
    ("GET", "/followups"),
})

# Route map rows marked "keeps path": JSON or bytes endpoints React uses
# as they are. Everything under /api/v1 is in this class too.
ENDPOINT: frozenset[tuple[str, str]] = frozenset({
    # The text-to-3D model maker (its page is a static mock folder).
    ("GET", "/api/model3d/health"), ("GET", "/api/model3d/worker.js"),
    ("POST", "/api/model3d/generate"), ("GET", "/api/model3d/models"),
    ("GET", "/api/model3d/models/{ident}"),
    ("POST", "/ui/load-report"),
    ("POST", "/files/new"), ("PUT", "/files/{n_str}/{filename}"),
    ("POST", "/files/{n_str}/done"),
    ("POST", "/files/{n_str}/uploads"), ("GET", "/files/{n_str}/uploads/{upload_id}"),
    ("PUT", "/files/{n_str}/uploads/{upload_id}"), ("DELETE", "/files/{n_str}/uploads/{upload_id}"),
    ("GET", "/voice/session"), ("POST", "/voice/session/register"),
    ("POST", "/voice/session/heartbeat"), ("POST", "/voice/session/ended"),
    # Why a call ended before the agent spoke (the provider's words).
    ("GET", "/voice/session/why"),
    # A fresh connect token when a Gemini Live call reconnects.
    ("POST", "/voice/session/token"),
    ("GET", "/voice/sessions"), ("POST", "/voice/sessions/{session_id}/end"),
    ("DELETE", "/voice/session"), ("POST", "/voice/ask"),
    ("GET", "/voice/jobs"), ("GET", "/voice/asks"), ("GET", "/voice/job/{job_id}"),
    ("GET", "/voice/job/{job_id}/history"),
    ("POST", "/voice/job/{job_id}/delivered"), ("DELETE", "/voice/job/{job_id}"),
    ("POST", "/voice/track-update/{update_id}/spoken"),
    ("POST", "/voice/alarm/{alarm_id}/spoken"),
    ("POST", "/voice/asks/read"), ("POST", "/voice/asks/pulled-claim"),
    # The Asks page (/asks): its rows, and a tap on a question's option button.
    ("GET", "/voice/asks/index"), ("POST", "/voice/asks/question-answer"),
    ("POST", "/voice/job/{job_id}/addendum"),
    ("POST", "/voice/deliver/claim"), ("POST", "/voice/deliver/unclaim"),
    ("GET", "/voice/feed"), ("GET", "/voice/unread"), ("POST", "/voice/render"),
    ("POST", "/voice/turns/log"), ("POST", "/voice/search"),
    # A line typed to the Overseer with no call, answered as text
    # (voice_text.py).
    ("POST", "/voice/text"),
    # @reflect in the Overseer chat (reflect_chat.py): the chat's turns,
    # and a queued line (a line that is exactly /clear resets the session).
    ("GET", "/voice/reflect/chat"), ("POST", "/voice/reflect/send"), ("POST", "/voice/reflect/convert"), ("POST", "/voice/reflect/speak"), ("GET", "/voice/reflect/chime.wav"),
    # Spoken "at reflect" (reflect_voice.py): the cached Acknowledged clip
    # and the page's routing measurements.
    ("GET", "/voice/reflect/ack.mp3"), ("POST", "/voice/reflect/spoken-log"),
    # and the page telling the server a routed line is open (no ask for it).
    ("POST", "/voice/reflect/routed"),
    ("GET", "/voice/reflect/feed-pending"), ("POST", "/voice/reflect/feed-seen"),
    # The Overseer's memory across calls (voice_context.py): the window's
    # rows for the transcript, and start fresh.
    ("GET", "/voice/context"), ("DELETE", "/voice/context"), ("POST", "/voice/display"),
    # Weblab voice-multi-pane: the rows another pane wrote since a cursor.
    ("GET", "/voice/live"), ("POST", "/voice/live/words"), ("WS", "/voice/live/ws"),
    # Weblab voice-multi-pane, phone live words: a single-use Scribe token.
    ("POST", "/voice/scribe/token"),
    ("POST", "/voice/session/state"), ("POST", "/voice/session/command"),
    # dashboard_help, scry_sql, and list_activity, read and mark_read, for a call
    # whose tools run in the page: the voice engine posts to them with
    # the dashboard login.
    ("POST", "/voice/help"),
    ("POST", "/voice/now"),
    ("POST", "/voice/claude-limits"),
    ("POST", "/voice/box-status"),
    ("GET", "/voice/hypermock/recent"),
    ("GET", "/voice/hypermock/job/{job_id}"),
    ("POST", "/voice/hypermock"),
    ("POST", "/voice/wake-brief"),
    ("POST", "/voice/running-wakes"),
    ("POST", "/voice/list-open-questions"),
    ("POST", "/voice/show-question"),
    ("POST", "/voice/answer-question"),
    ("POST", "/voice/withdraw-question"),
    ("POST", "/voice/check-already-answered"),
    ("POST", "/voice/post-link"),
    ("GET", "/voice/post-link/pending"),
    ("GET", "/voice/steps/pending"),
    ("POST", "/voice/channel-info"),
    ("POST", "/voice/questions/current"),
    ("GET", "/voice/questions/settled"),
    ("POST", "/voice/track-config"),
    ("POST", "/voice/scry"),
    ("POST", "/voice/query"),
    ("POST", "/voice/find"),
    ("POST", "/voice/look"),
    ("POST", "/voice/look/read"),
    ("POST", "/voice/images/describe"),
    ("POST", "/voice/images/look"),
    ("GET", "/voice/look/wait"),
    ("POST", "/voice/look/other"),
    ("POST", "/voice/look/shot"),
    ("POST", "/voice/look/used"),
    ("POST", "/voice/activity/{name}"),
    # The clean-track recorder: the engine posts each recorded user turn;
    # a signed-in user plays a stored file back (voice_audio.py).
    ("POST", "/voice/audio"), ("GET", "/voice/audio/{conversation_id}/{filename}"),
    # The Settings voice picker plays each voice's sample (voice_catalogue.py).
    ("GET", "/voice/samples/{provider}/{filename}"),
})

# Route map rows marked "legacy only", /relay (not ported) and
# voice-lab (deleted in X2): served under C and T1 alike, deleted with
# the legacy dashboard.
LEGACY_ONLY: frozenset[tuple[str, str]] = frozenset({
    ("GET", "/api/changed"), ("GET", "/api/auto-refresh.js"),
    ("POST", "/inbox/mark-all-read"), ("POST", "/inbox/set-preview"),
    ("GET", "/w/{track}/{wake}/more"),
    ("POST", "/channels/post"), ("GET", "/channels/posts"),
    ("GET", "/analytics/static/{filename}"), ("GET", "/insights/static/{filename}"),
    ("POST", "/drop"), ("POST", "/settings/weblab"),
    ("GET", "/voice/framed"), ("GET", "/voice/static/{filename}"),
    ("GET", "/relay"), ("POST", "/relay/control/new"),
    ("GET", "/relay/{session_id}"), ("POST", "/relay/{session_id}/send"),
    ("POST", "/relay/{session_id}/key"), ("GET", "/relay/{session_id}/more"),
    ("WS", "/relay/{session_id}/voice"),
    ("GET", "/voice-lab"), ("GET", "/voice-lab/voices"),
    ("GET", "/voice-lab/session"), ("POST", "/voice-lab/results"),
})

# The music exclusion note's routes, by the ids the manifest's
# "excluded" list uses.
EXCLUDED: dict[tuple[str, str], str] = {
    ("GET", "/voice/music/search"): "voice-music-search",
    ("GET", "/voice/music/stream/{tid}"): "voice-music-stream",
    ("GET", "/voice/music/file/{filename}"): "voice-music-file",
    ("GET", "/voice/music/log"): "voice-music-log",
    ("POST", "/voice/music/log"): "voice-music-log",
}

# FastAPI's own documentation routes, if a build turns them on.
_FRAMEWORK = frozenset({"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"})


def _methods(route) -> list[str]:
    ms = getattr(route, "methods", None)
    if ms is None:
        return ["WS"]
    return sorted(m for m in ms if m != "HEAD") or ["GET"]


@dataclass
class Coverage:
    classes: dict[tuple[str, str], str] = field(default_factory=dict)
    pages: dict[str, list[str]] = field(default_factory=dict)   # id -> paths
    problems: list[str] = field(default_factory=list)

    def uncovered_pages(self, manifest: dict) -> list[str]:
        covered = set(manifest.get("covered") or ())
        return sorted(rid for rid in self.pages if rid not in covered)


def classify(app) -> Coverage:
    cov = Coverage()
    for route in app.routes:
        path = getattr(route, "path", None)
        if path is None or path in _FRAMEWORK:
            continue
        endpoint = getattr(route, "endpoint", None)
        rid = ui_gate.route_id_of(endpoint) if endpoint else None
        spa_rid = getattr(endpoint, ui_gate.SPA_ONLY_ATTR, None)
        for m in _methods(route):
            key = (m, path)
            if rid:
                cls = f"page:{rid}"
                cov.pages.setdefault(rid, []).append(path)
            elif spa_rid:
                cls = f"spa-only:{spa_rid}"
            elif getattr(endpoint, ui_gate.ASSET_ATTR, False):
                cls = "asset"
            elif key in EXCLUDED:
                cls = f"excluded:{EXCLUDED[key]}"
            elif key in PERMANENT:
                cls = "permanent"
            elif path == API_PREFIX or path.startswith(API_PREFIX + "/") or key in ENDPOINT:
                cls = "endpoint"
            elif key in LEGACY_ONLY:
                cls = "legacy-only"
            else:
                cov.problems.append(
                    f"{m} {path} has no class: give the page handler @serve_ui(<id>) "
                    f"or add it to a table in agent/dashboard/ui_coverage.py")
                continue
            cov.classes[key] = cls
    return cov


def check(app, manifest: dict) -> Coverage:
    """Classify the app's routes and check a manifest against them."""
    cov = classify(app)
    page_ids = set(cov.pages)
    excluded_ids = set(EXCLUDED.values())
    routes_with_excluded = {v for k, v in EXCLUDED.items()
                            if any(c == f"excluded:{v}" for c in cov.classes.values())}
    for rid in manifest.get("covered") or ():
        if rid not in page_ids:
            cov.problems.append(f"manifest covers {rid!r}, which names no page route")
    for rid in manifest.get("excluded") or ():
        if rid not in excluded_ids:
            cov.problems.append(f"manifest excludes {rid!r}, which is not a known excluded id")
        elif rid not in routes_with_excluded:
            cov.problems.append(f"manifest excludes {rid!r}, whose routes no longer exist")
    for entry in manifest.get("spa_only") or ():
        rid = entry.get("id") if isinstance(entry, dict) else None
        if rid in page_ids:
            cov.problems.append(f"spa_only {rid!r} is also a legacy page id")
        path = ui_gate.spa_route_path(entry.get("path")) if isinstance(entry, dict) else None
        if path is None:
            cov.problems.append(f"spa_only entry has a path the gate cannot serve: {entry!r}")
            continue
        owner = cov.classes.get(("GET", path))
        if owner is not None and owner != f"spa-only:{rid}":
            cov.problems.append(f"spa_only {rid!r} path {path} is already {owner}")
    return cov
