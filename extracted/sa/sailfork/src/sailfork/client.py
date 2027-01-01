from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping
from typing import Any

import httpx

from ._core.client import AsyncCore, Core
from ._core.ops import SSEEvent, WaitAnswer
from ._generated.api import AsyncRepo, AsyncResources, Repo, Resources

__all__ = ["AsyncSailfork", "Sailfork"]


def _repo_bound(name: str) -> dict[str, Any]:
    owner, _, repo = name.partition("/")
    if not owner or not repo or "/" in repo:
        raise ValueError(f"a repository is owner/name, got {name}")
    return {"owner": owner, "repo": repo}


class Sailfork(Resources):
    """The Sailfork client.

    The token is `token`, else `SAILFORK_TOKEN` (sent only to `SAILFORK_HOST` or the default host), else the output of
    `sailfork auth token` when the CLI is installed.
    """

    def __init__(
        self,
        token: str | None = None,
        *,
        host: str | None = None,
        max_retries: int = 2,
        timeout: float | httpx.Timeout | None = None,
        headers: Mapping[str, str] | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._core = Core(
            token=token, host=host, max_retries=max_retries, timeout=timeout, headers=headers, http_client=http_client
        )
        super().__init__(self._core)

    @property
    def host(self) -> str:
        return self._core.host

    def repo(self, name: str) -> Repo:
        """A repository by `owner/name`; its pull requests, issues and caissons hang off it."""
        return Repo(self._core, _repo_bound(name))

    def wait(self, target: dict[str, Any], *, until: str | None = None, timeout: float = 600) -> WaitAnswer:
        """Wait on a pull, run, caisson, issue or held action; `target` is `{"kind": "pull", "owner": ..., ...}`."""
        return self._core.wait(target, until=until, timeout=timeout)

    def stream_events(self, **filters: Any) -> Iterator[SSEEvent]:
        """Live events from `/api/events/stream`, resuming after a dropped connection."""
        return self._core.sse("/api/events/stream", filters)

    def close(self) -> None:
        self._core.close()

    def __enter__(self) -> Sailfork:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class AsyncSailfork(AsyncResources):
    """`Sailfork` for asyncio."""

    def __init__(
        self,
        token: str | None = None,
        *,
        host: str | None = None,
        max_retries: int = 2,
        timeout: float | httpx.Timeout | None = None,
        headers: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._core = AsyncCore(
            token=token, host=host, max_retries=max_retries, timeout=timeout, headers=headers, http_client=http_client
        )
        super().__init__(self._core)

    @property
    def host(self) -> str:
        return self._core.host

    def repo(self, name: str) -> AsyncRepo:
        """A repository by `owner/name`; its pull requests, issues and caissons hang off it."""
        return AsyncRepo(self._core, _repo_bound(name))

    async def wait(self, target: dict[str, Any], *, until: str | None = None, timeout: float = 600) -> WaitAnswer:
        return await self._core.wait(target, until=until, timeout=timeout)

    def stream_events(self, **filters: Any) -> AsyncIterator[SSEEvent]:
        return self._core.sse("/api/events/stream", filters)

    async def aclose(self) -> None:
        await self._core.aclose()

    async def __aenter__(self) -> AsyncSailfork:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()
