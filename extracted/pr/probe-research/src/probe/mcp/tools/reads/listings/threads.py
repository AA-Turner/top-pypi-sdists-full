"""browse mode=threads: open questions, problems and ideas across projects or in one: open, in progress, then resolved."""

from __future__ import annotations

from probe.mcp.tools.shaping.cursors import _unpack_cursor
from probe.mcp.tools.views.threads import (
    build_thread_row,
    fetch_thread_page,
    find_threads_gap,
    read_place,
    to_assignee,
)
from probe.sdk import errors
from probe.shared.reads.search_contract import EntityType

_PROJECT_REF = f"{EntityType.PROJECT.value}:"


class ThreadRowsMixin:
    """Part of BrowseListMixin: fold_parts() copies its methods in, and they run with `self` the ResearchReadService."""

    def _list_threads_page(
        self, *, backend_cursor, cursor, data, last_sent, mode, page_size, people, scope, project, experiment, run,
        kind, query, sent, status,
    ) -> str | None:
        """mode=threads: one page after the last row sent; the cursor after the page. `experiment`, `run` or any other
        `ref` lists the threads linking to that record. A cut inside a page reads it again and goes on after the
        thread sent last: refused, never guessed, once the page is not the one sent."""
        project, link = _read_scope(scope, project, experiment, run)
        place, _shown = read_place(backend_cursor)
        try:
            page = fetch_thread_page(
                self.source, place, project=project, link=link, status=status or None, kind=kind or None,
                assignee=to_assignee(people.owner), since=people.since, until=people.until, order=people.order,
                q=query or None, limit=page_size,
            )
        except errors.RosError as exc:
            if (note := find_threads_gap(exc)) is None:
                raise
            data["note"] = note
            return None
        start = 0
        if last_sent is not None:
            page.check_unmoved(_unpack_cursor(cursor, hint="browse").get("h"))
            start = next(i for i, card in enumerate(page.threads) if str(card["id"]) == last_sent) + 1
        elif backend_cursor is None:
            data["totals"] = page.totals
        page_end = self._list_cursor(mode, page.next_place.to_text()) if page.next_place else None
        for index, card in enumerate(page.threads[start : start + page_size], start=start):
            after = (page_end if index + 1 == len(page.threads)
                     else self._list_cursor(mode, place.to_text(), str(card["id"]), shown=page.shown))
            sent.append((build_thread_row(card), after))
        return sent[-1][1] if sent else page_end


def _read_scope(
    ref: str | None, project: str | None, experiment: str | None, run: str | None
) -> tuple[str | None, str | None]:
    """`(project, link)`: the project whose threads to list, and the record they link to."""
    if ref and ref.startswith(_PROJECT_REF):
        if project:
            raise errors.ValidationError("browse: pass `project` alone; `ref` names the same scope", status=422)
        project, ref = ref.removeprefix(_PROJECT_REF), None
    given = [
        *([_to_link(EntityType.EXPERIMENT, experiment)] if experiment else []),
        *([_to_link(EntityType.RUN, run)] if run else []),
        *([ref] if ref else []),
    ]
    if len(given) > 1:
        raise errors.ValidationError(
            f"browse: mode=threads lists the threads linking to one record; pass one of {', '.join(given)}", status=422
        )
    return _strip(EntityType.PROJECT, project) if project else None, given[0] if given else None


def _strip(kind: EntityType, ref: str) -> str:
    return ref.strip().removeprefix(f"{kind.value}:")


def _to_link(kind: EntityType, ref: str) -> str:
    return f"{kind.value}:{_strip(kind, ref)}"
