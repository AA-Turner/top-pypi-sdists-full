# @scry.entry
# id: code.dashboard-api-plans~3ea681b0
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:plan",
#        "plan", "plans-page", "plan-view", "scope:reflect-mcp",
#        "reflect-mcp"]
# summary: >
#   GET /api/v1/plans and GET /api/v1/plans/{plan_id}, the data of the
#   dashboard's Plans page (plan design unit P8). The list is
#   plan_view.plan_list: every plan with its state, last activity time,
#   open questions it waits on, counts, open alarm
#   and open disputes, plus counts_text. One plan is plan_view.plan_view
#   of the checked plan, returned as it is (rows of units in layers, each
#   with state, label, waits_on, links, holder, dispute, dependents; the
#   plan's outside blockers, alarm, disputes, diagram) with rendered
#   Markdown beside the text fields (title_html, text_html, gate_html and
#   a dispute's three passages) and counts_text and alarm_text. Both
#   routes return every href, link and design_link as a path (as_paths
#   takes plan_view's fixed host off), so the app opens them in place on
#   any host. Neither route works a state out. A plan that is not found is 404; one that
#   fails the check is 200 with ok false and the check's errors. Login
#   required. No conditional GET: a view depends on the ledger, the
#   followup folders, wake locks and status files of several tracks.
#   Every route here, the block render included, runs inside
#   plan.index_only(): a design id the scry index does not have is not
#   searched for on disk (unit P37).
#   Also: as_paths, links as paths, plans api, plan view api, list_plans, get_plan, PlanViewOut,
#   PlanRow, PlanCards data, /plans endpoint.
# rationale: >
#   The Plans page and the in-document plan block (P13) must show the
#   states the command line shows, so the API passes plan_view through
#   and adds only rendered text.
# applies: >
#   adding a field to a plan card, changing what plan_view returns,
#   debugging an empty Plans page, drawing a plan block in Markdown
# seeded_questions:
#   - "What does GET /api/v1/plans/{id} return?"
#   - "Where does the Plans page get its data?"
#   - "plans api plan_view rows holder links"
# @scry.entry.end
# @scry.bind p8 design.plan-format-and-dispatch~ca6b5fd3#P8
"""/api/v1/plans: every plan, and one plan's status view."""
from __future__ import annotations

import re
from typing import Any, Callable

import yaml
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from agent.cli.ops import plan as plan_ops
from agent.dashboard.api.http import ApiError
from agent.dashboard.core.paths import PATHS
from agent.lib import plan as P
from agent.lib import plan_ledger as L
from agent.lib import plan_view as V
from agent.lib import plan_weave as W
from agent.lib.dashboard_url import dashboard_url


class PlanLink(BaseModel):
    #: message, followup, wake or commit.
    kind: str
    #: None when the dashboard has no page for it: print the label as text.
    href: str | None = None
    label: str


class PlanWait(BaseModel):
    #: unit, question or outside.
    kind: str
    label: str
    unit: str | None = None
    state: str | None = None
    disputed: bool = False
    question: int | None = None
    #: A question's ask page or an outside plan's page; None for none.
    link: str | None = None
    ref: str | None = None
    plan: str | None = None
    plan_title: str | None = None
    plan_state: str | None = None
    unit_title: str | None = None
    unit_state: str | None = None
    landed: bool = False


class PlanDependent(BaseModel):
    plan: str
    plan_title: str | None = None
    plan_state: str | None = None
    units: list[str]
    link: str


class PlanOutside(BaseModel):
    ref: str
    plan: str
    plan_title: str | None = None
    plan_state: str | None = None
    unit: str
    unit_title: str | None = None
    unit_state: str | None = None
    landed: bool = False
    link: str
    label: str
    #: The units of this plan that wait on it.
    waiters: list[str]
    #: Titles of the plans the outside unit itself still waits on.
    waiting_on: list[str]


class PlanDispute(BaseModel):
    unit: str | None = None
    dispute: str
    unit_says: str | None = None
    design_says: str | None = None
    would_differ: str | None = None
    unit_says_html: str = ""
    design_says_html: str = ""
    would_differ_html: str = ""
    owner: str | None = None
    at: str | None = None
    age_minutes: int = 0
    question: int | None = None


class PlanHolder(BaseModel):
    track: str
    instance: int | None = None
    live: bool
    focus: str | None = None


