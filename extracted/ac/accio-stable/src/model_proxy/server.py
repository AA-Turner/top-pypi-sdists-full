from __future__ import annotations

import asyncio
import contextlib
import socket
from dataclasses import replace
from typing import Any, Iterator, Mapping, Optional

import httpx2
import uvicorn

from model_proxy.app import create_app
from model_proxy.artifacts import ArtifactStore
from model_proxy.network import create_http_client
from model_proxy.hooks import (
    Disposable,
    LLMCallRequestHandler,
    LLMCallResponseHandler,
    ModelProxyHooks,
)
from model_proxy.types.config import ModelProxyConfig, ModelProxyProviderConfig
from model_proxy.hooks.preparation import LLMCallRequestPreparationHandler
from model_proxy.types.telemetry import LangfuseConfig, new_instance_id


class _EmbeddedUvicornServer(uvicorn.Server):
    @contextlib.contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


class ModelProxyServer:
    """Own one configurable IPv4 ASGI listener without taking process signals."""

    def __init__(  # pylint: disable=too-many-locals
        self,
        *,
        session_id: str,
        provider: ModelProxyProviderConfig,
        metadata: Optional[Mapping[str, Any]] = None,
        port: int = 0,
        host: str = "127.0.0.1",
        health_check_interval_seconds: float = 0.2,
        scoped: bool = True,
        client_protocol=None,
        langfuse: LangfuseConfig | None = None,
        instance_name: str = "proxy",
        instance_id: str = "",
        artifacts=None,
        artifact_store=None,
    ) -> None:
        """Create a server from explicit runtime and proxy settings.

        ``session_id`` is the public Agent Server identity shared by every
        admitted LLM call handled by this server.
        """

        config = ModelProxyConfig(
            session_id=session_id,
            provider=provider,
            metadata=metadata if metadata is not None else {},
            port=port,
            host=host,
            health_check_interval_seconds=health_check_interval_seconds,
            scoped=scoped,
            client_protocol=client_protocol,
            langfuse=langfuse, instance_name=instance_name, instance_id=instance_id, artifacts=artifacts,
        )
        config.validate()
        self.config = config
        self.artifacts = artifact_store or (ArtifactStore(artifacts, session_id or config.instance_id,
                                                         config.metadata) if artifacts else None)
        self.hooks = ModelProxyHooks()
        self.port: Optional[int] = None
        self._socket: Optional[socket.socket] = None
        self._server: Optional[_EmbeddedUvicornServer] = None
        self._task: Optional[asyncio.Task] = None
        self._app = None
        self._started_once = False
        self._reserve_listener()

    @classmethod
    def from_config(
        cls,
        config: ModelProxyConfig,
        artifact_store=None,
    ) -> "ModelProxyServer":
        """Create a server from one complete proxy configuration."""

        return cls(
            session_id=config.session_id, provider=config.provider, metadata=config.metadata,
            port=config.port, host=config.host, health_check_interval_seconds=config.health_check_interval_seconds,
            scoped=config.scoped,
            client_protocol=config.client_protocol,
            langfuse=config.langfuse, instance_name=config.instance_name, instance_id=config.instance_id,
            artifacts=config.artifacts, artifact_store=artifact_store,
        )

    @property
    def session_id(self) -> str:
        """Return the public rollout identity bound to this server."""

        return self.config.session_id

    @property
    def proxy(self):
        """Return the ready in-process control object, never a second owner."""
        proxy = getattr(self._app.state, "proxy", None) if self._app is not None else None
        if proxy is None or not self.is_running:
            raise RuntimeError("Model Proxy has not started.")
        return proxy

    def register_llmcall_request_handler(
        self,
        handler: LLMCallRequestHandler,
        *, upstream=False,
    ) -> Disposable:
        """Observe prepared client requests or effective upstream attempts."""

        return self.hooks.register_llmcall_request_handler(handler, upstream=upstream)

    def register_llmcall_response_handler(
        self,
        handler: LLMCallResponseHandler,
        *, upstream=False,
    ) -> Disposable:
        """Observe client responses or decoded upstream payloads."""

        return self.hooks.register_llmcall_response_handler(handler, upstream=upstream)

    def register_llmcall_request_preparation(
        self, handler: LLMCallRequestPreparationHandler, *, request_headers: tuple[str, ...] = (),
        can_skip_step: bool = True,
    ) -> Disposable:
        """Register preparation; always-counting handlers can retain admission order."""
        return self.hooks.register_llmcall_request_preparation(
            handler, request_headers=request_headers, can_skip_step=can_skip_step)

    @property
    def url(self) -> str:
        """Return a locally connectable URL; wildcard listeners use loopback."""

        if self.port is None:
            raise RuntimeError("Model Proxy listener is not available")
        host = "127.0.0.1" if self.config.host == "0.0.0.0" else self.config.host
        return f"http://{host}:{self.port}"

    @property
    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    def _reserve_listener(self) -> None:
        """Reserve the listener as part of object initialization."""

        if self._socket is None:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((self.config.host, self.config.port))
                sock.listen(128)
                sock.setblocking(False)
            except BaseException:
                sock.close()
                raise
            self._socket = sock
            self.port = int(sock.getsockname()[1])

    async def start(self, timeout: float) -> str:
        if self.is_running:
            return self.url
        if self._started_once:
            self.config = replace(self.config, instance_id=new_instance_id(self.config.instance_name))
        self._started_once = True
        self._reserve_listener()
        assert self._socket is not None and self.port is not None
        sock = self._socket
        self._app = create_app(self.config, self.hooks, self.artifacts)
        uvicorn_config = uvicorn.Config(
            self._app,
            host=self.config.host,
            port=self.port,
            log_level=None if self.artifacts is not None else "warning",
            log_config=None if self.artifacts is not None else uvicorn.config.LOGGING_CONFIG,
            lifespan="on",
        )
        self._server = _EmbeddedUvicornServer(uvicorn_config)
        self._task = asyncio.create_task(self._server.serve(sockets=[sock]))
        try:
            await self._wait_until_ready(timeout)
        except BaseException:
            await self.close(timeout=min(timeout, 5.0))
            raise
        return self.url

    async def _wait_until_ready(self, timeout: float) -> None:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        async with create_http_client() as client:
            while loop.time() < deadline:
                if self._task is not None and self._task.done():
                    error = self._task.exception()
                    raise RuntimeError("Model Proxy exited during startup") from error
                try:
                    response = await client.get(
                        f"{self.url}/health",
                        timeout=min(0.5, max(0.05, deadline - loop.time())),
                    )
                    if response.status_code == 200 and response.json() == {"ok": True}:
                        return
                except (httpx2.HTTPError, ValueError):
                    pass
                await asyncio.sleep(self.config.health_check_interval_seconds)
        raise TimeoutError("Timed out waiting for Model Proxy startup")

    def flush_logs_on_exit(self) -> None:
        """Snapshot the owned Proxy even after its event loop has stopped."""
        proxy = getattr(self._app.state, "proxy", None) if self._app is not None else None
        if proxy is not None:
            proxy.flush_logs_on_exit()

    async def close(self, timeout: float = 5.0) -> None:
        deadline = asyncio.get_running_loop().time() + timeout
        cleanup_error = None
        task = self._task
        if self._server is not None:
            self._server.should_exit = True
        # Uvicorn waits for HTTP tasks before entering lifespan shutdown. Stop
        # upstream work first so long model streams cannot prevent that phase.
        proxy = getattr(self._app.state, "proxy", None) if self._app is not None else None
        try:
            if proxy is not None:
                try:
                    await proxy.close(timeout=max(0, deadline - asyncio.get_running_loop().time()))
                except Exception as exc:
                    cleanup_error = exc
            if task is not None:
                try:
                    await asyncio.wait_for(asyncio.shield(task),
                                           timeout=max(0, deadline - asyncio.get_running_loop().time()))
                except asyncio.TimeoutError:
                    task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await task
                except Exception as exc:
                    cleanup_error = cleanup_error or exc
        finally:
            if task is not None and not task.done() and not task.cancelling():
                task.cancel()
            self._release_listener()
        # A cancelled close leaves the app available for exit-time artifact recovery.
        self._app = None
        if cleanup_error is not None:
            raise RuntimeError("Model Proxy shutdown failed") from cleanup_error

    def _release_listener(self) -> None:
        if self._socket is not None:
            with contextlib.suppress(OSError):
                self._socket.close()
        self._task = None
        self._server = None
        self._socket = None
        self.port = None
