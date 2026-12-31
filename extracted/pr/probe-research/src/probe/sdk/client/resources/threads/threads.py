"""ThreadsResource, `client.threads`: one method per research-thread route, answering what the server answers. What
`probe thread` calls, not a taught SDK surface (twin: app/projects/threads; contract: CONTRACT.md "Research threads")."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote
from uuid import UUID, uuid4

from probe.generated.api_paths import (
    PROJECT,
    PROJECT_THREADS,
    PROJECT_THREADS_LINK_TARGETS,
    PROJECT_THREADS_PEOPLE,
    THREAD,
    THREADS,
    THREADS_PROJECTS,
    THREAD_ACTIVITY,
    THREAD_COMMENTS,
    THREAD_NEIGHBORS,
)

from .... import errors
from ....values.unstorable import normalize_json
from ...resource import Resource

#: Stands for the thread in the address: what a body names is read whichever it is.
_ANY_THREAD = "id"


class ThreadsResource(Resource):
    """`project` is a project's id or slug; `thread` a thread's id or `PROJECT#12`. `filters` are the route's query
    names (`assignee`, `status`, `q`, `cursor`, ...) and None leaves one out. Bodies go as given, with a new
    `request_key` when they carry none: a write whose answer is lost is sent again, and the server answers a repeated
    key with the same thread. A name is looked up once, before the first send, and every send goes to that id: a resend
    never reaches whoever holds the name by then."""

    def list_project(self, project: str, **filters: Any) -> dict[str, Any]:
        """A project's Board."""
        return self._client.transport.get(PROJECT_THREADS.format(project_ref=_quote(project)), params=_drop_none(filters))

    def list_all(self, **filters: Any) -> dict[str, Any]:
        """Threads across projects; `project_id` and `workspace_id` narrow."""
        return self._client.transport.get(THREADS, params=_drop_none(filters))

    def list_people(self, project: str, **filters: Any) -> dict[str, Any]:
        """Who can be assigned."""
        return self._client.transport.get(PROJECT_THREADS_PEOPLE.format(project_ref=_quote(project)), params=_drop_none(filters))

    def list_link_targets(self, project: str, kind: str, **filters: Any) -> dict[str, Any]:
        """Records of one kind to link to."""
        return self._client.transport.get(
            PROJECT_THREADS_LINK_TARGETS.format(project_ref=_quote(project)), params=_drop_none({"kind": kind, **filters})
        )

    def list_projects(self, workspace_id: str | None = None) -> dict[str, Any]:
        """The projects a thread can be in."""
        return self._client.transport.get(THREADS_PROJECTS, params=_drop_none({"workspace_id": workspace_id}))

    def get(self, thread: str, *, project_id: str | None = None) -> dict[str, Any]:
        return self._client.transport.get(THREAD.format(thread_ref=_quote(thread)), params=_drop_none({"project_id": project_id}))

    def list_activity(self, thread: str, **filters: Any) -> dict[str, Any]:
        """Its history, newest page first."""
        return self._client.transport.get(THREAD_ACTIVITY.format(thread_ref=_quote(thread)), params=_drop_none(filters))

    def find_neighbors(self, thread: str, **filters: Any) -> dict[str, Any]:
        """The cards around it under a list's filters."""
        return self._client.transport.get(THREAD_NEIGHBORS.format(thread_ref=_quote(thread)), params=_drop_none(filters))

    def create(self, project: str, body: Mapping[str, Any]) -> dict[str, Any]:
        return self._client.transport.request(
            "POST", PROJECT_THREADS.format(project_ref=self.find_project_id(project)), **self._make_write(body)
        ).json()

    def update(self, thread: str, body: Mapping[str, Any], *, project_id: str | None = None) -> dict[str, Any]:
        return self._client.transport.request(
            "PATCH", THREAD.format(thread_ref=self.find_id(thread, project_id)), **self._make_write(body, project_id)
        ).json()

    def delete(self, thread_id: str, *, project_id: str | None = None) -> None:
        """By its id only: `PROJECT#12` names whichever thread has that name today, and this cannot be undone."""
        self._client.transport.request(
            "DELETE", THREAD.format(thread_ref=_quote(thread_id)), params=_drop_none({"project_id": project_id})
        )

    def add_comment(self, thread: str, body: Mapping[str, Any], *, project_id: str | None = None) -> dict[str, Any]:
        """`body`: `{body, links}`, either one or both."""
        from ....delivery.ops import is_blank_comment

        if is_blank_comment(body):
            raise errors.ValidationError("a comment needs words (`body`) or a record (`links`)")
        return self._client.transport.request(
            "POST", THREAD_COMMENTS.format(thread_ref=self.find_id(thread, project_id)), **self._make_write(body, project_id)
        ).json()

    def find_id(self, thread: str, project_id: str | None = None) -> str:
        """The thread's id: looked up when its project names it, refused while this machine has yet to create that one."""
        if _is_id(thread):
            return thread
        self._refuse_waiting(THREAD.format(thread_ref=_quote(thread)))
        return self.get(thread, project_id=project_id)["thread"]["id"]

    def find_project_id(self, project: str) -> str:
        """The project's id, by the same rule."""
        if _is_id(project):
            return project
        self._refuse_waiting(PROJECT.format(project_ref=_quote(project)))
        return self._client.transport.get(PROJECT.format(project_ref=_quote(project)))["id"]

    def _refuse_waiting(self, path: str, body: Mapping[str, Any] | None = None) -> None:
        from ....delivery.sender.sender import refuse_waiting_name

        refuse_waiting_name(self._client, path, body)

    def _make_write(self, body: Mapping[str, Any], project_id: str | None = None) -> dict[str, Any]:
        """What `transport.request` takes to send a write that a lost answer sends again, under one key. Refused while
        what a link names is still to be created from here."""
        keyed = normalize_json({**body, "request_key": body.get("request_key") or str(uuid4())})
        self._refuse_waiting(THREAD.format(thread_ref=_ANY_THREAD), keyed)
        return {"json_body": keyed, "idempotent": True, "params": _drop_none({"project_id": project_id})}


def _is_id(name: str) -> bool:
    try:
        return bool(UUID(name))
    except ValueError:
        return False


def _quote(segment: str) -> str:
    """`PROJECT#12` and all, one path segment."""
    return quote(str(segment), safe="")


def _drop_none(query: Mapping[str, Any]) -> dict[str, Any] | None:
    return {name: value for name, value in query.items() if value is not None} or None

