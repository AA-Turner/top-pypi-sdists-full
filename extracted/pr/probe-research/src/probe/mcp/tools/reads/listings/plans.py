"""browse mode=plans: each project's plan, last saved first, with its file, state and stages by status."""

from __future__ import annotations

import hashlib

from probe.mcp.delivery.context import source_changed
from probe.mcp.tools.shaping.cursors import _unpack_cursor
from probe.mcp.tools.views.plan import build_plan_row


def _hash_shown(rows: list[dict]) -> str:
    """The plans one page has sent, in order."""
    return hashlib.sha256("|".join(str(row["id"]) for row in rows).encode()).hexdigest()[:16]


class PlanRowsMixin:
    """Part of BrowseListMixin: fold_parts() copies its methods in, and they run with `self` the ResearchReadService."""

    def _list_plans_page(
        self, *, backend_cursor, cursor, data, last_sent, mode, page_size, project, sent, status,
    ) -> str | None:
        """mode=plans: one page after the last row sent; the cursor after the page. The route's cursor is opaque
        here, so a cut inside a page re-reads that page and resumes after the plan sent last: refused, never
        guessed, once the plans up to it are not the ones sent (a save moved one). A server without the list answers one plain `note`."""
        from .....sdk.client import PlanListUnavailable

        limit = page_size if last_sent is None else self._BROWSE_LIST_MAX
        try:
            page = self.source.fetch_plans(
                project=project or None, state=status or None, cursor=backend_cursor, limit=limit)
        except PlanListUnavailable as exc:
            data["note"] = str(exc)
            return None
        rows = [row for row in page.get("plans") or [] if isinstance(row, dict) and row.get("id")]
        start = 0
        if last_sent is not None:
            found = next((i for i, row in enumerate(rows) if str(row["id"]) == last_sent), None)
            if found is None:
                raise self._gone("plan")
            start = found + 1
            if _unpack_cursor(cursor, hint="browse").get("h") != _hash_shown(rows[:start]):
                raise source_changed("the plans listing changed order since that page (a save moved plans)")
        fetched_end = self._list_cursor(mode, page["next_cursor"]) if page.get("next_cursor") else None
        for offset, row in enumerate(rows[start : start + page_size], start=start):
            after = (fetched_end if offset + 1 == len(rows)
                     else self._list_cursor(mode, backend_cursor, str(row["id"]), shown=_hash_shown(rows[: offset + 1])))
            sent.append((build_plan_row(row), after))
        return sent[-1][1] if sent else fetched_end
