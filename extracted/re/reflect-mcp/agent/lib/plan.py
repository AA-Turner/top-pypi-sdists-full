# @scry.entry
# id: code.plan-parser-check-layers~ba6aa3ef
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:dependent-directives", "dependent-directives", "scope:substrate", "kind:code", "code"]
# summary: >
#   Reads the fenced `plan` block of a design document: units with id,
#   deliverable, track, blocked_by, lands_after, questions, gates. Gives
#   parse_plan, check_plan (the hard errors of design section 3.4) and
#   layers (the originator's row-after-deepest-blocker rule). Also: plan
#   parser, plan check, unit graph, blocked_by, layering, longest path,
#   resolve design id, reflect plan check.
# rationale: >
#   One format that code reads makes sending a whole dependency tree the
#   default (design.plan-format-and-dispatch~ca6b5fd3, build unit P1).
# applies: reading or checking a plan block, adding a plan rule, layering units
# seeded_questions:
#   - "How is the plan block parsed?"
#   - "What does reflect plan check refuse?"
# @scry.entry.end
"""Plan block parser, checker and layering (plan design section 3, 9).

A plan is the fenced block whose info string is exactly ``plan`` in a
document with a ``@scry.entry`` marker. It holds intent only; progress
is in the ledger (``agent/lib/plan_ledger.py``).
"""
from __future__ import annotations

import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

import yaml