# The figures of unit P15, as plan_view worked them out (design 4.4). The
# browser prints ``text``; it computes none.
class PlanEstimate(BaseModel):
    cost_usd: float | None = None
    turns: int | None = None
    wall_clock_min: float | None = None
    preview: bool = False
    text: str


class PlanUnitEta(BaseModel):
    at: str
    text: str
    at_least: bool = False
    #: Why the ETA is a lower bound; "" when it is not.
    at_least_why: str = ""


class PlanActual(BaseModel):
    cost_usd: float | None = None
    turns: float | None = None
    wall_clock_min: float | None = None
    text: str


class PlanEstimateSum(BaseModel):
    cost_usd: float | None = None
    turns: int | None = None
    wall_clock_min: float | None = None
    covered: int
    total: int
    preview: bool = False
    text: str


class PlanActualSum(BaseModel):
    cost_usd: float | None = None
    covered: int
    total: int
    text: str


class PlanPathEta(BaseModel):
    at: str | None = None
    minutes: int | None = None
    in_text: str | None = None
    at_least: bool = False
    #: Why the ETA is a lower bound; "" when it is not.
    at_least_why: str = ""
    preview: bool = False
    text: str


class PlanRow(BaseModel):
    id: str
    title: str
    title_html: str = ""
    track: str | None = None
    gate: str | None = None
    gate_html: str = ""
    state: str
    reason: str | None = None
    reason_ref: str | None = None
    #: The words to print for the state, e.g. "held (disagreement)".
    label: str
    waits_on: list[PlanWait]
    lands_after: list[str]
    waiters: list[str]
    exported: bool
    dependents: list[PlanDependent]
    failed_reason: str | None = None
    dropped_reason: str | None = None
    #: The failed or dropped reason, rendered; "" for any other unit.
    text_html: str = ""
    dispute: PlanDispute | None = None
    links: list[PlanLink]
    followup_path: str | None = None
    instance: int | None = None
    holder: PlanHolder | None = None
    #: The unit's owner track while it is paused: a warning, not a state.
    paused_track: str | None = None
    estimate: PlanEstimate | None = None
    eta: PlanUnitEta | None = None
    actual_cost: PlanActual | None = None
    reopened: int = 0
    text: str


class PlanViewOut(BaseModel):
    ok: bool = True
    errors: list[str] = []
    plan: str
    title: str | None = None
    owner: str | None = None
    state: str = "unreadable"
    counts: dict[str, int] = {}
    counts_text: str = ""
    total: int = 0
    alarm: dict[str, Any] | None = None
    alarm_text: str = ""
    disputes: list[PlanDispute] = []
    dispute_count: int = 0
    # None only for a plan whose block fails the check.
    estimate: PlanEstimateSum | None = None
    eta: PlanPathEta | None = None
    actual_cost: PlanActualSum | None = None
    rows: list[list[PlanRow]] = []
    outside: list[PlanOutside] = []
    dropped: list[PlanRow] = []
    diagram: list[str] = []
    link: str = ""
    design_link: str = ""


class PlanRenderIn(BaseModel):
    #: The text inside one ``plan`` fence.
    text: str


class PlanRenderError(BaseModel):
    #: Counted from the first line inside the fence; None for the block.
    line: int | None = None
    code: str
    message: str


class PlanRenderOut(BaseModel):
    ok: bool
    errors: list[PlanRenderError] = []
    #: True when the plan the block names has been accepted.
    sent: bool = False
    #: ``link`` is "" when no document and no ledger has the block's id.
    plan_view: PlanViewOut | None = None


class PlanNode(BaseModel):
    plan: str
    unit: str


class PlanEdge(BaseModel):
    """A line of the graph: ``waiter`` waits on ``blocker`` of another plan."""
    blocker: PlanNode
    waiter: PlanNode
    landed: bool = False


class PlanGraphOut(BaseModel):
    #: False when nothing is drawn; ``errors`` says why, as the check does.
    ok: bool
    errors: list[str] = []
    #: Rule 3a errors of the plans drawn, shown above the drawing.
    notes: list[str] = []
    plan: str
    #: False for a plan with no outside edge: the page of the one plan.
    woven: bool = False
    #: One plan_view per plan drawn, in column order.
    bands: list[PlanViewOut] = []
    rows: list[list[PlanNode]] = []
    edges: list[PlanEdge] = []


