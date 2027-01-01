# @scry.entry
# id: code.plan-weave~73ccb4aa
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:plan", "plan", "plan-weave", "plan-graph", "scope:substrate", "kind:code", "code"]
# summary: >
#   weave(design_id): the plans connected to one plan through qualified
#   blockers, in both directions until no new plan is found, with the rows
#   of one combined layering (plan.weave_layers), the outside edges, the
#   rule 3a errors of any drawn plan (notes) and, for a cycle, the check's
#   words and nothing to draw. No plan is merged and no state is worked
#   out here: the caller asks plan_view for each plan. Also: woven plans,
#   plan graph, /plans/graph, connected plans, outside edges, P17.
# rationale: >
#   The graph view must find the plans, the rows and the errors with the
#   functions the check uses, so it says what `reflect plan check` says.
# applies: changing which plans the graph view draws, or what stops it drawing
# seeded_questions:
#   - "Which plans does the plan graph draw?"
#   - "What stops the woven graph from being drawn?"
# @scry.entry.end
"""Several plans woven for one drawing (plan design section 8, unit P17)."""
from __future__ import annotations

from pathlib import Path

from agent.lib import plan as P

#: The codes of rule 3a, one qualified ``blocked_by`` id (design 3.4).
RULE_3A = frozenset({
    "qualified_blocker_malformed", "qualified_blocker_self",
    "qualified_blocker_unchecked", "outside_plan_missing",
    "outside_plan_no_block", "outside_unit_missing", "outside_unit_dropped",
    "outside_unit_not_exported", "outside_unit_not_recorded"})


def _connected(plan: P.Plan, root: Path, resolver) -> list[P.Plan]:
    """``plan``, each plan one of its units waits on, each plan that waits
    on one of its exported units, and the same from each of those. A
    document that does not load is left out."""
    found = {plan.id: plan}
    todo = [plan]

    def add(other: P.Plan) -> None:
        if other.id not in found and other.doc_id not in found:
            found[other.id] = other
            todo.append(other)

    while todo:
        p = todo.pop(0)
        for u in P.live_units(p):
            for doc, _unit in P.outside_blockers(p, u.id):
                try:
                    add(resolver(doc))
                except P.PlanLookupError:
                    pass
            if u.exported:
                for other, _ids in P.dependents(p.id, u.id, root):
                    add(other)
    return list(found.values())


def _cycle_lines(plan: P.Plan, resolver) -> list[str]:
    """The cycle lines ``reflect plan check`` prints for ``plan``."""
    errs = []
    own = P._find_cycle(plan)
    if own:
        errs.append(str(P.PlanIssue("cycle", " <- ".join(own),
                                    plan.block_line)))
    cerrs, _warns = P.cross_plan_cycles(plan, resolver)
    return errs + [str(P.PlanIssue("cycle", c, plan.block_line))
                   for c in cerrs]


def weave(design_id: str, root: str | Path) -> dict | None:
    """``{errors, notes, woven, plans, rows, edges}`` for the graph of
    ``design_id``, or None when no document has that id.

    ``errors`` stop the drawing (the plan does not parse, or a cycle) and
    leave ``plans`` empty. ``notes`` are the rule 3a errors of the plans
    drawn. ``woven`` is False for a plan with no outside edge. An edge is
    ``((plan, unit) blocker, (plan, unit) waiter)``."""
    root = Path(root)
    path = P.resolve_design(design_id, root)
    if path is None:
        return None
    out = {"errors": [], "notes": [], "woven": False, "plans": [],
           "rows": [], "edges": []}
    try:
        first = P.parse_plan(path)
    except P.PlanParseError as exc:
        out["errors"] = [str(e) for e in exc.errors]
        return out
    resolver = P.make_resolver(root)
    errs, warns = P.check_plan_full(
        first, tracks=P.load_tracks(root), questions=P.load_questions(root),
        resolver=resolver, root=root,
        question_states=P.load_question_states(root))
    errs = P.drawing_errors(errs)
    # Any other failure of the asked plan: its page shows the check only,
    # and so does this one.
    if any(e.code not in RULE_3A and e.code != "cycle" for e in errs):
        out["errors"] = [str(e) for e in errs]
        return out
    plans = _connected(first, root, resolver)
    cycles = [str(e) for e in errs if e.code == "cycle"] \
        or [str(w) for w in warns if w.code == "cycle_elsewhere"]
    for p in plans[1:]:
        cycles = cycles or _cycle_lines(p, resolver)
    if cycles:
        out["errors"] = cycles
        return out

    by_id = {p.id: p for p in plans}
    by_id.update({p.doc_id: p for p in plans if p.doc_id})
    bad: set[tuple[str, str]] = set()
    pairs: list[tuple[tuple[str, str], tuple[str, str]]] = []
    for p in plans:
        for u in P.live_units(p):
            for ref in [b for b in u.blocked_by if P.is_qualified(b)]:
                issues = P._qualified_issues(p, u, ref, resolver)
                if issues:
                    bad.add((p.id, ref))
                    for i in issues:
                        # Another plan's line number means nothing alone.
                        text = str(i) if p.id == first.id \
                            else f"{p.title or p.id}, {i}"
                        out["notes"].append(text)
                    continue
                doc, unit = P.split_qualified(ref)
                if doc in by_id:
                    pairs.append(((by_id[doc].id, unit), (p.id, u.id)))
    try:
        rows = P.weave_layers(plans, frozenset(bad))
    except ValueError as exc:  # a cycle no walk above reached
        out["errors"] = [str(P.PlanIssue("cycle", str(exc), None))]
        return out
    # Columns: the plan whose first unit is highest up comes first.
    top: dict[str, int] = {}
    for n, row in enumerate(rows):
        for pid, _unit in row:
            top.setdefault(pid, n)
    given = {p.id: i for i, p in enumerate(plans)}
    upstream = {a[0] for a, _b in pairs}
    waits = {b[0] for _a, b in pairs}
    plans.sort(key=lambda p: (top.get(p.id, 0), p.id in waits,
                              p.id not in upstream, given[p.id]))
    place = {p.id: i for i, p in enumerate(plans)}
    out["plans"] = plans
    out["rows"] = [sorted(row, key=lambda n: (place[n[0]], P._idkey(n[1])))
                   for row in rows]
    out["edges"] = pairs
    out["woven"] = bool(pairs)
    return out