UNIT_ID_RE = re.compile(r"^[A-Z]{1,3}[0-9]{1,3}$")
FENCE_RE = re.compile(r"^(`{3,})\s*(\S*)\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
MARKER_ID_RE = re.compile(r"^\s*(?:#\s*)?id:\s*(\S+)\s*$", re.M)
DELIVERABLE_MAX = 120
TITLE_MAX = 40
# The benchmark categories a unit's ``category`` may hold (design 3.3, 4.4).
# The same eight as VALID_CATEGORIES in agent/runtime/benchmark/bmk1_schema.py;
# tests/test_benchmark_plan_adopt.py fails when the two differ.
CATEGORIES = ("spec-writing", "code-shipping", "design", "investigation",
              "review", "ops", "ambient", "benchmark")
DEFAULT_CATEGORY = "code-shipping"


@dataclass
class PlanIssue:
    code: str
    message: str
    line: int | None = None

    def __str__(self) -> str:
        at = f"line {self.line}: " if self.line else ""
        return f"{at}{self.code}: {self.message}"


class PlanParseError(Exception):
    """The document holds no readable plan block."""

    def __init__(self, errors: list[PlanIssue]):
        self.errors = errors
        super().__init__("; ".join(str(e) for e in errors))


@dataclass
class Unit:
    id: str
    title: str = ""
    track: str | None = None
    blocked_by: list[str] = field(default_factory=list)
    lands_after: list[str] = field(default_factory=list)
    blocked_by_question: list[int] = field(default_factory=list)
    delivers: str | None = None
    section: str | None = None
    gate: str | None = None
    dropped: str | None = None
    exported: bool = False
    auto: bool = False
    refs: list[str] = field(default_factory=list)
    # The benchmark category of the unit's deliverable (design 4.4). Not
    # part of ``unit_hash``: the hash covers the directive's text only.
    category: str = DEFAULT_CATEGORY
    line: int | None = None

    @property
    def deliverable(self) -> str:
        """The unit's one-line name (the field was called ``deliverable``
        before the plan design renamed it ``title``)."""
        return self.title

    @property
    def is_gate(self) -> bool:
        return self.gate is not None

    def delivers_text(self) -> str:
        return (self.delivers or self.title).strip()


@dataclass
class Plan:
    id: str
    title: str
    shared: list[str]
    units: list[Unit]
    owner: str = "architect"
    refs: list[str] = field(default_factory=list)
    text: str = ""
    path: Path | None = None
    block_line: int = 1
    doc_id: str | None = None
    parse_issues: list[PlanIssue] = field(default_factory=list)

    def unit(self, uid: str) -> Unit | None:
        for u in self.units:
            if u.id == uid:
                return u
        return None


def _doc_marker_id(text: str) -> str | None:
    head = text.split("@scry.entry.end", 1)[0]
    if "@scry.entry" not in head:
        return None
    m = MARKER_ID_RE.search(head)
    return m.group(1) if m else None


def find_blocks(text: str) -> list[tuple[int, str]]:
    """``(first body line number, body)`` of each fence tagged ``plan``."""
    out: list[tuple[int, str]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        ticks, info = m.group(1), m.group(2)
        j = i + 1
        while j < len(lines) and not re.match(
                r"^" + ticks + r"`*\s*$", lines[j]):
            j += 1
        if info == "plan":
            out.append((i + 2, "\n".join(lines[i + 1:j])))
        i = j + 1
    return out


def _strs(v, name: str, issues: list[PlanIssue], line) -> list[str]:
    if v is None:
        return []
    if v == "all":
        return ["all"]
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return list(v)
    issues.append(PlanIssue("bad_type", f"{name} must be a list of text",
                            line))
    return []


def _refs(v, name: str, issues: list[PlanIssue], line) -> list[str]:
    """``refs`` is a list of non-empty strings; anything else is an error."""
    if v is None:
        return []
    if isinstance(v, list) and all(isinstance(x, str) and x.strip()
                                   for x in v):
        return [x.strip() for x in v]
    issues.append(PlanIssue("bad_type", f"{name} must be a list of "
                            "non-empty strings", line))
    return []


def parse_plan_text(text: str, path: Path | None = None) -> Plan:
    blocks = find_blocks(text)
    if not blocks:
        raise PlanParseError([PlanIssue(
            "no_plan_block", "no fenced block with the info string "
            "`plan` (an indented or `yaml` block is not read)")])
    if len(blocks) > 1:
        raise PlanParseError([PlanIssue(
            "two_plan_blocks", f"{len(blocks)} `plan` blocks; a document "
            "holds at most one more than one", blocks[1][0] - 1)])
    start, body = blocks[0]
    return parse_plan_body(body, start, text, path)


def parse_plan_body(body: str, start: int = 1, text: str | None = None,
                    path: Path | None = None) -> Plan:
    """The plan of one block's body. ``start`` is the line number of the
    body's first line and ``text`` the document that holds it; a block
    drawn on its own (the dashboard) has neither, so its errors count from
    the block's first line."""
    text = body if text is None else text
    try:
        data = yaml.safe_load(body)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        ln = start + (mark.line if mark else 0)
        raise PlanParseError([PlanIssue("bad_yaml", str(exc).splitlines()[0]
                                        if str(exc) else "invalid YAML", ln)])
    if not isinstance(data, dict):
        raise PlanParseError([PlanIssue(
            "bad_type", "the plan block must be a YAML mapping", start)])
    issues: list[PlanIssue] = []
    units: list[Unit] = []
    raw_units = data.get("units")
    if not isinstance(raw_units, list):
        issues.append(PlanIssue("bad_type", "units must be a list", start))
        raw_units = []
    for k, ru in enumerate(raw_units):
        if not isinstance(ru, dict):
            issues.append(PlanIssue("bad_type", f"unit {k + 1} is not a "
                                    "mapping", start))
            continue
        uline = _unit_line(body, start, ru.get("id"), k)
        qs = ru.get("blocked_by_question") or []
        if not isinstance(qs, list) or not all(
                isinstance(q, int) and not isinstance(q, bool) for q in qs):
            issues.append(PlanIssue("bad_type", "blocked_by_question must "
                                    "be a list of numbers", uline))
            qs = []
        units.append(Unit(
            id=str(ru.get("id", "")),
            title=str(ru.get("title") or ru.get("deliverable") or ""),
            track=(str(ru["track"]) if ru.get("track") else None),
            blocked_by=_strs("all" if ru.get("blocked_by") == "all"
                             else ru.get("blocked_by"), "blocked_by",
                             issues, uline),
            lands_after=_strs(ru.get("lands_after"), "lands_after", issues,
                              uline),
            blocked_by_question=list(qs),
            delivers=(str(ru["delivers"]) if ru.get("delivers") else None),
            section=(str(ru["section"]) if ru.get("section") else None),
            gate=(str(ru["gate"]) if ru.get("gate") else None),
            dropped=(str(ru["dropped"]) if ru.get("dropped") else None),
            exported=ru.get("exported") is True,
            auto=ru.get("auto") is True,
            refs=_refs(ru.get("refs"), "refs", issues, uline),
            category=(str(ru["category"]) if ru.get("category")
                      else DEFAULT_CATEGORY),
            line=uline))
    plan = Plan(
        id=str(data.get("plan") or ""), title=str(data.get("title") or ""),
        shared=_strs(data.get("shared"), "shared", issues, start),
        units=units, owner=str(data.get("owner") or "architect"),
        refs=_refs(data.get("refs"), "refs", issues, start),
        text=text, path=path, block_line=start,
        doc_id=_doc_marker_id(text), parse_issues=issues)
    _expand_all(plan)
    return plan


def _expand_all(plan: Plan) -> None:
    """``blocked_by: all`` on an auto gate means every unit that is not
    dropped and not an auto gate, so the list needs no editing when units
    are added. On any other unit it stays literal and check refuses it."""
    for u in plan.units:
        if u.auto and u.is_gate and "all" in u.blocked_by:
            rest = [x for x in u.blocked_by if x != "all"]
            every = [o.id for o in plan.units if o is not u
                     and not o.dropped and not (o.auto and o.is_gate)]
            u.blocked_by = rest + [x for x in every if x not in rest]


def _unit_line(body: str, start: int, uid, k: int) -> int:
    for n, ln in enumerate(body.splitlines()):
        if re.match(r"^\s*-\s*id:\s*" + re.escape(str(uid)) + r"\s*$", ln):
            return start + n
    return start


def parse_plan(path: str | Path) -> Plan:
    p = Path(path)
    return parse_plan_text(p.read_text(encoding="utf-8"), p)


def _scry_db(root: Path) -> Path | None:
    """The scry index of a checkout: ``.scry/data/project.db``."""
    for rel in (".scry/data/project.db", ".scry/project.db"):
        f = root / rel
        if f.is_file() and f.stat().st_size > 0:
            return f
    return None


_INDEX_ONLY: ContextVar[bool] = ContextVar("plan_index_only", default=False)


@contextmanager
def index_only():
    """Every ``resolve_design`` inside answers from the index alone, also
    the ones made by a resolver that code further down builds for itself.
    For a dashboard request: its id comes from a reader or a message, and
    a search for an id nobody has walks all of ``agent/`` (design section
    8.1, unit P37). A command does not use it: a wake checks a design
    seconds after writing it, before the index has the file."""
    token = _INDEX_ONLY.set(True)
    try:
        yield
    finally:
        _INDEX_ONLY.reset(token)


def resolve_design(design_id: str, root: str | Path,
                   search: bool = True) -> Path | None:
    """The file of a design id: scry's index first, then a search of
    ``agent/`` for a file named for the id or carrying it in its marker.
    With ``search`` False, or inside ``index_only()``, a checkout that has
    an index is not searched. One with no index is searched either way."""
    root = Path(root)
    db = _scry_db(root)
    if db is not None:
        try:
            import sqlite3
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            try:
                row = con.execute(
                    "SELECT current_path FROM scry__doc WHERE id=? AND "
                    "current_path IS NOT NULL", (design_id,)).fetchone()
            finally:
                con.close()
            if row and (root / row[0]).is_file():
                return root / row[0]
        except Exception:  # noqa: BLE001 - the file search below still runs
            pass
        if not search or _INDEX_ONLY.get():
            return None
    agent = root / "agent"
    if not agent.is_dir():
        return None
    for hit in agent.rglob(f"{design_id}*.md"):
        return hit
    short = design_id.rsplit("~", 1)[-1]
    for hit in agent.rglob(f"*{short}*.md"):
        if _doc_marker_id(hit.read_text(encoding="utf-8", errors="ignore")
                          ) == design_id:
            return hit
    return None


# ── graph helpers ───────────────────────────────────────────────────────
def live_units(plan: Plan) -> list[Unit]:
    return [u for u in plan.units if not u.dropped]


def _live_ids(plan: Plan) -> set[str]:
    return {u.id for u in live_units(plan)}


def blockers(plan: Plan, uid: str) -> list[str]:
    u = plan.unit(uid)
    live = _live_ids(plan)
    return sorted((b for b in (u.blocked_by if u else []) if b in live),
                  key=_idkey)


def waiters(plan: Plan, uid: str) -> list[str]:
    return sorted((u.id for u in live_units(plan) if uid in u.blocked_by),
                  key=_idkey)


def neighbors(plan: Plan, uid: str) -> list[str]:
    """Blockers and waiters, gates and dropped units excluded: the units
    that must be sent in the same batch (closure rule, design 5.5)."""
    out = set(blockers(plan, uid)) | set(waiters(plan, uid))
    return sorted((x for x in out if not plan.unit(x).is_gate), key=_idkey)


def _idkey(uid: str):
    m = re.match(r"^([A-Z]+)([0-9]+)$", uid)
    return (m.group(1), int(m.group(2))) if m else (uid, 0)


def layers(plan: Plan) -> list[list[str]]:
    """Rows of unit ids: a unit sits on the row after its deepest blocker.
    Only ``blocked_by`` counts; dropped units are left out."""
    live = _live_ids(plan)
    level: dict[str, int] = {}

    def lv(uid: str, seen: tuple = ()) -> int:
        if uid in level:
            return level[uid]
        if uid in seen:
            raise ValueError("cycle at " + uid)
        bs = [b for b in plan.unit(uid).blocked_by if b in live]
        level[uid] = 0 if not bs else 1 + max(lv(b, seen + (uid,))
                                              for b in bs)
        return level[uid]

    for uid in live:
        lv(uid)
    rows: list[list[str]] = [[] for _ in range((max(level.values()) + 1)
                                               if level else 0)]
    for uid in sorted(live, key=_idkey):
        rows[level[uid]].append(uid)
    return rows


def weave_layers(plans: list[Plan], skip: frozenset = frozenset()
                 ) -> list[list[tuple[str, str]]]:
    """``layers`` over several plans (design 8, P17): rows of ``(plan id,
    unit id)``, a unit on the row after its deepest blocker, counting the
    qualified blockers that name a live unit of a plan in ``plans``. ``skip``
    holds ``(plan id, qualified ref)`` pairs that fail the check and count
    for nothing. Within a row, plans keep the order given. Raises
    ValueError on a cycle."""
    by_id: dict[str, Plan] = {}
    for p in plans:
        by_id[p.id] = p
        if p.doc_id:
            by_id.setdefault(p.doc_id, p)
    order = {p.id: i for i, p in enumerate(plans)}

    def preds(n: tuple[str, str]) -> list[tuple[str, str]]:
        p = by_id[n[0]]
        out = []
        for b in p.unit(n[1]).blocked_by:
            if not is_qualified(b):
                q, other = b, p
            elif (p.id, b) in skip or split_qualified(b) is None:
                continue
            else:
                doc, q = split_qualified(b)
                other = by_id.get(doc)
            if other is not None and q in _live_ids(other):
                out.append((other.id, q))
        return out

    nodes = [(p.id, u.id) for p in plans for u in live_units(p)]
    level: dict[tuple[str, str], int] = {}
    seen: set[tuple[str, str]] = set()
    for start in nodes:  # iterative: a long chain must not overflow
        stack = [start]
        while stack:
            n = stack[-1]
            if n in level:
                stack.pop()
                continue
            bs = preds(n)
            todo = [b for b in bs if b not in level]
            if not todo:
                level[n] = 1 + max((level[b] for b in bs), default=-1)
                seen.discard(n)
                stack.pop()
                continue
            if n in seen:
                raise ValueError(f"cycle at {n[0]}#{n[1]}")
            seen.add(n)
            stack.extend(todo)
    rows: list[list[tuple[str, str]]] = [[] for _ in range(
        (max(level.values()) + 1) if level else 0)]
    for n in sorted(nodes, key=lambda n: (order[n[0]], _idkey(n[1]))):
        rows[level[n]].append(n)
    return rows


def _find_cycle(plan: Plan) -> list[str] | None:
    ids = {u.id for u in plan.units}
    state: dict[str, int] = {}

    def walk(uid: str, path: list[str]):
        state[uid] = 1
        for b in plan.unit(uid).blocked_by:
            if b not in ids:
                continue
            if state.get(b) == 1:
                return path[path.index(b):] + [b] if b in path else [b, uid]
            if b not in state:
                found = walk(b, path + [b])
                if found:
                    return found
        state[uid] = 2
        return None

    for u in plan.units:
        if u.id not in state:
            found = walk(u.id, [u.id])
            if found:
                return found
    return None


# ── other plans: qualified ids, resolver, cross-plan cycles ─────────────
QUALIFIED_RE = re.compile(
    r"^(?P<doc>[a-z][a-z0-9-]*\.[A-Za-z0-9._-]+~[0-9a-f]{8})"
    r"#(?P<unit>[A-Z]{1,3}[0-9]{1,3})$")


class PlanLookupError(Exception):
    """A qualified id names a document that cannot be read as a plan.
    ``kind`` is ``missing`` (no such document) or ``no_block`` (it has no
    plan block, or the block does not parse)."""

    def __init__(self, kind: str, message: str):
        self.kind = kind
        super().__init__(message)


def is_qualified(ref: str) -> bool:
    return "#" in ref or "~" in ref


def split_qualified(ref: str) -> tuple[str, str] | None:
    """``("design.x~hash", "R4")`` for a well-formed qualified id."""
    m = QUALIFIED_RE.match(ref)
    return (m.group("doc"), m.group("unit")) if m else None


def outside_blockers(plan: Plan, uid: str) -> list[tuple[str, str]]:
    """The qualified blockers of a unit as ``(design id, unit id)``,
    in the order written; malformed ones are left out (check refuses
    them)."""
    u = plan.unit(uid)
    out = []
    for b in (u.blocked_by if u else []):
        q = split_qualified(b) if is_qualified(b) else None
        if q and q not in out:
            out.append(q)
    return out


def make_resolver(root: str | Path, search: bool = True):
    """A resolver for ``check_plan``: design id -> Plan, or raises
    ``PlanLookupError``. Each document is read once per resolver.
    ``search`` is ``resolve_design``'s."""
    cache: dict[str, Plan | PlanLookupError] = {}

    def resolve(doc_id: str) -> Plan:
        if doc_id not in cache:
            path = resolve_design(doc_id, root, search)
            if path is None:
                cache[doc_id] = PlanLookupError(
                    "missing", f"no document with the marker id {doc_id}")
            else:
                try:
                    cache[doc_id] = parse_plan(path)
                except PlanParseError as exc:
                    cache[doc_id] = PlanLookupError(
                        "no_block", f"{doc_id} holds no readable plan "
                        f"block: {exc}")
        hit = cache[doc_id]
        if isinstance(hit, PlanLookupError):
            raise hit
        return hit

    return resolve


def _try(resolver, doc_id: str) -> Plan | None:
    try:
        return resolver(doc_id)
    except PlanLookupError:
        return None


def _qualified_issues(plan: Plan, u: Unit, ref: str,
                      resolver, root=None) -> list[PlanIssue]:
    """Rule 3a for one qualified ``blocked_by`` id."""
    q = split_qualified(ref)
    if q is None:
        return [PlanIssue("qualified_blocker_malformed", f"{u.id}: "
                          f"blocked_by names {ref}; a qualified id is "
                          "design.name~hash#R4", u.line)]
    doc, uid = q
    if doc in (plan.id, plan.doc_id):
        return [PlanIssue("qualified_blocker_self", f"{u.id}: blocked_by "
                          f"names {ref}, a unit of this plan; write the "
                          f"id unqualified ({uid})", u.line)]
    if resolver is None:
        return [PlanIssue("qualified_blocker_unchecked", f"{u.id}: "
                          f"blocked_by names {ref} but no resolver was "
                          "given to read that plan", u.line)]
    try:
        other = resolver(doc)
    except PlanLookupError as exc:
        code = ("outside_plan_missing" if exc.kind == "missing"
                else "outside_plan_no_block")
        return [PlanIssue(code, f"{u.id}: blocked_by names {ref}: {exc}",
                          u.line)]
    ou = other.unit(uid)
    where = f'unit {uid} of plan "{other.title}"'
    if ou is None:
        return [PlanIssue("outside_unit_missing", f"{u.id}: blocked_by "
                          f"names {ref}; {doc} has no unit {uid}", u.line)]
    if ou.dropped:
        return [PlanIssue("outside_unit_dropped", f"{u.id}: {where} is "
                          f"dropped ({ou.dropped})", u.line)]
    if not ou.exported:
        return [PlanIssue("outside_unit_not_exported", f"{u.id}: {where} "
                          "is not `exported: true`; only an exported unit "
                          "may be named from another plan", u.line)]
    if root is not None:
        from agent.lib import plan_ledger as L  # it imports this module
        if uid not in L.export_records(L.read_events(other.id, root)):
            return [PlanIssue(
                "outside_unit_not_recorded", f"{u.id}: {where} has no "
                "export record, so it is not exported yet; its owner "
                f"({other.owner}) runs `reflect plan export {other.id} "
                f"{uid}`", u.line)]
    return []


def _export_issues(plan: Plan, root: Path) -> tuple[list[PlanIssue],
                                                    list[PlanIssue]]:
    """``(errors, warnings)`` of an exported unit (design 3.4 rule 10 and
    12.1): ``export_edited`` when the block's ``delivers`` differs from the
    export record, ``exported_unit_in_use`` when a unit an accepted plan
    names is dropped, gone or no longer exported, and the warning
    ``export_unrecorded``."""
    from agent.lib import plan_ledger as L  # plan_ledger imports this module
    errs: list[PlanIssue] = []
    warns: list[PlanIssue] = []
    records = L.export_records(L.read_events(plan.id, root))
    for uid, rec in records.items():
        u = plan.unit(uid)
        now = (u.delivers or "").strip() if u else ""
        if u is not None and now and now != rec.get("delivers"):
            errs.append(PlanIssue(
                "export_edited", f"{uid}: delivers is {now!r} but the unit "
                f"was exported as {rec.get('delivers')!r}. Put that text "
                "back, or commit the design and run `reflect plan "
                f"revise-export {plan.id} {uid} --reason \"<why>\"`",
                u.line))
        if u is not None and u.exported and not u.dropped:
            continue
        users = [f"{', '.join(ids)} of {other.title!r}"
                 for other, ids in dependents(plan.id, uid, root)
                 if L.is_accepted(other.id, root)]
        if users:
            errs.append(PlanIssue(
                "exported_unit_in_use", f"{uid} is "
                + ("not in the block" if u is None else
                   "dropped" if u.dropped else "not `exported: true`")
                + f", and an accepted plan names it ({'; '.join(users)}). "
                "Keep the id as an exported auto gate that lands when its "
                "replacements land", u.line if u else plan.block_line))
    for u in plan.units:
        if u.exported and u.delivers and not u.dropped and u.id not in records:
            warns.append(PlanIssue(
                "export_unrecorded", f"{u.id}: exported: true with no export "
                "record, so no other plan can name it yet; commit the design "
                f"and run `reflect plan export {plan.id} {u.id}`", u.line))
    return errs, warns


def _label(p: Plan, uid: str) -> str:
    return f"{p.title or p.id}:{uid}"


def cross_plan_cycles(plan: Plan, resolver) -> tuple[list[str], list[str]]:
    """Cycles that run through two or more plans, found by following
    qualified ids outward from ``plan`` (design 3.4 rule 4).

    Returns ``(errors, warnings)``: each a cycle written in order with
    each unit qualified by its plan title. A cycle that runs through one
    of this plan's units is an error; one found in other plans on the way
    is a warning. A cycle inside one plan is left to ``_find_cycle``."""
    plans: dict[str, Plan] = {plan.id: plan}

    def get(pid: str) -> Plan | None:
        if pid not in plans:
            p = _try(resolver, pid) if resolver else None
            if p is not None:
                plans[p.id] = p
                plans.setdefault(pid, p)
            else:
                plans[pid] = None  # type: ignore[assignment]
        return plans[pid]

    Node = tuple[str, str]
    edges: dict[Node, list[Node]] = {}

    def succ(n: Node) -> list[Node]:
        if n in edges:
            return edges[n]
        edges[n] = []
        p = get(n[0])
        u = p.unit(n[1]) if p else None
        out: list[Node] = []
        for b in (u.blocked_by if u and not u.dropped else []):
            if is_qualified(b):
                q = split_qualified(b)
                if q is None or get(q[0]) is None:
                    continue
                tp = get(q[0])
                tu = tp.unit(q[1])
                if tu is None or tu.dropped:
                    continue
                out.append((tp.id, q[1]))
            else:
                bu = p.unit(b) if p else None
                if bu is not None and not bu.dropped:
                    out.append((p.id, b))
        edges[n] = out
        return out

    start = [(plan.id, u.id) for u in live_units(plan)]
    order: list[Node] = []
    seen: set[Node] = set()
    stack = list(reversed(start))
    while stack:  # reach every node first, so edges are all known
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        order.append(n)
        stack.extend(reversed(succ(n)))
    # Tarjan's strongly connected components, iterative.
    index: dict[Node, int] = {}
    low: dict[Node, int] = {}
    on: set[Node] = set()
    comp_stack: list[Node] = []
    comps: list[list[Node]] = []
    counter = [0]
    for root_n in order:
        if root_n in index:
            continue
        work = [(root_n, iter(edges[root_n]))]
        index[root_n] = low[root_n] = counter[0]
        counter[0] += 1
        comp_stack.append(root_n)
        on.add(root_n)
        while work:
            n, it = work[-1]
            adv = False
            for m in it:
                if m not in index:
                    index[m] = low[m] = counter[0]
                    counter[0] += 1
                    comp_stack.append(m)
                    on.add(m)
                    work.append((m, iter(edges[m])))
                    adv = True
                    break
                if m in on:
                    low[n] = min(low[n], index[m])
            if adv:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[n])
            if low[n] == index[n]:
                comp = []
                while True:
                    m = comp_stack.pop()
                    on.discard(m)
                    comp.append(m)
                    if m == n:
                        break
                comps.append(comp)

    def cycle_through(n: Node, members: set[Node]) -> list[Node]:
        """Shortest cycle from ``n`` back to ``n`` inside a component."""
        prev: dict[Node, Node] = {}
        queue = [n]
        while queue:
            cur = queue.pop(0)
            for m in edges[cur]:
                if m not in members:
                    continue
                if m == n:
                    chain = [cur]
                    while chain[-1] != n:
                        chain.append(prev[chain[-1]])
                    chain.reverse()  # n ... cur
                    return chain + [n]
                if m not in prev:
                    prev[m] = cur
                    queue.append(m)
        return [n, n]

    errs: list[str] = []
    warns: list[str] = []
    for comp in comps:
        members = set(comp)
        if len({pid for pid, _ in members}) < 2:
            continue
        mine = sorted((m for m in members if m[0] == plan.id),
                      key=lambda m: _idkey(m[1]))
        anchor = mine[0] if mine else sorted(
            members, key=lambda m: (m[0], _idkey(m[1])))[0]
        cyc = cycle_through(anchor, members)
        text = " <- ".join(_label(plans[p], u) for p, u in cyc)
        if mine:
            errs.append(text)
        else:
            names = sorted({plans[p].title or p for p, _ in members})
            warns.append(f"a cycle among plans {', '.join(names)}, not "
                         f"through this plan: {text}")
    return errs, warns


def _plan_files(root: Path, needle: str) -> list[Path]:
    """Documents that hold a ``plan`` fence and mention ``needle`` (a
    qualified id). scry's full-text index finds them by the id's hash
    (no directory walk); a walk of ``agent/`` runs only when there is no
    index."""
    hash_ = needle.split("#", 1)[0].rsplit("~", 1)[-1]
    paths: list[Path] = []
    db = _scry_db(root)
    if db is not None and re.fullmatch(r"[0-9a-f]{8}", hash_):
        try:
            import sqlite3
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            try:
                rows = con.execute(
                    "SELECT path FROM scry__file_fts WHERE scry__file_fts "
                    "MATCH ? LIMIT 500", (f'"{hash_}"',)).fetchall()
            finally:
                con.close()
            paths = [root / r[0] for r in rows
                     if r[0].endswith(".md") and (root / r[0]).is_file()]
        except Exception:  # noqa: BLE001 - fall back to the walk
            db = None
    if db is None or not paths and not re.fullmatch(r"[0-9a-f]{8}", hash_):
        base = root / "agent"
        paths = list(base.rglob("*.md")) if base.is_dir() else []
    out = []
    for f in paths:
        try:
            t = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "```plan" in t and needle in t:
            out.append(f)
    return out


def dependents(plan_id: str, unit: str, root: str | Path
               ) -> list[tuple[Plan, list[str]]]:
    """The plans whose blocks name ``unit`` of ``plan_id`` by a qualified
    id, each with the ids of its units that do. Reads documents, never
    ledgers, so a draft plan and an accepted plan look the same
    (design 12.1)."""
    root = Path(root)
    want = f"{plan_id}#{unit}"
    out: list[tuple[Plan, list[str]]] = []
    seen: set[str] = set()
    for f in _plan_files(root, want):
        try:
            other = parse_plan(f)
        except PlanParseError:
            continue
        if other.id in seen or other.id == plan_id:
            continue
        seen.add(other.id)
        names = [u.id for u in live_units(other) if want in u.blocked_by]
        if names:
            out.append((other, sorted(names, key=_idkey)))
    return sorted(out, key=lambda t: t[0].id)


# ── sections ────────────────────────────────────────────────────────────
def _headings(text: str) -> list[tuple[int, int, str]]:
    """``(line index, level, text)`` for each heading outside fences."""
    out, in_fence = [], False
    for i, ln in enumerate(text.splitlines()):
        if FENCE_RE.match(ln) and ln.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(ln)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def _section_heading(plan: Plan, u: Unit) -> tuple[int, int] | None:
    for i, lvl, txt in _headings(plan.text):
        if u.section:
            if txt == u.section:
                return i, lvl
        elif txt.startswith(u.id + ".") or txt.startswith(u.id + " "):
            return i, lvl
    return None


def section_text(plan: Plan, uid: str) -> str:
    """The text under the unit's heading, up to the next heading of the
    same or a higher level; empty when the heading does not exist."""
    u = plan.unit(uid)
    hit = _section_heading(plan, u) if u else None
    if not hit:
        return ""
    start, level = hit
    lines = plan.text.splitlines()
    heads = [h for h in _headings(plan.text) if h[0] > start and h[1] <= level]
    end = heads[0][0] if heads else len(lines)
    return "\n".join(lines[start + 1:end]).strip("\n")


def shared_text(plan: Plan) -> str:
    """The ``shared`` headings of the document, copied verbatim."""
    out = []
    lines = plan.text.splitlines()
    for want in plan.shared:
        for i, lvl, txt in _headings(plan.text):
            if txt == want or txt.lstrip("0123456789. ") == want:
                nxt = [h for h in _headings(plan.text)
                       if h[0] > i and h[1] <= lvl]
                end = nxt[0][0] if nxt else len(lines)
                out.append("#" * lvl + " " + txt + "\n\n"
                           + "\n".join(lines[i + 1:end]).strip("\n"))
                break
    return "\n\n".join(out)


# ── refs (design 3.3, 3.4, 5.6.7) ───────────────────────────────────────
SCRY_REF_RE = re.compile(
    r"^(?P<id>[a-z][a-z0-9-]*\.[A-Za-z0-9._-]+~[0-9a-f]{8})"
    r"(?:#(?P<frag>\S+))?$")
QUESTION_NUM_RE = re.compile(
    r"\bquestions?\s+#?(\d+(?:\s*(?:,|and|&)\s*#?\d+)*)|\bQ(\d+)\b",
    re.I)


@dataclass
class RefResult:
    """What one ``refs`` string is and whether it resolves. P3 builds the
    directive's links from ``kind``, ``id``, ``fragment``, ``path``, ``url``."""
    ref: str
    kind: str                 # scry | url | path
    ok: bool
    reason: str = ""          # why it does not resolve; empty when ok
    id: str | None = None
    fragment: str | None = None
    path: str | None = None   # project-relative path (scry file or path ref)
    url: str | None = None
    newer: list[str] = field(default_factory=list)  # superseding ids


def _scry_rows(root: Path, doc_id: str):
    """``(current_path, [ids that supersede it])`` or None if unknown
    or the index is unreadable."""
    db = _scry_db(root)
    if db is None:
        return None
    try:
        import sqlite3
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            row = con.execute("SELECT current_path FROM scry__doc WHERE "
                              "id=?", (doc_id,)).fetchone()
            if row is None:
                return None
            newer = [r[0] for r in con.execute(
                "SELECT from_id FROM scry__rel WHERE to_id=? AND "
                "predicate='supersedes' ORDER BY from_id", (doc_id,))]
        finally:
            con.close()
        return row[0], newer
    except Exception:  # noqa: BLE001 - an unreadable index means unknown
        return None


def resolve_ref(ref: str, root: str | Path | None = None) -> RefResult:
    """Resolve one ``refs`` string by its shape, without leaving the
    machine (a URL is parsed, never fetched)."""
    from urllib.parse import urlparse
    ref = (ref or "").strip()
    if ref.startswith(("http://", "https://")):
        bad = (not urlparse(ref).netloc) or re.search(r"\s", ref)
        return RefResult(ref, "url", not bad, "malformed URL" if bad else "",
                         url=ref)
    root = Path(root) if root is not None else None
    m = SCRY_REF_RE.match(ref)
    if m:
        did, frag = m.group("id"), m.group("frag")
        if root is None:
            return RefResult(ref, "scry", False, "no project root to look "
                             "the id up in", id=did, fragment=frag)
        hit = _scry_rows(root, did)
        if hit is None:
            return RefResult(ref, "scry", False, f"scry id {did} is not "
                             "in the index", id=did, fragment=frag)
        return RefResult(ref, "scry", True, id=did, fragment=frag,
                         path=hit[0], newer=hit[1])
    if ref.startswith("/") or ".." in Path(ref).parts or ".." in ref:
        return RefResult(ref, "path", False, "a path must be relative to "
                         "the project root and have no `..`", path=ref)
    if root is None or not (root / ref).exists():
        return RefResult(ref, "path", False, f"path {ref} does not exist "
                         "under the project root", path=ref)
    return RefResult(ref, "path", True, path=ref)


def _duplicate_sent_warnings(plan: Plan, root: Path) -> list[PlanIssue]:
    """``duplicate_sent`` (design 5.2): on an accepted plan, a unit whose
    ledger has a second ``sent`` event with no ``retry_of`` was sent twice
    by two dispatches at once. A duplicate is any ``sent`` of the unit,
    other than its first, with no ``retry_of``, wherever it stands among
    the unit's events. One warning for a unit names its current message
    (its latest ``sent`` that has ``retry_of``, or else its first) and
    each duplicate. It is shown while the unit is not landed and not
    dropped: once the unit has landed the copy needs no decision, and the
    ledger is never edited, so nothing else would clear it."""
    from agent.lib import plan_ledger as L  # plan_ledger imports this module
    events = L.read_events(plan.id, root)
    if not any(e.get("event") == "accepted" for e in events):
        return []
    sent: dict[str, list[dict]] = {}
    last: dict[str, str] = {}
    for e in events:
        if e.get("event") in ("sent", "landed", "failed") and e.get("unit"):
            last[e["unit"]] = e["event"]
            if e["event"] == "sent":
                sent.setdefault(e["unit"], []).append(e)
    out: list[PlanIssue] = []
    for uid, evs in sent.items():
        u = plan.unit(uid)
        if u is None or u.dropped or last[uid] == "landed":
            continue
        message, dups = evs[0], []
        for e in evs[1:]:
            if e.get("retry_of"):
                message = e
            else:
                dups.append(e)
        if not dups:
            continue
        ids = ", ".join(str(e.get("msg_id")) for e in dups)
        out.append(PlanIssue(
            "duplicate_sent", f"{uid} has {len(dups) + 1} sent events and "
            f"no retry: its message is {message.get('msg_id')} and the "
            f"duplicate is {ids}. Tell {u.track} which copy to set aside",
            u.line))
    return out


def _ref_warnings(plan: Plan, root: Path,
                  seen: dict[str, RefResult]) -> list[PlanIssue]:
    out: list[PlanIssue] = []

    def one(where: str, i: int, ref: str, line):
        r = seen.get(ref) or seen.setdefault(ref, resolve_ref(ref, root))
        if not r.ok:
            out.append(PlanIssue("ref_unresolved", f"ref {where} "
                                 f"refs[{i}]: {r.reason}", line))
        elif r.newer:
            out.append(PlanIssue("ref_superseded", f"ref {where} "
                                 f"refs[{i}]: {r.id} is superseded by "
                                 f"{', '.join(r.newer)}", line))

    for i, ref in enumerate(plan.refs):
        one("header", i, ref, plan.block_line)
    for u in plan.units:
        for i, ref in enumerate(u.refs):
            one(u.id, i, ref, u.line)
    return out


def question_numbers(text: str) -> list[int]:
    """Question numbers a text names: ``question 139``, ``questions 139
    and 140``, ``Q139``."""
    out: list[int] = []
    for m in QUESTION_NUM_RE.finditer(text or ""):
        grp = m.group(1) or m.group(2)
        for n in re.findall(r"\d+", grp):
            if int(n) not in out:
                out.append(int(n))
    return out


def _question_warnings(plan: Plan, root: Path,
                       states: Mapping[int, str],
                       seen: dict[str, RefResult]) -> list[PlanIssue]:
    """``question_withdrawn``: a unit's section, a shared section or a
    ref'd design names a question the registry shows withdrawn or does
    not know."""
    out: list[PlanIssue] = []

    def bad(nums):
        return [n for n in nums if n not in states
                or states[n] == "withdrawn"]

    def ref_texts(refs):
        for ref in refs:
            r = seen.get(ref) or seen.setdefault(ref, resolve_ref(ref, root))
            if r.ok and r.kind == "scry" and r.path and \
                    (root / r.path).is_file():
                yield ref, (root / r.path).read_text(
                    encoding="utf-8", errors="ignore")

    def report(src: str, nums, line):
        for n in bad(nums):
            why = "is withdrawn" if n in states else "is not in the registry"
            out.append(PlanIssue("question_withdrawn", f"{src} names "
                                 f"question {n}, which {why}", line))

    report("the shared sections", question_numbers(shared_text(plan)),
           plan.block_line)
    for ref, txt in ref_texts(plan.refs):
        report(f"ref {ref}", question_numbers(txt), plan.block_line)
    for u in plan.units:
        if u.dropped or u.is_gate:
            continue
        report(f"{u.id}'s section", question_numbers(
            section_text(plan, u.id)), u.line)
        for ref, txt in ref_texts(u.refs):
            report(f"{u.id} ref {ref}", question_numbers(txt), u.line)
    return out


# ── check ───────────────────────────────────────────────────────────────
def check_plan(plan: Plan, tracks: Mapping[str, str] | None = None,
               questions: Iterable[int] | None = None,
               resolver=None, root=None,
               question_states=None,
               block_only: bool = False) -> list[PlanIssue]:
    """Hard errors of design 3.4 (see ``check_plan_full`` for the
    warnings too). ``tracks`` maps a track name to ``ok`` or ``paused``;
    ``questions`` is the set of known question numbers. Either one left as
    None skips that check. ``resolver`` reads the plan a qualified id
    names (``make_resolver(root)``)."""
    return check_plan_full(plan, tracks, questions, resolver, root,
                           question_states, block_only)[0]


def drawing_errors(errors: Iterable[PlanIssue]) -> list[PlanIssue]:
    """The check's errors that stop a plan being drawn.  A paused owner
    track is a temporary state, not a broken plan (question 1041): the
    plan draws, its units carry the warning (``plan_view``'s
    ``paused_track``), and a send still refuses."""
    return [e for e in errors if e.code != "track_paused"]


def check_plan_full(plan: Plan, tracks: Mapping[str, str] | None = None,
                    questions: Iterable[int] | None = None,
                    resolver=None, root=None,
                    question_states=None,
                    block_only: bool = False) -> tuple[list[PlanIssue],
                                                       list[PlanIssue]]:
    """``(errors, warnings)``; a warning never stops anything. ``root``
    turns on the ref warnings (``ref_unresolved``, ``ref_superseded``)
    and ``duplicate_sent``, which reads the plan's ledger under it;
    ``question_states`` (number -> state, ``load_question_states``) turns
    on ``question_withdrawn`` too. ``block_only`` checks one block with no
    document around it (design 8.1): the checks that need the whole
    document or compare it with what was sent (unit sections, the export
    records, ref and ledger warnings, the embedded diagram) are left to
    ``reflect plan check``."""
    warns: list[PlanIssue] = []
    es: list[PlanIssue] = list(plan.parse_issues)
    ln = plan.block_line
    if plan.doc_id and plan.id != plan.doc_id:
        es.append(PlanIssue("plan_id_mismatch", f"plan: is {plan.id!r} but "
                            f"the document's marker id is {plan.doc_id!r}",
                            ln))
    if not plan.id:
        es.append(PlanIssue("plan_id_mismatch", "plan: is missing", ln))
    if not plan.title:
        es.append(PlanIssue("title_missing", "title: is missing", ln))
    elif len(plan.title) > TITLE_MAX:
        es.append(PlanIssue("title_long", f"title is {len(plan.title)} "
                            f"characters; the limit is {TITLE_MAX}", ln))
    if len(plan.units) < 2:
        es.append(PlanIssue("too_few_units", "a plan has at least two "
                            "units; one unit is not a plan", ln))
    seen: set[str] = set()
    for u in plan.units:
        if not UNIT_ID_RE.match(u.id):
            es.append(PlanIssue("unit_id_malformed", f"unit id {u.id!r} "
                                "must match ^[A-Z]{1,3}[0-9]{1,3}$", u.line))
        if u.id in seen:
            es.append(PlanIssue("unit_id_repeated", f"unit id {u.id} "
                                "appears twice", u.line))
        seen.add(u.id)
    ids = {u.id for u in plan.units}
    known_q = set(questions) if questions is not None else None
    for u in plan.units:
        if not u.title or "\n" in u.title.strip():
            es.append(PlanIssue("unit_title_bad", f"{u.id}: title is one "
                                "non-empty line", u.line))
        elif len(u.title) > DELIVERABLE_MAX:
            es.append(PlanIssue("unit_title_long", f"{u.id}: title is "
                                f"{len(u.title)} characters; the limit is "
                                f"{DELIVERABLE_MAX}", u.line))
        if u.exported and not u.delivers:
            es.append(PlanIssue("exported_no_delivers", f"{u.id}: exported "
                                "needs delivers:", u.line))
        if u.auto and not u.is_gate:
            es.append(PlanIssue("auto_not_gate", f"{u.id}: auto is for a "
                                "gate", u.line))
        if u.category not in CATEGORIES:
            es.append(PlanIssue("unit_category_bad", f"{u.id}: category "
                                f"{u.category!r} is not one of "
                                f"{', '.join(CATEGORIES)}", u.line))
        if "all" in u.blocked_by:
            es.append(PlanIssue("all_not_auto_gate", f"{u.id}: blocked_by: "
                                "all is allowed on an auto gate only",
                                u.line))
        for field_, vals in (("blocked_by", u.blocked_by),
                             ("lands_after", u.lands_after)):
            for b in vals:
                if b == "all":
                    continue
                if is_qualified(b):
                    if field_ == "lands_after":
                        es.append(PlanIssue(
                            "lands_after_qualified", f"{u.id}: lands_after "
                            f"names {b}; it takes unqualified ids only",
                            u.line))
                    else:
                        es.extend(_qualified_issues(plan, u, b, resolver,
                                                    root))
                elif b not in ids:
                    es.append(PlanIssue("unknown_blocker", f"{u.id}: "
                                        f"{field_} names {b}, which is not "
                                        "in the plan", u.line))
                elif b == u.id:
                    es.append(PlanIssue("cycle", f"{u.id} <- {u.id}",
                                        u.line))
        if u.is_gate == bool(u.track):
            es.append(PlanIssue("gate_track", f"{u.id}: a gate has gate: "
                                "and no track; any other unit has a track "
                                "and no gate:", u.line))
        if u.track and tracks is not None:
            st = tracks.get(u.track)
            if st is None:
                es.append(PlanIssue("track_missing", f"{u.id}: track "
                                    f"{u.track!r} does not exist", u.line))
            elif st == "paused":
                es.append(PlanIssue("track_paused", f"{u.id}: track "
                                    f"{u.track!r} is paused", u.line))
        if known_q is not None:
            for q in u.blocked_by_question:
                if q not in known_q:
                    es.append(PlanIssue("unknown_question", f"{u.id}: "
                                        f"question {q} is not in the "
                                        "registry", u.line))
        if not block_only and not u.is_gate and not u.dropped and \
                not section_text(plan, u.id).strip():
            es.append(PlanIssue("no_section", f"{u.id}: no heading "
                                f"{u.section or u.id + '.'!r} with text "
                                "under it; a directive with no body is not "
                                "a directive", u.line))
    cyc = _find_cycle(plan)
    if cyc:
        es.append(PlanIssue("cycle", " <- ".join(cyc), ln))
    if resolver is not None and any(
            is_qualified(b) for u in plan.units for b in u.blocked_by):
        cerrs, cwarns = cross_plan_cycles(plan, resolver)
        es.extend(PlanIssue("cycle", c, ln) for c in cerrs)
        warns.extend(PlanIssue("cycle_elsewhere", c, ln) for c in cwarns)
    if root is not None and not block_only:
        xerrs, xwarns = _export_issues(plan, Path(root))
        es.extend(xerrs)
        warns.extend(xwarns)
        seen: dict[str, RefResult] = {}
        warns.extend(_ref_warnings(plan, Path(root), seen))
        warns.extend(_duplicate_sent_warnings(plan, Path(root)))
        if question_states is not None:
            warns.extend(_question_warnings(plan, Path(root),
                                            question_states, seen))
    if not es and not block_only:
        # A plan with a hard error cannot be drawn, so its embedded
        # diagram is not compared (design section 9, unit P10).
        from agent.lib import plan_draw
        stale = plan_draw.stale_issue(plan, resolver)
        if stale:
            warns.append(stale)
    return es, warns


def load_tracks(root: str | Path) -> dict[str, str]:
    """Track name -> ``ok`` or ``paused`` (manual.flag), from the tree."""
    tdir = Path(root) / "agent" / "runtime" / "tracks"
    out: dict[str, str] = {}
    if not tdir.is_dir():
        return out
    for d in tdir.iterdir():
        if d.is_dir() and not d.name.startswith("."):
            paused = (d / "manual.flag").exists() or \
                (d / "disabled.flag").exists()
            out[d.name] = "paused" if paused else "ok"
    return out


def load_questions(root: str | Path) -> set[int] | None:
    """Known question numbers, or None when the registry cannot be read."""
    try:
        from agent.lib import questions as Q
        # A worktree has no log of its own: None resolves the main checkout.
        wt = (Path(root) / ".git").is_file()
        res = Q.list_questions("all", limit=100000,
                               root=None if wt else root)
        return {int(q["n"]) for q in res.get("questions", [])}
    except Exception:  # noqa: BLE001 - an unreadable registry skips the check
        return None


def load_question_states(root: str | Path) -> dict[int, str] | None:
    """Question number -> state (open, answered, withdrawn), or None when
    the registry cannot be read."""
    try:
        from agent.lib import questions as Q
        wt = (Path(root) / ".git").is_file()
        res = Q.list_questions("all", limit=100000,
                               root=None if wt else root)
        return {int(q["n"]): str(q.get("state") or "open")
                for q in res.get("questions", [])}
    except Exception:  # noqa: BLE001 - an unreadable registry skips the check
        return None
