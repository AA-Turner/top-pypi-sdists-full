from __future__ import annotations

import threading
from typing import TYPE_CHECKING, TypeVar
from urllib.parse import quote
from typing_extensions import Self

import anyio

from ._models import BaseModel, FinalRequestOptions

if TYPE_CHECKING:
    from ._client import Client, AsyncClient

_MARKER = "__cwevals_project__"
_PREFIX = "/v1/namespaces/wandb/scopes/"
_PATH = f"{_PREFIX}{_MARKER}/"
_RESOLVE = "/v1/namespaces/wandb/projects/resolve"


class _ResolvedProject(BaseModel):
    scope_id: str


class _ProjectScope(str):
    def __new__(cls, _project: str) -> Self:
        return super().__new__(cls, _MARKER)

    def __init__(self, project: str) -> None:
        self.project = project
        self.path: str | None = None
        self.base_url: str | None = None
        self.sync_lock = threading.Lock()
        self.async_lock = anyio.Lock()

    def check_target(self, namespace: str | None, base_url: str) -> None:
        if namespace != "wandb":
            raise ValueError("project is supported in the wandb namespace.")
        if self.base_url is not None and self.base_url != base_url:
            raise ValueError("Create a new project client to change the base URL.")
        self.base_url = base_url

    def bind(self, scope_id: str) -> None:
        if not scope_id or scope_id in (".", "..", _MARKER):
            raise ValueError("Project resolution returned an invalid scope ID.")
        self.path = f"{_PREFIX}{quote(scope_id, safe='')}/"


def project_scope(project: str | None, scope_id: str | None) -> str | None:
    if project is None:
        return scope_id
    if scope_id is not None:
        raise ValueError("Provide either project or scope_id.")
    return _ProjectScope(project)


def _project_suffix(url: str) -> str | None:
    suffix = url.removeprefix(_PATH)
    if suffix != url:
        return suffix
    if f"/scopes/{_MARKER}/" in url:
        raise ValueError("project is supported in the wandb namespace.")
    return None


def prepare_project_options(client: Client, options: FinalRequestOptions) -> None:
    scope = client.scope_id
    if not isinstance(scope, _ProjectScope) or (suffix := _project_suffix(options.url)) is None:
        return
    with scope.sync_lock:
        scope.check_target(client.namespace, str(client.base_url))
        if scope.path is None:
            result = client.get(_RESOLVE, cast_to=_ResolvedProject, options={"params": {"project": scope.project}})
            scope.bind(result.scope_id)
        assert scope.path is not None
        options.url = scope.path + suffix


_AsyncClientT = TypeVar("_AsyncClientT", bound="AsyncClient")


async def bind_async_project(client: _AsyncClientT) -> _AsyncClientT:
    scope = client.scope_id
    if isinstance(scope, _ProjectScope):
        async with scope.async_lock:
            scope.check_target(client.namespace, str(client.base_url))
            if scope.path is None:
                result = await client.get(
                    _RESOLVE, cast_to=_ResolvedProject, options={"params": {"project": scope.project}}
                )
                scope.bind(result.scope_id)
    return client


async def prepare_async_project_options(client: AsyncClient, options: FinalRequestOptions) -> None:
    scope = client.scope_id
    if isinstance(scope, _ProjectScope) and (suffix := _project_suffix(options.url)) is not None:
        await bind_async_project(client)
        assert scope.path is not None
        options.url = scope.path + suffix