class PlanListEntry(BaseModel):
    plan: str
    title: str | None = None
    state: str
    counts: dict[str, int]
    counts_text: str
    total: int
    alarm: bool
    disputes: int
    tracks: list[str] = []
    #: The newest ledger event, or the document's last write for a plan
    #: with no ledger.
    updated_at: str | None = None
    #: Open questions the plan waits on: its accept question, and those a
    #: unit that has not landed is blocked by.
    questions: list[int] = []
    path: str | None = None
    error: str | None = None
    link: str


class PlanList(BaseModel):
    plans: list[PlanListEntry]


def _dispute(d: dict | None, md: Callable[[str], str]) -> dict | None:
    if not d:
        return None
    out = dict(d)
    for k in ("unit_says", "design_says", "would_differ"):
        out[f"{k}_html"] = md(str(d[k])) if d.get(k) else ""
    return out


def _row(r: dict, md: Callable[[str], str]) -> dict:
    out = dict(r)
    out["title_html"] = md(r["title"]) if r.get("title") else ""
    out["gate_html"] = md(r["gate"]) if r.get("gate") else ""
    reason = r.get("dropped_reason") or r.get("failed_reason")
    out["text_html"] = md(str(reason)) if reason else ""
    out["dispute"] = _dispute(r.get("dispute"), md)
    return out


def view_out(view: dict, render_md: Callable[[str], str]) -> dict:
    """``plan_view``'s result with rendered text beside it. No state, no
    order and no label is worked out here."""
    out = dict(view)
    out["rows"] = [[_row(r, render_md) for r in layer]
                   for layer in view["rows"]]
    out["dropped"] = [_row(r, render_md) for r in view["dropped"]]
    out["disputes"] = [_dispute(d, render_md) for d in view["disputes"]]
    out["counts_text"] = V.counts_text(view["counts"], view["total"])
    out["alarm_text"] = V._alarm_text(view["alarm"]) if view["alarm"] else ""
    out.update(ok=True, errors=[])
    return out


def _is_address(key: str) -> bool:
    return key in ("href", "link") or key.endswith("_link")


def as_paths(data, key: str = ""):
    """``data`` with the dashboard's host taken off every ``href``,
    ``link`` and ``..._link``. ``plan_view`` writes its links on one fixed
    address (``dashboard_url()``), which is right for the command line, the
    MCP tool and messages. The app follows a link in place only when its
    origin is the page's own, so the routes of this module return paths
    (design section 8; P13's render route calls this too). A link on any
    other host is returned as it is."""
    if isinstance(data, dict):
        return {k: as_paths(v, k) for k, v in data.items()}
    if isinstance(data, list):
        return [as_paths(v, key) for v in data]
    dash = dashboard_url()
    if isinstance(data, str) and _is_address(key) and (
            data == dash or data.startswith(dash + "/")):
        return data[len(dash):] or "/"
    return data


@P.index_only()
def read_plans() -> PlanList:
    rows = []
    for p in V.plan_list(PATHS.root):
        rows.append(PlanListEntry(**as_paths(
            {**p, "counts_text": V.counts_text(p["counts"], p["total"])})))
    return PlanList(plans=rows)


@P.index_only()
def read_plan(plan_id: str, render_md: Callable[[str], str]) -> PlanViewOut:
    res = plan_ops.load_checked(plan_id, PATHS.root, drawing=True)
    if res["path"] is None:
        raise ApiError(404, "not_found", f"no plan {plan_id}")
    plan = res["plan"]
    if plan is None:
        # The document is there and its block fails the check: the page
        # says why, as `reflect plan status` does.
        return PlanViewOut(ok=False, errors=res["errors"], plan=plan_id)
    return PlanViewOut(**as_paths(view_out(
        V.plan_view(plan, root=PATHS.root), render_md)))


