"""ThreadsResource, `client.threads`: one method per research-thread route, answering what the server answers. What
`probe thread` calls, not a taught SDK surface (twin: app/projects/threads; contract: CONTRACT.md "Research threads")."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote
from uuid import UUID, uuid4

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
        return self._client.transport.get(f"/v1/projects/{_quote(project)}/threads", params=_drop_none(filters))

    def list_all(self, **filters: Any) -> dict[str, Any]:
        """Threads across projects; `project_id` and `workspace_id` narrow."""
        return self._client.transport.get("/v1/threads", params=_drop_none(filters))

    def list_people(self, project: str, **filters: Any) -> dict[str, Any]:
        """Who can be assigned."""
        return self._client.transport.get(f"/v1/projects/{_quote(project)}/threads/people", params=_drop_none(filters))

    def list_link_targets(self, project: str, kind: str, **filters: Any) -> dict[str, Any]:
        """Records of one kind to link to."""
        return self._client.transport.get(
            f"/v1/projects/{_quote(project)}/threads/link-targets", params=_drop_none({"kind": kind, **filters})
        )

    def list_projects(self, workspace_id: str | None = None) -> dict[str, Any]:
        """The projects a thread can be in."""
        return self._client.transport.get("/v1/threads/projects", params=_drop_none({"workspace_id": workspace_id}))

    def get(self, thread: str, *, project_id: str | None = None) -> dict[str, Any]:
        return self._client.transport.get(f"/v1/threads/{_quote(thread)}", params=_drop_none({"project_id": project_id}))

    def list_activity(self, thread: str, **filters: Any) -> dict[str, Any]:
        """Its history, newest page first."""
        return self._client.transport.get(f"/v1/threads/{_quote(thread)}/activity", params=_drop_none(filters))

    def find_neighbors(self, thread: str, **filters: Any) -> dict[str, Any]:
        """The cards around it under a list's filters."""
        return self._client.transport.get(f"/v1/threads/{_quote(thread)}/neighbors", params=_drop_none(filters))

    def create(self, project: str, body: Mapping[str, Any]) -> dict[str, Any]:
        return self._client.transport.request(
            "POST", f"/v1/projects/{self.find_project_id(project)}/threads", **self._make_write(body)
        ).json()

    def update(self, thread: str, body: Mapping[str, Any], *, project_id: str | None = None) -> dict[str, Any]:
        return self._client.transport.request(
            "PATCH", f"/v1/threads/{self.find_id(thread, project_id)}", **self._make_write(body, project_id)
        ).json()

    def delete(self, thread_id: str, *, project_id: str | None = None) -> None:
        """By its id only: `PROJECT#12` names whichever thread has that name today, and this cannot be undone."""
        self._client.transport.request(
            "DELETE", f"/v1/threads/{_quote(thread_id)}", params=_drop_none({"project_id": project_id})
        )

    def add_comment(self, thread: str, body: Mapping[str, Any], *, project_id: str | None = None) -> dict[str, Any]:
        return self._client.transport.request(
            "POST", f"/v1/threads/{self.find_id(thread, project_id)}/comments", **self._make_write(body, project_id)
        ).json()

    def add_attempt(self, thread: str, body: Mapping[str, Any], *, project_id: str | None = None) -> dict[str, Any]:
        return self._client.transport.request(
            "POST", f"/v1/threads/{self.find_id(thread, project_id)}/attempts", **self._make_write(body, project_id)
        ).json()

    def find_id(self, thread: str, project_id: str | None = None) -> str:
        """The thread's id: looked up when its project names it, refused while this machine has yet to create that one."""
        if _is_id(thread):
            return thread
        self._refuse_waiting(f"/v1/threads/{_quote(thread)}")
        return self.get(thread, project_id=project_id)["thread"]["id"]

    def find_project_id(self, project: str) -> str:
        """The project's id, by the same rule."""
        if _is_id(project):
            return project
        self._refuse_waiting(f"/v1/projects/{_quote(project)}")
        return self._client.transport.get(f"/v1/projects/{_quote(project)}")["id"]

    def _refuse_waiting(self, path: str, body: Mapping[str, Any] | None = None) -> None:
        from ....delivery.sender.sender import refuse_waiting_name

        refuse_waiting_name(self._client, path, body)

    def _make_write(self, body: Mapping[str, Any], project_id: str | None = None) -> dict[str, Any]:
        """What `transport.request` takes to send a write that a lost answer sends again, under one key. Refused while
        what a link names is still to be created from here."""
        keyed = normalize_json({**body, "request_key": body.get("request_key") or str(uuid4())})
        self._refuse_waiting(f"/v1/threads/{_ANY_THREAD}", keyed)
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

