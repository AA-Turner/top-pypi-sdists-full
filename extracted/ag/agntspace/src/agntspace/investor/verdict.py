"""Derive a stance for one holding from the user's own policy and falsifiers.

The engine half of the `position-verdict` skill. Every stance, signal, wording
and threshold lives in `config/rules.yaml`; this file contributes arithmetic
and precedence and nothing else (Rule 12).

**What makes this defensible rather than an opinion generator.** A verdict here
may only restate a decision the user already made, measured against a number we
can source. "Sell" never means "this looks expensive" — it means *you wrote a
rule to make you sell, and it is breached, and here is the measurement and its
date*. That is why the output is safe to act on: it is the user's own judgement
applied consistently at a moment when they may not be feeling consistent, which
is the entire mechanism a written investment policy exists to provide.

Three refusals carry the design, and each has a test:

1. **No verdict without evidence.** Every stance but `no_verdict` is declared
   `requires_evidence: true`, so a position with no written thesis and no policy
   numbers reaches `no_verdict` — never `hold`. `hold` is a FINDING ("everything
   checkable checks out"), and defaulting to it would convert silence into
   endorsement, which is the single most damaging thing this module could do.

2. **Silence is reported, never resolved.** A blank policy field is UNDECIDED,
   not unconstrained. Unchecked rules are listed as unchecked.

3. **A measurement keeps its own date.** A breach reads "measured X in the
   report dated Y", because a falsifier tripped by a number from the wrong
   quarter is a false alarm the user cannot tell from a real one.

`build_position_verdict` is THE shared helper (Rule 25): the route, the agent
tool and the prompt block all call it, so the stance on screen and the stance
the agent says out loud cannot disagree.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

log = logging.getLogger(__name__)

__all__ = ["SKILL_NAME", "build_position_verdict", "load_verdict_rules"]

SKILL_NAME: Final[str] = "position-verdict"
CONFIG_FILE: Final[str] = "rules.yaml"

# Comparators a structured falsifier may use. A CLOSED set: this is an operator
# vocabulary, not a preference, and an unknown one must fail loudly rather than
# silently evaluate to False — a falsifier that never fires is worse than one
# that does not exist, because the user believes they are covered.
_COMPARATORS: Final[dict[str, Any]] = {  # arch:deterministic — operator vocabulary
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}


def load_verdict_rules(skill_loader: Any) -> dict:
    """Read `rules.yaml`. Fail CLOSED — to no rules, never to invented ones.

    An unreadable rules file degrades to a `no_verdict` for everything, which
    is visibly broken. Degrading to a built-in default set would instead
    produce confident stances derived from rules the user never wrote, and
    nothing on screen would distinguish them from real ones.
    """
    if skill_loader is None:
        return {}
    try:
        return dict(skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE) or {})
    except Exception:  # noqa: BLE001 — degrade to no rules, never to made-up ones
        log.debug("verdict rules load failed (non-fatal)", exc_info=True)
        return {}


def _dec(value: Any) -> Decimal | None:
    """Parse a decimal STRING. Returns None rather than a stand-in zero.

    The distinction is load-bearing: a missing margin coerced to 0 would breach
    a floor the company never actually broke, and the resulting SELL would look
    every bit as sourced as a real one.
    """
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).strip().replace("%", ""))
    except (InvalidOperation, ValueError, ArithmeticError):
        return None


def _days_between(earlier: str, later: str) -> int | None:
    try:
        a = date.fromisoformat(str(earlier)[:10])
        b = date.fromisoformat(str(later)[:10])
    except (ValueError, TypeError):
        return None
    return (b - a).days


def _fmt(template: str, values: Mapping[str, Any]) -> str:
    """Fill a wording template, leaving an unmapped placeholder visible.

    A `{measured}` that reaches the screen is a bug report the user can send;
    a KeyError here would blank the whole panel, and a silent "" would produce
    a sentence asserting something with the number quietly removed.
    """
    out = str(template or "")
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    return " ".join(out.split())


def build_position_verdict(
    *,
    rules: Mapping[str, Any],
    policy: Mapping[str, Any],
    thesis: Mapping[str, Any] | None = None,
    falsifiers: Sequence[Mapping[str, Any]] = (),
    position: Mapping[str, Any] | None = None,
    fundamentals: Mapping[str, Any] | None = None,
    today: str = "",
) -> dict:
    """The one helper every surface calls.

    ``position`` carries ``weight_pct`` (percent of book, decimal string) and
    ``has_price``. ``fundamentals`` is ``{"as_of": ..., "metrics": {...}}``
    exactly as the provider layer returns it — dated, or not passed at all.
    """
    signals_cfg: Mapping[str, Any] = dict(rules.get("signals") or {})
    stances_cfg: Sequence[Mapping[str, Any]] = list(rules.get("stances") or [])
    thresholds: Mapping[str, Any] = dict(rules.get("thresholds") or {})
    presentation: Mapping[str, Any] = dict(rules.get("presentation") or {})
    today = today or datetime.now(UTC).date().isoformat()

    findings: list[dict] = []
    caveats: list[dict] = []

    def emit(signal_id: str, values: Mapping[str, Any]) -> None:
        """Render one signal, or skip it if the rules file does not define it.

        Skipping is right: a signal the user's rules file has removed should
        stop appearing, and inventing wording for it here would put this file
        back in the business of authoring judgement.
        """
        spec = signals_cfg.get(signal_id)
        if not isinstance(spec, dict):
            return
        row = {
            "signal": signal_id,
            "severity": str(spec.get("severity") or "medium"),
            "title": _fmt(spec.get("title", ""), values),
            "detail": _fmt(spec.get("detail", ""), values),
            "stance": str(spec.get("stance") or ""),
        }
        (caveats if spec.get("caveat") else findings).append(row)

    # ── The thesis's own verdict ─────────────────────────────────────────
    #
    # Checked BEFORE the individual falsifiers because it subsumes them: the
    # user has already reviewed this and concluded the whole reason is dead.
    # A page that read a falsified thesis and still said "hold" would be
    # contradicting its own owner using their own journal.
    thesis_status = str((thesis or {}).get("status") or "").lower()
    if thesis and thesis_status == "falsified":
        emit("thesis_falsified", {
            "title": str(thesis.get("title") or "this thesis"),
            "closed_date": str(thesis.get("closed_date") or "an unrecorded date")[:10],
        })

    # ── Falsifiers ───────────────────────────────────────────────────────
    #
    # The strongest signal available, because the user wrote it themselves,
    # in advance, about this specific holding.
    grace = int(thresholds.get("falsifier_overdue_grace_days") or 0)
    fundamentals = dict(fundamentals or {})
    metrics: Mapping[str, Any] = dict(fundamentals.get("metrics") or {})
    report_as_of = str(fundamentals.get("as_of") or "")

    for fal in falsifiers or ():
        status = str(fal.get("status") or "open").lower()
        statement = str(fal.get("statement") or "")
        if status == "retired":
            continue
        if status == "tripped":
            emit("falsifier_tripped", {
                "statement": statement,
                "tripped_at": str(fal.get("tripped_at") or "an unrecorded date")[:10],
            })
            continue

        # A structured falsifier evaluates itself against dated fundamentals.
        # Optional by design — a prose falsifier the user checks by hand stays
        # first-class, because most of the things worth being wrong about
        # cannot be reduced to a number.
        metric = str(fal.get("metric") or "")
        comparator = str(fal.get("comparator") or "")
        threshold = _dec(fal.get("threshold"))
        if metric and comparator and threshold is not None:
            if comparator not in _COMPARATORS:
                log.warning(
                    "falsifier %s uses unknown comparator %r; not evaluated",
                    fal.get("falsifier_id"), comparator,
                )
            else:
                measured = _dec(metrics.get(metric))
                # No measurement means NOT EVALUATED, which is a caveat, not a
                # pass. Treating an absent number as "rule holds" is how a user
                # ends up believing they are covered by a check that never ran.
                if measured is None:
                    emit("policy_silent", {"fields": f"{metric} (not available)"})
                elif _COMPARATORS[comparator](measured, threshold):
                    emit("falsifier_metric_breached", {
                        "statement": statement,
                        "metric": metric,
                        "comparator": comparator,
                        "threshold": threshold,
                        "measured": measured,
                        "as_of": report_as_of or "an undated report",
                    })

        # Overdue review — a process fact, true regardless of the market.
        cadence = int(fal.get("cadence_days") or 0)
        last_checked = str(fal.get("last_checked") or "")[:10]
        if not last_checked:
            emit("falsifier_never_checked", {
                "statement": statement,
                "created_at": str(fal.get("created_at") or "an unrecorded date")[:10],
            })
        elif cadence:
            age = _days_between(last_checked, today)
            if age is not None and age > cadence + grace:
                emit("falsifier_overdue", {
                    "statement": statement,
                    "cadence_days": cadence,
                    "last_checked": last_checked,
                    "overdue_days": age - cadence,
                })

    # ── Position size against the user's own limits ──────────────────────
    position = dict(position or {})
    weight = _dec(position.get("weight_pct"))
    limits: Mapping[str, Any] = dict(policy.get("position_limits") or {})

    if position and not position.get("has_price", True):
        emit("no_price", {
            "last_price_note": str(position.get("last_price_note") or "none recorded"),
        })
    elif weight is not None:
        max_pct = _dec(limits.get("max_position_pct"))
        min_pct = _dec(limits.get("min_position_pct"))
        if max_pct is not None and weight > max_pct:
            emit("over_max_position", {"limit": max_pct, "measured": weight})
        if min_pct is not None and Decimal(0) < weight < min_pct:
            emit("under_min_position", {"limit": min_pct, "measured": weight})

    # ── Thesis presence ──────────────────────────────────────────────────
    if not thesis:
        emit("no_thesis_recorded", {})

    # ── Report what could not be checked ─────────────────────────────────
    silent = [k for k in (policy.get("position_limits_silent") or [])]
    if silent:
        emit("policy_silent", {"fields": ", ".join(silent)})
    if report_as_of:
        age = _days_between(report_as_of, today)
        stale_after = int(thresholds.get("fundamentals_stale_after_days") or 0)
        if age is not None and stale_after and age > stale_after:
            emit("fundamentals_stale", {"as_of": report_as_of, "age_days": age})

    # ── Precedence ───────────────────────────────────────────────────────
    #
    # First stance with a firing signal wins. Not a weighted blend: a verdict
    # nobody can trace to a specific line is a verdict nobody can argue with,
    # and being arguable is the point.
    argued = {f["stance"] for f in findings if f.get("stance")}
    stance_id, stance_spec = "no_verdict", {}
    for spec in stances_cfg:
        sid = str(spec.get("id") or "")
        if sid in argued:
            stance_id, stance_spec = sid, spec
            break
    else:
        # Nothing argued for a stance. `hold` is reachable ONLY when there was
        # something real to check — a policy limit or a live falsifier. With
        # neither, the honest answer is that nothing was checked at all.
        checked_anything = bool(limits) or any(
            str(f.get("status") or "open").lower() != "retired" for f in (falsifiers or ())
        )
        if checked_anything and thesis:
            for spec in stances_cfg:
                if str(spec.get("id")) == "hold":
                    stance_id, stance_spec = "hold", spec
                    break
        else:
            for spec in stances_cfg:
                if str(spec.get("id")) == "no_verdict":
                    stance_spec = spec
                    break

    severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda f: severity_rank.get(f["severity"], 9))
    caveats.sort(key=lambda c: severity_rank.get(c["severity"], 9))

    return {
        "stance": stance_id,
        "label": str(stance_spec.get("label") or "No verdict"),
        "tone": str(stance_spec.get("tone") or "muted"),
        "meaning": str(stance_spec.get("meaning") or ""),
        "findings": findings,
        "caveats": caveats,
        # A verdict reached with unchecked rules must not read as settled.
        "qualified": bool(caveats) and stance_id != "no_verdict",
        "qualified_note": (
            str(presentation.get("qualified_note") or "")
            if caveats and stance_id != "no_verdict" else ""
        ),
        "empty_note": (
            str(presentation.get("empty_note") or "") if stance_id == "no_verdict" else ""
        ),
        # Rendered under every stance on every surface. Not a bolted-on
        # disclaimer — a description of what the word above actually is.
        "basis_note": str(presentation.get("basis_note") or ""),
        "as_of": today,
    }
