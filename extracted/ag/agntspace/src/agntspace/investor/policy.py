"""Read the user's investment policy. Apply it; never author it.

The engine half of the `investment-policy` skill pair (the other half is the
`instructional` SKILL.md that teaches the agent how to *use* a policy it did not
write). Rule 12: every word of actual policy lives in YAML, and there is not one
default in this file.

Two properties carry the design:

**"Silent" is a first-class answer, distinct from "no constraint".** A policy
that does not mention crypto has not permitted crypto. `build_policy_view()`
reports which sections are filled and which are blank, so the caller can say
"your policy is silent on this" instead of reasoning from absence — which is
how an assistant that applies a policy turns into an adviser that invented one.

**An empty policy is the expected state, not an error.** The file ships blank
on purpose, so `is_empty` is normal, reported plainly, and paired with an offer
to help write one. A product that shipped a default policy would be putting
words in the user's mouth and then quoting them back.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

log = logging.getLogger(__name__)

__all__ = ["POLICY_SECTIONS", "build_policy_view"]

SKILL_NAME: Final[str] = "investment-policy"
CONFIG_FILE: Final[str] = "policy.yaml"

# The vocabulary of the document, in the order a human would read it. Used to
# report coverage; the CONTENT of every one of them comes from YAML.
POLICY_SECTIONS: Final[tuple[str, ...]] = (
    "objectives",
    "constraints",
    "targets",
    "buy_criteria",
    "sell_criteria",
    "position_sizing",
    "position_limits",
    "exclusions",
    "review_cadence",
)

# The keys inside `position_limits`. Named here so a limit the user has NOT set
# reports as silent individually — "you set a max but no starter size" is a
# more useful thing to be told than a single filled/blank verdict on the whole
# block would allow.
POSITION_LIMIT_KEYS: Final[tuple[str, ...]] = (
    "max_position_pct",
    "starter_pct",
    "full_pct",
    "min_position_pct",
)


def _is_filled(value: Any) -> bool:
    """Blank, whitespace and the empty list all mean NOT DECIDED.

    A MAPPING is filled only if some value inside it is. The shipped
    `position_limits:` block has all four keys present and blank — counting it
    as filled on `len() > 0` would report "you have position limits" to a user
    who has set none, which is the reasoning-from-absence this module exists to
    refuse. Presence of a KEY is not a decision; presence of a VALUE is.
    """
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(_is_filled(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return len(value) > 0
    return True


def build_policy_view(raw: Mapping[str, Any] | None) -> dict:
    """Shape the policy for the tool, the route and the prompt block.

    One helper, three consumers — the Rule 25 shared-path rule, so the policy
    the agent quotes and the policy on screen cannot differ.
    """
    data = dict(raw or {})
    sections = {}
    filled, silent = [], []
    for name in POLICY_SECTIONS:
        value = data.get(name)
        sections[name] = value if _is_filled(value) else ""
        (filled if _is_filled(value) else silent).append(name)

    # Per-key reporting for the one structured block. "You set a max but no
    # starter size" is actionable; a single filled/blank verdict on the whole
    # block is not, and would hide a half-written rule set.
    raw_limits = data.get("position_limits")
    limits: dict[str, str] = {}
    limits_silent: list[str] = []
    for key in POSITION_LIMIT_KEYS:
        value = (raw_limits or {}).get(key) if isinstance(raw_limits, dict) else None
        if _is_filled(value):
            limits[key] = str(value).strip()
        else:
            limits_silent.append(key)

    return {
        "sections": sections,
        "filled_sections": filled,
        "silent_sections": silent,
        # Only the limits the user actually set. A key absent from here was NOT
        # decided, and every consumer must treat it as unchecked rather than
        # unlimited.
        "position_limits": limits,
        "position_limits_silent": limits_silent,
        # The user's own instrument-kind -> class mapping, used by allocation
        # drift. Passed through rather than shaped: an empty map means the
        # policy has not said, and drift reports the unmapped kinds by name
        # instead of folding them into whichever class looks closest.
        "asset_classes": dict(data.get("asset_classes") or {}),
        # Passed through raw. There is deliberately no default: Sharpe and
        # Sortino are simply not computed without it, and the view says why.
        "risk_free_rate": str(data.get("risk_free_rate") or ""),
        # Not an error state. The honest default, and the tool says so.
        "is_empty": not filled,
        "last_reviewed": str(data.get("last_reviewed") or ""),
        # Pre-composed so the agent quotes it rather than improvising a
        # sentence about what an absent policy implies.
        "silence_note": (
            "This policy has not been written yet. Say so, and offer to help "
            "write one — do NOT infer what the user would want."
            if not filled
            else (
                "Sections with no content are UNDECIDED, not unconstrained: "
                f"{', '.join(silent)}. Where the policy is silent, say it is "
                f"silent."
                if silent
                else ""
            )
        ),
        "compliance_note": (
            "You APPLY the user's stated policy; you do not give investment "
            "advice. Quote the relevant clause verbatim and state the fit — "
            "consistent, inconsistent, or not covered. Never recommend a "
            "security, an allocation or a timing."
        ),
    }


def load_policy(skill_loader: Any) -> dict:
    """Read `investing/investment-policy/config/policy.yaml` through the loader.

    Fail-open to an EMPTY policy rather than raising: a missing or malformed
    file must degrade to "nothing has been decided", which is both honest and
    the state every new vault starts in. It must never degrade to a policy the
    product made up.
    """
    raw: Mapping[str, Any] | None = None
    if skill_loader is not None:
        try:
            raw = skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE)
        except Exception:  # noqa: BLE001 — degrade to an empty policy, never a made-up one
            log.debug("policy load failed (non-fatal)", exc_info=True)
    return build_policy_view(raw if isinstance(raw, dict) else None)
