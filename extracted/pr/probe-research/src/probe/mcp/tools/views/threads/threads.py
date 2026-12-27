"""Research threads: a thread's card and history, the threads view on a project, experiment or run, and the rows that
view and `browse(mode="threads")` share. Refs are in the form `probe thread` takes."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from probe.generated.threads.threads import ThreadStatus
from probe.mcp.tools.view import _Req, _ViewData
from probe.sdk import errors
from probe.sdk.reads import links
from probe.shared.reads.search_contract import EntityType

from .page import fetch_thread_page, read_place

THREADS_OFF_NOTE = "Threads are off for this team: there are none to read."
NO_THREADS_NOTE = "This Probe server has no threads yet."
#: The words `owner` takes here, and the server's.
_OWNER_WORDS = {"me": "mine", "none": "unassigned"}
#: The texts of a thread and of a history row, whole.
_TEXTS = ("description", "context", "result")
_EVENT_TEXTS = ("text", "context", "result")
_CHANGED_WORDS = ("title", "kind", "status", "texts")


def find_threads_gap(exc: errors.RosError) -> str | None:
    """The one plain line a team or server without threads answers; None for any other error."""
    if errors.is_switched_off(exc, errors.THREADS_OFF):
        return THREADS_OFF_NOTE
    return NO_THREADS_NOTE if errors.is_route_absent(exc) else None


def to_assignee(owner: str | None) -> str | None:
    return _OWNER_WORDS.get((owner or "").strip().lower(), owner) or None


def build_thread_row(card: Mapping[str, Any]) -> dict[str, Any]:
    """One thread of a list: `ref` opens it here and names it to `probe thread`; its `result` once resolved, else its
    `description`."""
    line = "result" if card.get("status") == ThreadStatus.RESOLVED.value else "description"
    row = {
        "ref": f"{EntityType.THREAD.value}:{card.get('id')}",
        "name": _get_name(card),
        **{key: card.get(key) for key in ("title", "kind", "status", "version")},
        line: card.get("line") or None,
        "owners": _get_names(card.get("assignees")) or None,
        "linked_runs": card.get("linked_run_count") or None,
        "project": _get_project(card),
        "updated_at": card.get("updated_at"),
    }
    return {key: value for key, value in row.items() if value is not None}


def build_event_row(event: Mapping[str, Any], link_texts: Mapping[Any, str]) -> dict[str, Any]:
    """One history row: who did what, when, in their words, with the refs it linked."""
    changes = event.get("changes") or {}
    changed = {key: changes[key] for key in _CHANGED_WORDS if changes.get(key)}
    for word, people in (changes.get("assignees") or {}).items():
        if people:
            changed["assigned" if word == "added" else "unassigned"] = _get_names(people)
    source = event.get("source") or {}
    row = {
        "at": event.get("at"),
        "type": event.get("type"),
        "by": (event.get("actor") or {}).get("name"),
        "agent": source.get("agent"),
        "session": _get_session(source),
        **{key: event.get(key) or None for key in _EVENT_TEXTS},
        "changed": changed or None,
        "links": [link_texts[link_id] for link_id in event.get("links") or [] if link_id in link_texts] or None,
    }
    return {key: value for key, value in row.items() if value is not None}


def _build_link_row(link: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in
            {"ref": link.get("text"), "title": link.get("title"), "subtitle": link.get("subtitle")}.items() if value}


def _build_event_rows(activity: Mapping[str, Any], attached: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Newest first, so the next page is always what came before."""
    texts = {link.get("id"): str(link.get("text")) for link in (*attached, *(activity.get("detached_links") or []))}
    return [build_event_row(event, texts) for event in reversed(activity.get("events") or [])]


def _get_name(thread: Mapping[str, Any]) -> str:
    return f"{(thread.get('project') or {}).get('slug')}#{thread.get('number')}"


def _get_project(thread: Mapping[str, Any]) -> str | None:
    project = thread.get("project") or {}
    return f"{project.get('name')} (id:{project['id']})" if project.get("id") else None


def _get_names(people: Any) -> list[str]:
    return [str(person.get("name")) for person in people or []]


def _get_session(source: Mapping[str, Any]) -> str | None:
    session = source.get("session") or {}
    return f"{EntityType.SESSION.value}:{session['id']}" if session.get("id") else None


class ThreadViewsMixin:
    """Part of ResearchReadService: its methods run with `self` the service; compose() folds them in."""

    def _build_thread_card_view(self, entity: dict, request: _Req) -> _ViewData:
        """The whole thread: its texts (on `entity`), people, links and newest history."""
        activity, attached = entity.get("activity") or {}, entity.get("links") or []
        site = links.dashboard_base_url(self._api_base_url) if entity.get("url") else None
        payload = {
            "name": _get_name(entity),
            "project": _get_project(entity),
            "url": f"{site}{entity['url']}" if site else None,
            "opened_by": (entity.get("creator") or {}).get("name"),
            "session": _get_session(entity.get("source") or {}),
            "owners": _get_names(entity.get("assignees")) or None,
            "links": [_build_link_row(link) for link in attached] or None,
            "history": _build_event_rows(activity, attached),
            "older_history": 'view="events"' if activity.get("earlier_cursor") else None,
        }
        return _ViewData(payload={key: value for key, value in payload.items() if value is not None})

    def _build_thread_events_view(self, entity: dict, request: _Req) -> _ViewData:
        """Its history, newest first, a route page at a time; the first page came with the thread."""
        activity = (self.source.fetch_thread_activity(str(entity["id"]), cursor=request.after)
                    if request.after else entity.get("activity") or {})
        return _ViewData(
            rows=_build_event_rows(activity, entity.get("links") or []), rows_key="events",
            more_beyond=bool(activity.get("earlier_cursor")),
            page_after=request.after, next_page_after=activity.get("earlier_cursor"),
        )

    def _build_project_threads_view(self, entity: dict, request: _Req) -> _ViewData:
        """The project's board. An experiment read as a project (one uuid): the threads linking to it."""
        if entity.get("kind") == EntityType.EXPERIMENT.value:
            return self._build_experiment_threads_view(entity, request)
        return self._list_thread_view(request, project=str(entity["id"]))

    def _build_experiment_threads_view(self, entity: dict, request: _Req) -> _ViewData:
        return self._list_thread_view(request, link=f"{EntityType.EXPERIMENT.value}:{entity['id']}")

    def _build_run_threads_view(self, entity: dict, request: _Req) -> _ViewData:
        return self._list_thread_view(request, link=f"{EntityType.RUN.value}:{entity['id']}")

    def _list_thread_view(self, request: _Req, *, project: str | None = None, link: str | None = None) -> _ViewData:
        place, shown = read_place(request.after)
        status = request.filters.get("status") or None
        try:
            page = fetch_thread_page(self.source, place, project=project, link=link, status=status)
        except errors.RosError as exc:
            if (note := find_threads_gap(exc)) is None:
                raise
            return _ViewData(payload={"note": note}, rows=[], rows_key="threads")
        if request.offset:
            page.check_unmoved(shown)
        return _ViewData(
            payload={} if request.after else {"totals": page.totals},
            rows=[build_thread_row(card) for card in page.threads], rows_key="threads",
            more_beyond=page.next_place is not None,
            no_match=not page.threads and status is not None,
            page_after=place.to_text(page.shown),
            next_page_after=page.next_place.to_text() if page.next_place else None,
        )
