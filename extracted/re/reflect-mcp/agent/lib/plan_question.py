# @scry.entry
# id: code.plan-accept-question~e3e37b65
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:question-registry", "question-registry",
#        "topic:plan-accept", "plan-accept"]
# summary: >
#   The accept question of a plan, written by code and not by a session
#   (plan design section 10, unit P9): `reflect plan question <design-id>`
#   mints it with the fixed options "Accept: send all N units now" and
#   "Revise: nothing is sent", the design link, the outside plans that are
#   still drafts, each unit's title and track, and the diagram while it
#   fits. Its ref `{kind: plan, id, accept: <label>}` makes the registry's
#   answer step run `plan accept` when that option is chosen. Also: reflect
#   plan question, accept question, accept or revise, send the whole plan,
#   plan_sequencing, question 145.
# rationale: >
#   A session once wrote its own accept question with an option to send
#   the units one at a time, which breaks Entry 0028; a generated question
#   cannot offer that, and the answer itself is the send.
# applies: asking the originator to accept a plan, changing what the accept question shows
# seeded_questions:
#   - "How do I ask the originator to accept a plan?"
#   - "reflect plan question"
# depends_on:
#   - "design.plan-format-and-dispatch~ca6b5fd3"
# @scry.entry.end
"""The accept question of a plan (design.plan-format-and-dispatch, P9)."""
from __future__ import annotations

from agent.lib.dashboard_url import dashboard_url
from agent.lib import plan as P
from agent.lib import plan_dispatch as D
from agent.lib import plan_draw as DR
from agent.lib import plan_ledger as L
from agent.lib import plan_view as V
from agent.lib import questions as Q

REVISE = "Revise: nothing is sent"


def accept_label(n: int) -> str:
    return f"Accept: send all {n} units now"


def _outside_drafts(plan: P.Plan, resolver, root) -> list[str]:
    """One line for each outside plan this one waits on that nobody has
    accepted: who waits, and what that costs."""
    waits: dict[str, tuple[str, list[str], list[str]]] = {}
    for u in P.live_units(plan):
        for doc, ouid in P.outside_blockers(plan, u.id):
            try:
                other = resolver(doc)
            except P.PlanLookupError:
                continue
            if L.is_accepted(other.id, root):
                continue
            _, units, needs = waits.setdefault(other.id,
                                               (other.title, [], []))
            if u.id not in units:
                units.append(u.id)
            if ouid not in needs:
                needs.append(ouid)
    return [f"Draft plan {title} ({pid}): {', '.join(units)} "
            f"wait{'s' if len(units) == 1 else ''} on it. These units will "
            f"not start until plan {title} is accepted and "
            f"{', '.join(needs)} land{'s' if len(needs) == 1 else ''}."
            for pid, (title, units, needs) in waits.items()]


def context(plan: P.Plan, resolver, root) -> str:
    """The design link, the draft plans it waits on, one line for each
    unit and the diagram, within the registry's context limit: the diagram
    is dropped first, then titles are shortened, then units are counted."""
    head = [f"Plan {plan.title}: {dashboard_url()}/scry/{plan.id}"]
    head += _outside_drafts(plan, resolver, root)
    units = P.live_units(plan)

    def lines(width: int) -> list[str]:
        out = []
        for u in units:
            title = u.title if len(u.title) <= width else \
                u.title[:width - 3].rstrip() + "..."
            out.append(f"{u.id} {u.track or 'gate'}: {title}")
        return out

    diagram = DR.draw_lines(plan, resolver)
    full = "\n".join(head + lines(120) + [""] + diagram)
    if len(full) <= Q.CONTEXT_MAX:
        return full
    note = f"Diagram: reflect plan draw {plan.id}"
    for width in (120, 80, 60, 40, 24):
        text = "\n".join(head + lines(width) + [note])
        if len(text) <= Q.CONTEXT_MAX:
            return text
    shown = lines(24)
    while shown:
        rest = f"plus {len(units) - len(shown)} more units in the design"
        text = "\n".join(head + shown + [rest, note])
        if len(text) <= Q.CONTEXT_MAX:
            return text
        shown.pop()
    return "\n".join(head + [note])[:Q.CONTEXT_MAX]


def question(design_id: str, root=None) -> dict:
    """Mint the accept question of a checked plan that is not accepted."""
    root = D._root(root)
    plan, refusal = D.load_checked(design_id, root)
    if refusal:
        return refusal
    if L.is_accepted(plan.id, root):
        return {"ok": False, "error": "already_accepted",
                "message": f"{plan.id} is accepted already, so there is "
                "nothing to ask: accepting sends. `reflect plan status "
                f"{plan.id}` shows its units"}
    sent = [u for u in P.live_units(plan) if u.track]
    accept = accept_label(len(sent))
    resolver = P.make_resolver(root)
    item = {
        "q": f"Do you accept the plan {plan.title} and send all "
             f"{len(sent)} units now?",
        "context": context(plan, resolver, root),
        "options": [accept, REVISE],
        "rec": 0,
        "topic": f"plan-accept-{plan.id}",
        "refs": [{"kind": "plan", "id": plan.id, "accept": accept}],
    }
    got = Q.mint([item], root=root, generated=True)[0]
    return {"ok": True, "plan": plan.id, **got}
