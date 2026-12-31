"""What a team pays for."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum


class Tier(StrEnum):
    """An org's tier. One value per org, on `org_tiers.tier` (absent row == free).

    Mirrors `app.core.plans.Plan` rather than importing it: that enum is the
    create gate's contract (it rides in the 402 body as `plan` and the dashboard
    branches on it), and it has only the two members it needs. This one grows --
    `enterprise` is already in the database CHECK -- so coupling them would mean
    every tier added here became a change to the refusal contract.
    """

    FREE = "free"
    #: Staff-set and invoiced outside Stripe (control 103 folded the legacy `paid` into it).
    ENTERPRISE = "enterprise"
    #: Self-serve Pro (control 100): Stripe subscription, 30,000 credits a month.
    PRO = "pro"


#: What a person reads for each plan.
TIER_LABELS: Mapping[Tier, str] = {
    Tier.FREE: "Free",
    Tier.PRO: "Pro",
    Tier.ENTERPRISE: "Enterprise",
}
