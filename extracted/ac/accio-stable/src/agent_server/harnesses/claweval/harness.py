from __future__ import annotations

import asyncio
import contextlib
import json
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import httpx
from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessError, HarnessTransportError
from agent_server.utils.process import (
    HarnessServiceProcess,
    find_free_port,
    materialize_skills,
    merge_environment,
    read_settings,
    resolve_executable,
)


@HarnessRegister(harness_id="claweval")
class ClawevalHarness(BaseHarness):
    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> None:
        super().__init__(config, context)
        self._service_process = HarnessServiceProcess()
        self._client: Optional[httpx.AsyncClient] = None
        self._port: Optional[int] = None
        self.resume_session_id = str(uuid4())

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".claweval")
        return HarnessType.HarnessDefaults(
            agent_workspace=Path.cwd(),
            agent_home=home,
        )

    def settings(self) -> dict[str, Any]:
        if isinstance(self.config.settings, Path):
            return read_settings(self.config.settings)
        return dict(self.config.settings)

    def build_command(self, executable: str) -> list[str]:
        options = self.settings()
        command = [
            executable,
            "serve",
            "--host",
            "127.0.0.1",
            "--port",
            str(self._port),
            "--model",
            self.config.model_id or str(options.get("model", "proxy-model")),
            "--api-key",
            str(options.get("api_key", "local-key")),
            "--base-url",
            "%s/v1/chat/completions" % self.model_proxy_url,
            "--trace-dir",
            str(self.config.runtime.agent_home / "traces"),
            "--runtime-dir",
            str(self.config.runtime.agent_home),
            "--context-window",
            str(options.get("context_window", 32768)),
            "--max-tokens",
            str(options.get("max_tokens", 8192)),
            "--max-steps",
            str(options.get("max_steps", 100)),
        ]
        if options.get("temperature") is not None:
            command.extend(["--temperature", str(options["temperature"])])
        if options.get("top_p") is not None:
            command.extend(["--top-p", str(options["top_p"])])
        if options.get("compaction") is not None:
            command.extend(["--compaction-json", json.dumps(options["compaction"])])
        return command

    async def initialize(self) -> None:
        try:
            self.executable = resolve_executable(self.config, "claweval")
            await self.check_version()
            self._port = find_free_port()
            runtime = self.config.runtime
            materialize_skills(self.config, runtime.agent_workspace / ".agents" / "skills")
            await self._service_process.spawn(
                self.build_command(self.executable),
                cwd=runtime.agent_workspace,
                env=merge_environment(self.config.env),
                stdout_path=self.session_runtime.model_proxy.artifacts.root / "logs/agent.stdout.log",
                stderr_path=self.session_runtime.model_proxy.artifacts.root / "logs/agent.stderr.log",
            )
            self._client = httpx.AsyncClient(
                base_url="http://127.0.0.1:%d" % self._port, timeout=None
            )
            await self._wait_healthy()
            session_id = self.resume_session_id
            assert session_id is not None
            response = await self._client.post(
                "/v1/sessions", json={"sessionId": session_id}
            )
            response.raise_for_status()
            try:
                data = response.json()
            except ValueError as exc:
                raise HarnessError(
                    "Claweval returned invalid create-session JSON"
                ) from exc
            if not isinstance(data, dict) or data.get("sessionId") != session_id:
                raise HarnessError("Claweval returned an invalid create-session response")
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise

    async def _wait_healthy(self) -> None:
        assert self._client is not None
        for _ in range(100):
            if (
                self._service_process.process is not None
                and self._service_process.process.returncode is not None
            ):
                raise HarnessTransportError("Claweval exited during startup")
            try:
                response = await self._client.get("/health", timeout=0.5)
                if response.status_code == 200 and response.json().get("healthy"):
                    return
            except (httpx.HTTPError, ValueError):
                pass
            await asyncio.sleep(0.1)
        raise HarnessTransportError("Timed out waiting for Claweval")

    async def _run(self, turn_input: HarnessType.HarnessInput) -> None:
        session_id = self.resume_session_id
        if self._client is None or session_id is None:
            raise HarnessTransportError("Claweval is not initialized")
        self.status = HarnessType.HarnessStatus.RUNNING
        try:
            response = await self._client.post(
                "/v1/sessions/%s/runs" % session_id,
                json={"userMessage": turn_input.prompt},
            )
            response.raise_for_status()
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise
        self.status = HarnessType.HarnessStatus.COMPLETED

    async def stop(self) -> HarnessType.HarnessStopResult:
        session_id = self.resume_session_id
        if self._client is None or session_id is None:
            return HarnessType.HarnessStopResult(HarnessType.HarnessStopStatus.STOPPED)
        try:
            if self.status is HarnessType.HarnessStatus.RUNNING:
                self.status = HarnessType.HarnessStatus.ERROR
            response = await self._client.post(
                "/v1/sessions/%s/abort" % session_id, json={}
            )
            response.raise_for_status()
            data = response.json() if response.content else None
            stopped = isinstance(data, dict) and data.get("aborted") is True
            status = HarnessType.HarnessStopStatus.STOPPED if stopped else HarnessType.HarnessStopStatus.UNKNOWN
            return HarnessType.HarnessStopResult(status)
        except (httpx.HTTPError, ValueError) as exc:
            return HarnessType.HarnessStopResult(HarnessType.HarnessStopStatus.UNKNOWN, str(exc))

    async def close(self) -> None:
        if self._client is not None:
            with contextlib.suppress(Exception):
                await self.stop()
            with contextlib.suppress(Exception):
                await self._client.aclose()
            self._client = None
        await self._service_process.terminate()
        await super().close()
