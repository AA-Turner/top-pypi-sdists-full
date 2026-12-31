"""What a person may do in a team."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum


class TeamRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    #: Free: takes no seat. Reads everything a member reads; writes nothing and spends no AI but search.
    READ_ONLY = "read_only"


#: What a person reads for each role, from the least access to the most.
TEAM_ROLE_LABELS: Mapping[TeamRole, str] = {
    TeamRole.READ_ONLY: "Read-only",
    TeamRole.MEMBER: "Member",
    TeamRole.ADMIN: "Admin",
    TeamRole.OWNER: "Owner",
}
