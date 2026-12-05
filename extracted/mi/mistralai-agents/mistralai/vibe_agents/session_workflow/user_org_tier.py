"""The completion gateway band of a Session's user, which the Agents API resolves.

A root Session asks once per run when its worker reads its user's training choice, and its model calls carry the
higher of its user's band and its customer's.
"""

from typing import Final
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from mistralai.vibe_agents.session_workflow.identity import OrgTier

READ_USER_ORG_TIER_PROCEDURE: Final = "read_user_org_tier"


class ReadUserOrgTierRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    """The calling Session, which is its own Workflow id."""


class ReadUserOrgTierResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    org_tier: OrgTier | None = None
    """The user's band, or None when the Agents API has none for this Session's user."""


__all__ = ["READ_USER_ORG_TIER_PROCEDURE", "ReadUserOrgTierRequest", "ReadUserOrgTierResult"]