@P.index_only()
def read_graph(plan_id: str, render_md: Callable[[str], str]) -> PlanGraphOut:
    got = W.weave(plan_id, PATHS.root)
    if got is None:
        raise ApiError(404, "not_found", f"no plan {plan_id}")
    if got["errors"]:
        return PlanGraphOut(ok=False, errors=got["errors"], plan=plan_id)
    bands = [PlanViewOut(**as_paths(view_out(
        V.plan_view(p, root=PATHS.root), render_md))) for p in got["plans"]]
    landed = {(b.plan, r.id) for b in bands for layer in b.rows
              for r in layer if r.state == "landed"}
    node = lambda n: PlanNode(plan=n[0], unit=n[1])  # noqa: E731
    return PlanGraphOut(
        ok=True, notes=got["notes"], plan=plan_id, woven=got["woven"],
        bands=bands,
        rows=[[node(n) for n in row] for row in got["rows"]],
        edges=[PlanEdge(blocker=node(a), waiter=node(b), landed=a in landed)
               for a, b in got["edges"]])


#: The most of one block the render route reads.
MAX_BLOCK_BYTES = 64 * 1024

#: A plan is named by its design's scry id. The id names a ledger file, so
#: a block's own ``plan:`` is read for nothing else until it has this shape.
_PLAN_ID_RE = re.compile(
    r"^[a-z][a-z0-9-]*\.[A-Za-z0-9._-]+~[0-9a-f]{8}$")


def _has_alias(text: str) -> bool:
    """True for a YAML alias. A plan needs none, and a few lines of them
    expand to more memory than the block's size limit suggests."""
    try:
        return any(isinstance(e, yaml.AliasEvent)
                   for e in yaml.parse(text, Loader=yaml.SafeLoader))
    except (yaml.YAMLError, RecursionError):
        return False  # the parser reports it, with its line


def _refused(errors) -> PlanRenderOut:
    return PlanRenderOut(ok=False, errors=[PlanRenderError(
        line=e.line, code=e.code, message=e.message) for e in errors])


@P.index_only()
def render_block(text: str, render_md: Callable[[str], str]) -> PlanRenderOut:
    """One ``plan`` block, checked alone and drawn by ``plan_view``
    (design 8.1). Nothing is written."""
    if len(text.encode("utf-8")) > MAX_BLOCK_BYTES:
        raise ApiError(413, "too_large", "a plan block over 64 KB is not drawn")
    if _has_alias(text):
        return _refused([P.PlanIssue(
            "yaml_alias", "a plan block does not use YAML aliases")])
    root = PATHS.root
    try:
        plan = P.parse_plan_body(text)
    except P.PlanParseError as exc:
        return _refused(exc.errors)
    except RecursionError:
        return _refused([P.PlanIssue("bad_yaml", "the block is nested too "
                                     "deeply to read")])
    if plan.id and not _PLAN_ID_RE.match(plan.id):
        return _refused([P.PlanIssue(
            "plan_id_bad", f"plan: {plan.id!r} is not the scry id of a "
            "design", plan.block_line)])
    resolver = P.make_resolver(root)
    errors = P.drawing_errors(P.check_plan(
        plan, tracks=P.load_tracks(root), questions=P.load_questions(root),
        resolver=resolver, root=root, block_only=True))
    if errors:
        return _refused(errors)
    view = view_out(V.plan_view(plan, root=root, resolver=resolver,
                                block_view=True), render_md)
    sent = L.is_accepted(plan.id, root)
    if not sent and P.resolve_design(plan.id, root) is None:
        view["link"] = view["design_link"] = ""
    return PlanRenderOut(ok=True, sent=sent,
                         plan_view=PlanViewOut(**as_paths(view)))


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/plans", response_model=PlanList, operation_id="list_plans")
    def list_plans(_email: str = Depends(require_user)):
        return read_plans()

    @router.post("/plans/render", response_model=PlanRenderOut,
                 operation_id="render_plan_block",
                 responses={413: {"description": "Block over 64 KB"}})
    def render_plan_block(body: PlanRenderIn,
                          _email: str = Depends(require_user)):
        return render_block(body.text, render_md)

    @router.get("/plans/{plan_id}", response_model=PlanViewOut,
                operation_id="get_plan",
                responses={404: {"description": "No such plan"}})
    def get_plan(plan_id: str, _email: str = Depends(require_user)):
        return read_plan(plan_id, render_md)

    @router.get("/plans/{plan_id}/graph", response_model=PlanGraphOut,
                operation_id="get_plan_graph",
                responses={404: {"description": "No such plan"}})
    def get_plan_graph(plan_id: str, _email: str = Depends(require_user)):
        return read_graph(plan_id, render_md)

    return router
