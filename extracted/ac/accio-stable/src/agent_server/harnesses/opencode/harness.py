from __future__ import annotations

import asyncio
import json
import shutil
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any, BinaryIO
from uuid import uuid4

from agent_server.harnesses.attachments import validated_images
from agent_server.harnesses.base import BaseHarness, home_path
from agent_server.harnesses.session_history import LoadedTrajectory, NativeHistory
from agent_server.harnesses.opencode.session_history import read_export, write_import
from agent_server.harnesses.opencode.settings import load_settings
from agent_server.harnesses.opencode.tool import mcp_server_definition
from agent_server.harnesses.registry import HarnessRegister
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessProcessError, HarnessTransportError
from agent_server.types.llmcall import LLMAgentRole, LLMCallAttribution, LLMCompactionTrigger, LLMRequestType
from agent_server.utils.process import (
    merge_environment,
    resolve_executable,
    write_json,
)
from model_proxy.diagnostics import sanitize
from model_proxy.types.llmcall import LLMCallContext
from model_proxy.types.protocol import LLMCallProtocol


_EXPORT_TIMEOUT_SECONDS = 60


@HarnessRegister(
    harness_id="opencode",
    implemented=True,
    version="==2.2.2",
)
class OpencodeHarness(BaseHarness):
    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> None:
        super().__init__(config, context)
        self.resume_session_id = "ses_" + uuid4().hex
        self._model_id = config.model_id

    def register_model_proxy_hooks(self) -> None:
        super().register_model_proxy_hooks()
        if self._llmcall_preparation_disposer is None:
            self._llmcall_preparation_disposer = self.session_runtime.model_proxy.register_llmcall_request_preparation(
                self.prepare_llmcall_request,
                request_headers=("x-opencode-request-kind", "x-opencode-agent-id", "x-opencode-parent-agent-id",
                                 "x-opencode-agent-type", "x-opencode-compaction", "x-opencode-context-compacted"),
            )

    @staticmethod
    def normalize_llmcall_headers(request_headers: Mapping[str, str]) -> dict[str, str]:
        """Use native request kind and execution identity, never prompt heuristics."""
        native = {name.lower(): value for name, value in request_headers.items()}
        kind = {
            "primary": LLMRequestType.AGENT_LOOP, "compaction": LLMRequestType.COMPACTION,
            "title": LLMRequestType.AUXILIARY, "generate": LLMRequestType.AUXILIARY,
        }.get(native.get("x-opencode-request-kind", ""), LLMRequestType.UNKNOWN)
        parent = native.get("x-opencode-parent-agent-id")
        role = (LLMAgentRole.SUBAGENT if parent else
                LLMAgentRole.MAIN if kind is not LLMRequestType.UNKNOWN else LLMAgentRole.UNKNOWN)

        def trigger(name: str) -> LLMCompactionTrigger | None:
            value = native.get(name)
            return LLMCompactionTrigger(value) if value in {item.value for item in LLMCompactionTrigger} else None

        return LLMCallAttribution(
            request_type=kind, agent_role=role, agent_id=native.get("x-opencode-agent-id"),
            parent_agent_id=parent, agent_type=native.get("x-opencode-agent-type"),
            compaction_trigger=trigger("x-opencode-compaction") if kind is LLMRequestType.COMPACTION else None,
            context_compacted=trigger("x-opencode-context-compacted"),
        ).headers()

    def _prepare_llmcall_headers(self, context: LLMCallContext) -> dict[str, str]:
        headers = self.normalize_llmcall_headers(context.request_headers)
        provider = {
            name.lower(): value for name, value in self.session_runtime.model_proxy.config.provider.headers.items()
        }
        # Native Session identity is an Agent execution ID, not a platform Rollout.
        # Preserve explicitly configured scheduler identities, like Claude's path.
        headers["x-session-id"] = provider.get("x-session-id", context.session_id)
        headers["x-turn-id"] = provider.get("x-turn-id", context.turn_id)
        headers["x-smg-routing-key"] = provider.get("x-smg-routing-key", headers["x-session-id"])
        if "authorization" not in provider:
            headers["authorization"] = ""
        if "x-api-key" not in provider:
            headers["x-api-key"] = ""
        return headers

    @classmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        home = home_path(".opencode")
        return HarnessType.HarnessDefaults(
            agent_workspace=Path.cwd(),
            agent_home=home,
            skills_path=home / ".config" / "opencode" / "skills",
        )

    def build_config(self, provider_package: str = "@opencode/ai/providers/openai-compatible") -> dict[str, Any]:
        user = load_settings(self.config.settings)
        model = "model-proxy/" + self.config.model_id if self.config.model_id is not None else user["model"]
        model_id = model.split("/", 1)[1]
        # Model capabilities are safe metadata; connection, authentication and
        # wire model names remain owned by the managed provider.
        limits = user.get("providers", {}).get("model-proxy", {}).get("models", {}).get(model_id, {}).get("limit")
        definition: dict[str, Any] = {"modelID": model_id, "name": model_id, "capabilities": {"tools": True}}
        if limits is not None:
            definition["limit"] = limits
        agents = {name: {**item, "model": model} for name, item in user.get("agents", {}).items()}
        for name in ("build", "explore", "general", "title", "compaction"):
            agents[name] = {**agents.get(name, {}), "model": model}
        managed = {
            "model": model,
            "providers": {
                **user.get("providers", {}),
                "model-proxy": {
                    "package": provider_package,
                    "name": "Model Proxy",
                    "settings": {
                        "baseURL": "%s/v1" % self.model_proxy_url,
                        "apiKey": "local-key",
                        "transport": "http",
                        # The Proxy owns upstream read deadlines. A shorter
                        # native timeout would cancel its still-live request.
                        "timeout": False, "headerTimeout": False, "chunkTimeout": False,
                    },
                    "models": {model_id: definition},
                }
            },
            "mcp": {"servers": {
                name: mcp_server_definition(item)
                for name, item in self.config.mcp_servers.items()
            }},
            # OpenCode uses the last matching rule: defaults must precede
            # explicit standard/native tool rules, including task=deny.
            "permissions": [
                {"action": "*", "resource": "*", "effect": "allow"},
                *user.get("permissions", []),
                {"action": "question", "resource": "*", "effect": "deny"},
            ],
            "agents": agents,
            "plugins": [*user.get("plugins", []), str(self.config.runtime.agent_home / "stable-attribution")],
            "update": "disable", "share": "disabled", "warming": False,
        }
        return {**user, **managed}

    async def initialize(self) -> None:
        try:
            self.executable = resolve_executable(self.config, "opencode")
            await self.check_version()
            # Native Messages preserves thinking/signatures which cannot be
            # represented losslessly through a Chat intermediate. Responses
            # and Chat retain the existing compatible provider path.
            package = ("anthropic" if self.session_runtime.model_proxy.config.provider.protocol
                       is LLMCallProtocol.ANTHROPIC_MESSAGES else "openai-compatible")
            plugin = self.config.runtime.agent_home / "stable-attribution"
            plugin.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(__file__).with_name("attribution.mjs"), plugin / "index.js")
            write_json(plugin / "package.json", {
                "name": "stable-attribution", "type": "module", "exports": {".": "./index.js"},
            })
            managed = self.build_config("@opencode/ai/providers/" + package)
            self._model_id = managed["model"].split("/", 1)[1]
            write_json(plugin.parent / "opencode.json", managed)
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise

    def _validate_sft_blocks(self, role: str, blocks: list[dict]) -> None:
        # 2.2.2 sends only files[].data even when files[].source contains a URI.
        if role == "user" and any(part["type"] == "image_url" and not part["image_url"]["url"].startswith("data:")
                                  for part in blocks):
            raise ValueError("OpenCode SFT user images require Base64 data URLs")

    async def load_trajectory(self, trajectory: LoadedTrajectory | NativeHistory) -> None:
        assert self.executable and self.resume_session_id
        runtime = self.config.runtime
        assert self._model_id is not None
        with tempfile.TemporaryDirectory(dir=runtime.agent_home) as directory:
            path = Path(directory) / "session.json"
            if isinstance(trajectory, NativeHistory):
                if trajectory.version != self.detected_version:
                    raise ValueError("OpenCode native history version mismatch")
                database = runtime.agent_home.resolve() / ".local/share/opencode/opencode.db"
                if database.resolve() != database or database.exists():
                    raise ValueError("OpenCode native import requires a fresh session store")
            session_id = await asyncio.to_thread(write_import, path, trajectory, self.resume_session_id,
                                                 runtime.agent_workspace, self._model_id)
            await self.execute_cli_turn(
                [self.executable, "session", "import", "--standalone", str(path),
                 "--directory", str(runtime.agent_workspace)],
                env=self.build_environment(),
            )
            self.resume_session_id = session_id
            self.status = HarnessType.HarnessStatus.IDLE

    async def export_native_history(self) -> NativeHistory:
        if self.closed or self._has_cli_turn():
            raise HarnessTransportError("OpenCode is unavailable for session export")
        assert self.executable and self.resume_session_id and self.detected_version
        command = [self.executable, "session", "export", "--standalone", self.resume_session_id]
        env = self.build_environment()
        # Keep the managed process group but bypass CLI logging: stdout contains the entire history.
        try:
            async with asyncio.timeout(_EXPORT_TIMEOUT_SECONDS):
                process = await self._launch_cli_turn(command, env, pipe_stdin=False)
                stdout, stderr = await process.communicate()
            self._release_exited_cli(process)
            if self._has_cli_turn():
                raise HarnessTransportError("OpenCode export left its process group running")
        except BaseException as exc:
            # A cancelled launch can still publish a child. stop_cli_turn retains cleanup ownership
            # beyond this wait budget while its existing TERM/KILL escalation finishes.
            try:
                stopped = await asyncio.wait_for(self.stop_cli_turn(), timeout=11)
            except TimeoutError as stop_error:
                raise HarnessTransportError("OpenCode export process group cleanup timed out") from stop_error
            if stopped.status is not HarnessType.HarnessStopStatus.STOPPED:
                raise HarnessTransportError("OpenCode export process group exit unconfirmed") from exc
            if isinstance(exc, TimeoutError):
                raise HarnessTransportError(
                    f"OpenCode session export timed out after {_EXPORT_TIMEOUT_SECONDS}s",
                    {"timeout_seconds": _EXPORT_TIMEOUT_SECONDS},
                ) from exc
            raise
        if process.returncode:
            detail = sanitize(stderr.decode("utf-8", errors="replace"), self._cli_secrets(env))
            raise HarnessProcessError(
                f"OpenCode session export failed (exit {process.returncode}): {detail[-4000:]}",
                {"exit_code": process.returncode, "stderr_tail": detail[-4000:],
                 "stderr_truncated": len(detail) > 4000},
            )
        data = await asyncio.to_thread(read_export, stdout, self.resume_session_id)
        return NativeHistory(self.detected_version, data)

    def build_command(self, prompt: str) -> list[str]:
        if self.closed:
            raise HarnessTransportError("OpenCode Harness is closed")
        if self.executable is None or self.resume_session_id is None:
            raise HarnessTransportError("OpenCode is not initialized")
        if prompt.strip() == "/compact":
            return [self.executable, "api", "--standalone", "POST",
                    f"/api/session/{self.resume_session_id}/command", "--data",
                    json.dumps({"name": "stable-compact", "text": ""})]
        command = [
            self.executable,
            "run",
            "--standalone",
            "--auto",
            "--format",
            "json",
            "--agent",
            "build",
            "--title",
            self.context.session_id,
        ]
        command.extend(("--session", self.resume_session_id))
        return command

    def build_environment(self) -> dict[str, str]:
        runtime = self.config.runtime
        # Keep OpenCode's config, session data, cache, and state inside this
        # Harness runtime. One managed file supplies Model Proxy and MCP settings;
        # disabling auto-update keeps installation out of Turn execution.
        extra_env = {
            "HOME": str(runtime.agent_home),
            # V2 resolves its session location from PWD before process.cwd().
            "PWD": str(runtime.agent_workspace),
            "XDG_CONFIG_HOME": str(runtime.agent_home / ".config"),
            "XDG_CACHE_HOME": str(runtime.agent_home / ".cache"),
            "XDG_DATA_HOME": str(runtime.agent_home / ".local" / "share"),
            "XDG_STATE_HOME": str(runtime.agent_home / ".local" / "state"),
            "OPENCODE_CONFIG": str(runtime.agent_home / "opencode.json"),
            "OPENCODE_CONFIG_DIR": "",
            "OPENCODE_DISABLE_PROJECT_CONFIG": "true",
            "OPENCODE_CONFIG_PROJECT_DISABLE": "true",
            "OPENCODE_DISABLE_CLAUDE_CODE": "true",
            "OPENCODE_DISABLE_CLAUDE_CODE_SKILLS": "true",
            "OPENCODE_CONFIG_CONTENT": "",
            "OPENCODE_DISABLE_AUTOUPDATE": "true",
            # A background catalog refresh can change the tool list between steps.
            "OPENCODE_DISABLE_MODELS_FETCH": "true",
        }
        return merge_environment(self.config.env, extra_env)

    def supports_attachments(self, turn_input: HarnessType.HarnessInput) -> bool:
        return turn_input.prompt.strip() != "/compact" and all(item.source == "path" for item in turn_input.attachments)

    def _image_args(self, turn_input: HarnessType.HarnessInput) -> list[str]:
        paths = [item.value for item in turn_input.attachments]
        args = []
        for image in validated_images(self.config.runtime.agent_workspace, paths):
            args.extend(("--file", str(image.path)))
        return args

    async def _run(self, turn_input: HarnessType.HarnessInput) -> list[dict]:
        prompt = turn_input.prompt
        command = self.build_command(prompt)
        if turn_input.attachments:
            command.extend(await asyncio.to_thread(self._image_args, turn_input))
        completion = self.config.runtime.agent_home / f"opencode-{uuid4().hex}.completed"
        completion.parent.mkdir(parents=True, exist_ok=True)
        environment = self.build_environment()
        environment.update(STABLE_OPENCODE_COMPLETION=str(completion),
                           STABLE_OPENCODE_SESSION_ID=self.resume_session_id or "")
        try:
            return await self._run_cli_turn_with_events(
                command, env=environment,
                # V2 quotes positional arguments. Stdin preserves the exact prompt.
                input_bytes=b"" if prompt.strip() == "/compact" else prompt.encode("utf-8"),
            )
        finally:
            completion.unlink(missing_ok=True)

    async def _collect_cli_events(
        self, command: list[str], env: Mapping[str, str], input_bytes: bytes | None, output: BinaryIO,
    ) -> list[dict]:
        compact = command[1:2] == ["api"]
        completion = Path(env["STABLE_OPENCODE_COMPLETION"])
        try:
            await self.execute_cli_turn(command, env=env, input_bytes=input_bytes, stdout_file=output)
        except HarnessProcessError as exc:
            if compact or exc.details.get("exit_code") != 1:
                raise
            confirmed = self._completion(completion)
            if not confirmed:
                raise
            self.status = HarnessType.HarnessStatus.COMPLETED
        else:
            confirmed = not compact and self._completion(completion)
        if compact:
            return []
        output.seek(0)
        return self._parse_events(output, confirmed)

    def _completion(self, path: Path) -> bool:
        return bool(self.resume_session_id) and path.is_file() and path.read_bytes() == self.resume_session_id.encode()

    def _parse_events(self, output, confirmed: bool = False) -> list[dict]:
        events = super()._parse_events(output)
        # A current-session receipt confirms recovery even when the stream contains an error.
        if not confirmed:
            for event in events:
                if event.get("sessionID") == self.resume_session_id and event.get("type") == "error":
                    error = event.get("error")
                    reason = error.get("message") if isinstance(error, dict) else error
                    raise HarnessTransportError(f"OpenCode reported a native execution error: {str(reason)[:4000]}")
        return events

    async def stop(self) -> HarnessType.HarnessStopResult:
        return await self.stop_cli_turn()

    async def close(self) -> None:
        if self.closed:
            return
        await super().close()
