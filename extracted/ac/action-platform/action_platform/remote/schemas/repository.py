"""The settings of an app's repository on its code host."""

from __future__ import annotations

from action_platform.remote.schemas.base import Open


class Repository(Open):
    """`homepage` and `topics` are null when the host has no such field."""

    repository: str
    host: str
    url: str
    visibility: str
    description: str
    homepage: str | None = None
    topics: list[str] | None = None


class SettingChange(Open):
    before: str | list[str] | None
    after: str | list[str]


class RepositoryUpdated(Repository):
    """`applied` is false on a dry run and when nothing differs; `repository` is what `confirm` must repeat."""

    changes: dict[str, SettingChange]
    applied: bool
