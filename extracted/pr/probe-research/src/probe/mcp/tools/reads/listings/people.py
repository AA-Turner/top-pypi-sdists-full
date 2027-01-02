"""browse mode=people: the team's members with the user ids `owner` takes, one page of the roster (or of the ones `query` names)."""

from __future__ import annotations

from probe.generated.member_order import get_member_sort_name
from probe.mcp.tools.shaping.people import to_person_card


class PeopleRowsMixin:
    """Part of BrowseListMixin: fold_parts() copies its methods in, and they run with `self` the ResearchReadService."""

    @staticmethod
    def _get_person_key(row: dict) -> tuple[str, str]:
        """The name and id carried by the browse cursor, also used to walk an older server's full roster."""
        name = get_member_sort_name(str(row.get("name") or row.get("email") or ""))
        return name, str(row.get("user_id") or "").lower()

    @staticmethod
    def _build_person_row(row: dict) -> dict:
        out = to_person_card(row) or {}
        out.update({key: row[key] for key in ("role", "joined_at") if row.get(key) is not None})
        return out
