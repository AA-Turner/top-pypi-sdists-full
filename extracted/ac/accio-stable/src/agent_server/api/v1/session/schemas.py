from __future__ import annotations

import json
import warnings
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Annotated, Any, Literal, Optional

from pydantic import ConfigDict, Field, JsonValue, PrivateAttr, field_validator, model_validator

from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.types.artifacts import ArtifactsConfig
from model_proxy.types.message_policy import AdjacentUser, LateSystem, MessagePolicy

from model_proxy.types.config import (
    GenerationConfig,
    ModelProxyProviderConfig,
)

from agent_server.harnesses.claudecode.settings import compile_settings
from agent_server.harnesses.opencode.settings import compile_settings as compile_opencode_settings
from agent_server.api.v1.common import StrictModel
from agent_server.types import harness as HarnessType
from agent_server.types.session import CreateSessionInput
from agent_server.types.errors import HarnessError
from agent_server.utils.process import read_settings


class TrajectoryRequest(StrictModel):
    enabled: bool = Field(default=True, strict=True)
    builder: Literal["sft_segment"] = "sft_segment"
    summary_as_cot: bool = Field(default=False, strict=True)


class ModelCallsRequest(StrictModel):
    retain: Literal["errors", "all"] = "errors"


class ArtifactsRequest(StrictModel):
    root: str = Field(min_length=1)
    native_history: bool = Field(default=False, strict=True)
    trajectory: TrajectoryRequest = Field(default_factory=TrajectoryRequest)
    model_calls: ModelCallsRequest = Field(default_factory=ModelCallsRequest)

    @field_validator("root")
    @classmethod
    def absolute_root(cls, value):
        if not Path(value).is_absolute():
            raise ValueError("artifacts.root must be an absolute path")
        return value

    def to_config(self):
        return ArtifactsConfig(Path(self.root), self.model_calls.retain, self.trajectory.enabled,
                               self.trajectory.builder, summary_as_cot=self.trajectory.summary_as_cot,
                               native_history=self.native_history)


ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"


def _frozen_mapping(value: dict[str, Any]) -> MappingProxyType:
    return MappingProxyType(json.loads(json.dumps(value)))


def _absolute_path(value: Path | str, field: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        raise ValueError(f"{field} must be an absolute path")
    return path


class GenerationRequest(StrictModel):
    max_completion_tokens: Optional[int] = Field(default=None, gt=0, strict=True)
    temperature: Optional[float] = Field(default=None, ge=0)
    top_p: Optional[float] = Field(default=None, ge=0, le=1)
    reasoning_effort: Optional[str] = None


class ModelProviderRequest(StrictModel):
    type: Literal["http"] = "http"
    base_url: str
    model_id: Optional[str] = Field(default=None, min_length=1)
    api_key: Optional[str] = Field(default=None, repr=False)
    headers: dict[str, str] = Field(default_factory=dict)

    @field_validator("model_id")
    @classmethod
    def validate_model_id(cls, value):
        if value is not None and not value.strip():
            raise ValueError("model_id must be a non-empty string")
        return value

    @model_validator(mode="before")
    @classmethod
    def migrate_url(cls, value):
        if isinstance(value, dict) and "url" in value:
            value = dict(value)
            legacy_url = value.pop("url")
            warnings.warn(
                "model.provider.url is deprecated; migrate to model.provider.base_url.",
                FutureWarning, stacklevel=2,
            )
            value.setdefault("base_url", legacy_url)
        return value


class MessagePolicyRequest(StrictModel):
    late_system: LateSystem = LateSystem.PRESERVE
    adjacent_user: AdjacentUser = AdjacentUser.PRESERVE


class ModelProxyRequest(StrictModel):
    _config: Optional[ModelProxyProviderConfig] = PrivateAttr(default=None)
    provider: ModelProviderRequest
    max_steps: Optional[int] = Field(default=None, gt=0)
    request_timeout_seconds: float = Field(default=600, gt=0, allow_inf_nan=False)
    response_preparation_timeout_seconds: float = Field(default=600, gt=0, allow_inf_nan=False)
    attempts: int = Field(default=3, gt=0, strict=True)
    total_timeout_seconds: Optional[float] = Field(default=600, gt=0, allow_inf_nan=False)
    generation: GenerationRequest = Field(default_factory=GenerationRequest)
    extra_body: dict[str, JsonValue] = Field(default_factory=dict)
    drop_params: list[str] = Field(default_factory=list)
    message_policy: MessagePolicyRequest = Field(default_factory=MessagePolicyRequest)

    @model_validator(mode="before")
    @classmethod
    def migrate_model_id(cls, value):
        if isinstance(value, dict) and "model_id" in value:
            value = dict(value)
            legacy_id = value.pop("model_id")
            provider = value.get("provider")
            if isinstance(provider, ModelProviderRequest):
                provider = provider.model_dump()
            if isinstance(provider, dict):
                provider = dict(provider)
                provider.setdefault("model_id", legacy_id)
                value["provider"] = provider
            warnings.warn(
                "model.model_id is deprecated; migrate to model.provider.model_id.",
                FutureWarning, stacklevel=2,
            )
        return value

    @model_validator(mode="after")
    def validate_proxy_config(self) -> "ModelProxyRequest":
        self.to_config().validate()
        return self

    def to_config(self) -> ModelProxyProviderConfig:
        if self._config is not None:
            return self._config
        url = self.provider.base_url
        self._config = ModelProxyProviderConfig(
            url=url,
            protocol=LLMCallProtocol.from_url(url),
            api_key=self.provider.api_key,
            headers=_frozen_mapping(self.provider.headers),
            max_steps=self.max_steps,
            request_timeout_seconds=self.request_timeout_seconds,
            response_preparation_timeout_seconds=self.response_preparation_timeout_seconds,
            attempts=self.attempts,
            total_timeout_seconds=self.total_timeout_seconds,
            generation=GenerationConfig(
                max_completion_tokens=self.generation.max_completion_tokens,
                temperature=self.generation.temperature,
                top_p=self.generation.top_p,
                reasoning_effort=self.generation.reasoning_effort,
            ),
            extra_body=_frozen_mapping(self.extra_body),
            drop_params=tuple(self.drop_params),
            message_policy=MessagePolicy(**self.message_policy.model_dump()),
        )
        return self._config


class MCPServerRequest(StrictModel):
    transport: Literal["stdio", "streamable_http", "sse"] = "stdio"
    command: Optional[str] = None
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    cwd: Optional[str] = None
    url: Optional[str] = None
    headers: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_transport_fields(self) -> "MCPServerRequest":
        if self.transport == "stdio":
            if not self.command:
                raise ValueError("stdio MCP server requires command")
            if self.url is not None or self.headers:
                raise ValueError("stdio MCP server cannot use HTTP fields")
        else:
            if not self.url:
                raise ValueError("HTTP MCP server requires url")
            if self.command is not None or self.args or self.env or self.cwd is not None:
                raise ValueError("HTTP MCP server cannot use stdio fields")
        return self


class HarnessRuntimeRequest(StrictModel):
    agent_workspace: Optional[str] = None
    agent_home: Optional[str] = None


class SettingRequest(StrictModel):
    type: Literal["file"] = "file"
    path: str = Field(min_length=1)


class CustomSettingRequest(StrictModel):
    model_config = ConfigDict(extra="allow")
    # Pydantic validates these extras as JsonValue at runtime. Its mutable base
    # attribute is optional; expose that base contract to static consumers.
    if TYPE_CHECKING:
        __pydantic_extra__: dict[str, Any] | None
    else:
        __pydantic_extra__: dict[str, JsonValue] = Field(init=False)
    type: Literal["custom"]

    def native_config(self) -> dict[str, JsonValue]:
        return self.model_dump(exclude={"type"})


class StandardSettingRequest(StrictModel):
    type: Literal["standard"]
    subagents: Optional[bool] = Field(default=None, strict=True)
    web_search: Optional[bool] = Field(default=None, strict=True)
    web_fetch: Optional[bool] = Field(default=None, strict=True)
    max_context_tokens: Optional[int] = Field(default=None, gt=0, strict=True)
    auto_compact: Optional[bool] = Field(default=None, strict=True)
    auto_compact_window_tokens: Optional[int] = Field(default=None, gt=0, strict=True)
    auto_compact_threshold_percent: Optional[int] = Field(default=None, ge=1, le=100, strict=True)

    @model_validator(mode="after")
    def validate_compaction(self) -> "StandardSettingRequest":
        if self.auto_compact is False and (
            self.auto_compact_window_tokens is not None
            or self.auto_compact_threshold_percent is not None
        ):
            raise ValueError("Compaction window/threshold cannot be combined with auto_compact=false")
        return self


TypedSettingRequest = Annotated[
    SettingRequest | CustomSettingRequest | StandardSettingRequest,
    Field(discriminator="type"),
]


class AccioWorkRequest(StrictModel):
    start_daemon_timeout: float = Field(
        default=HarnessType.ACCIO_WORK_START_DAEMON_TIMEOUT, gt=0, allow_inf_nan=False, strict=True,
    )
    plugins: list[str] = Field(default_factory=list)


def _require_native_history(harness_id: str | None, executor: str | None) -> None:
    if (harness_id not in {"accio-work", "claudecode", "opencode"}
            or (harness_id == "accio-work" and executor is not None)):
        raise ValueError("History requires a supported native harness: accio-work, claudecode, opencode")


class LoadTrajectoryRequest(StrictModel):
    mode: Literal["sft", "native"]
    path: str = Field(strict=True, pattern=r"\S")


class HarnessConfigRequest(StrictModel):
    load_trajectory: Optional[LoadTrajectoryRequest] = None
    executor: Optional[str] = None
    accio_work: Optional[AccioWorkRequest] = None
    skills: list[str] = Field(default_factory=list)
    mcp_server: dict[str, MCPServerRequest] = Field(default_factory=dict)
    setting: Optional[TypedSettingRequest] = None
    env: dict[str, str] = Field(default_factory=dict)
    runtime: HarnessRuntimeRequest = Field(default_factory=HarnessRuntimeRequest)

    @field_validator("executor")
    @classmethod
    def nonempty_executor(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.strip():
            raise ValueError("executor must not be empty")
        return value

    @field_validator("setting", mode="before")
    @classmethod
    def validate_setting(cls, value: Any) -> Any:
        if isinstance(value, dict) and "type" not in value:
            # Existing OSS cases and callers can migrate independently.
            if "path" in value:
                return SettingRequest.model_validate(value)
            return {"type": "custom", **value}
        return value

    def to_config(
        self, defaults: HarnessType.HarnessDefaults, *, harness_id: Optional[str] = None,
        model_id: Optional[str] = None,
    ) -> HarnessType.HarnessConfig:
        env = dict(self.env)
        if self.setting is not None:
            if isinstance(self.setting, SettingRequest):
                settings: HarnessType.HarnessSettings = _absolute_path(
                    self.setting.path, "harness_config.setting.path"
                )
                if not settings.is_file():
                    raise ValueError(
                        "Harness settings path must be a readable regular file."
                    )
                try:
                    with settings.open("rb"):
                        pass
                except OSError as exc:
                    raise ValueError("Harness settings path is not readable.") from exc
            elif isinstance(self.setting, CustomSettingRequest):
                settings = _frozen_mapping(self.setting.native_config())
            else:
                if harness_id == "opencode":
                    native, mapped_env = compile_opencode_settings(
                        HarnessType.StandardSettings(**self.setting.model_dump(exclude={"type"})), model_id, env,
                    )
                elif harness_id == "claudecode":
                    native, mapped_env = compile_settings(
                        HarnessType.StandardSettings(**self.setting.model_dump(exclude={"type"}))
                    )
                else:
                    raise ValueError(f"Harness {harness_id!r} does not support standard settings")
                conflicts = mapped_env.keys() & env.keys()
                if conflicts:
                    raise ValueError(
                        "Standard settings conflict with harness_config.env keys: "
                        + ", ".join(sorted(conflicts))
                    )
                settings = _frozen_mapping(native)
                env.update(mapped_env)
        else:
            settings = MappingProxyType({})

        runtime = self.runtime

        def runtime_path(value: Optional[str], default: Path, field: str) -> Path:
            return _absolute_path(value if value is not None else default, field)

        agent_workspace = runtime_path(
            runtime.agent_workspace, defaults.agent_workspace, "runtime.agent_workspace"
        )
        agent_home = runtime_path(
            runtime.agent_home, defaults.agent_home, "runtime.agent_home"
        )

        def harness_path(value: Optional[Path]) -> Optional[Path]:
            if value is None:
                return None
            declared = _absolute_path(value, "Harness default path")
            roots = (
                (defaults.agent_workspace, agent_workspace),
                (defaults.agent_home, agent_home),
            )
            matches = [
                (source, target)
                for source, target in roots
                if declared.is_relative_to(source)
            ]
            if not matches:
                return declared
            source, target = max(matches, key=lambda item: len(item[0].parts))
            return target / declared.relative_to(source)

        if self.load_trajectory is not None:
            _require_native_history(harness_id, self.executor)

        return HarnessType.HarnessConfig(
            load_trajectory=(
                HarnessType.LoadTrajectoryConfig(**self.load_trajectory.model_dump())
                if self.load_trajectory is not None else None
            ),
            executor=self.executor,
            accio_work_plugins=tuple(
                _absolute_path(path, "harness_config.accio_work.plugins")
                for path in self.accio_work.plugins
            ) if self.accio_work is not None else (),
            accio_work_start_daemon_timeout=(
                self.accio_work.start_daemon_timeout if self.accio_work is not None
                else HarnessType.ACCIO_WORK_START_DAEMON_TIMEOUT
            ),
            skills=tuple(
                _absolute_path(item, "harness_config.skills") for item in self.skills
            ),
            mcp_servers=MappingProxyType(
                {
                    name: HarnessType.MCPServerConfig(
                        transport=item.transport,
                        command=item.command,
                        args=tuple(item.args),
                        env=MappingProxyType(dict(item.env)),
                        cwd=(
                            _absolute_path(item.cwd, f"mcp_server.{name}.cwd")
                            if item.cwd is not None
                            else None
                        ),
                        url=item.url,
                        headers=MappingProxyType(dict(item.headers)),
                    )
                    for name, item in self.mcp_server.items()
                }
            ),
            settings=settings,
            env=MappingProxyType(env),
            runtime=HarnessType.HarnessRuntimeConfig(
                agent_workspace=agent_workspace,
                agent_home=agent_home,
                settings_path=harness_path(defaults.settings_path),
                skills_path=harness_path(defaults.skills_path),
            ),
        )


class CreateSessionRequest(StrictModel):
    harness_id: str = Field(pattern=ID_PATTERN)
    session_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    model: ModelProxyRequest
    harness_config: HarnessConfigRequest = Field(default_factory=HarnessConfigRequest)
    metadata: dict[str, Any] = Field(default_factory=dict)
    artifacts: ArtifactsRequest


    @model_validator(mode="after")
    def validate_artifacts(self):
        source, rollout = self.metadata.get("source_id"), self.metadata.get("rollout_id")
        if self.artifacts.native_history:
            _require_native_history(self.harness_id, self.harness_config.executor)
        required = self.artifacts.trajectory.enabled
        if required or "source_id" in self.metadata or "rollout_id" in self.metadata:
            if not isinstance(source, str) or not source or type(rollout) is not int or rollout < 0:
                raise ValueError("metadata requires source_id and a nonnegative integer rollout_id")
        return self

    @model_validator(mode="after")
    def validate_harness_config(self) -> "CreateSessionRequest":
        config = self.harness_config
        if config.accio_work is not None and (self.harness_id != "accio-work" or config.executor is not None):
            raise ValueError("harness_config.accio_work requires the native Accio Work launcher")
        if isinstance(config.setting, StandardSettingRequest) and self.harness_id not in {"claudecode", "opencode"}:
            raise ValueError(f"Harness {self.harness_id!r} does not support standard settings")
        if self.harness_id == "accio-work":
            self._validate_accio_work()
        elif self.harness_id == "acp":
            self._validate_acp()
        elif self.harness_id == "claweval" and config.mcp_server:
            raise ValueError("Claweval does not support harness_config.mcp_server")
        elif self.harness_id == "opencode":
            self._validate_opencode_model()
            if any(server.transport == "sse" for server in config.mcp_server.values()):
                raise ValueError("OpenCode 2.x does not support legacy SSE MCP transport")
        elif self.harness_id == "codex":
            for name, server in config.mcp_server.items():
                if server.transport == "sse":
                    raise ValueError(
                        "Codex MCP server %s uses unsupported SSE transport" % name
                    )
                if server.transport == "stdio" and server.cwd is not None:
                    raise ValueError(
                        "Codex MCP server %s does not support cwd" % name
                    )
        return self

    def _validate_accio_work(self) -> None:
        config = self.harness_config
        if self.model.provider.model_id is None:
            raise ValueError("Accio Work requires model.provider.model_id")
        if config.setting is not None or config.skills or config.mcp_server:
            raise ValueError("Accio Work does not support Stable settings, skills or MCP configuration")

    def _validate_acp(self) -> None:
        config = self.harness_config
        if config.executor is None:
            raise ValueError("ACP Harness requires executor")
        if config.setting is not None:
            raise ValueError("ACP Harness does not support harness_config.setting")
        if any(server.cwd is not None for server in config.mcp_server.values()):
            raise ValueError("ACP MCP servers do not support cwd")

    def _validate_opencode_model(self) -> None:
        setting = self.harness_config.setting
        if isinstance(setting, SettingRequest):
            path = _absolute_path(setting.path, "harness_config.setting.path")
            if not path.is_file():
                raise ValueError("OpenCode setting.path must be a readable regular file")
            try:
                native = read_settings(path)
            except HarnessError as exc:
                raise ValueError("OpenCode setting.path must contain a readable JSON/JSONC object") from exc
        else:
            native = setting.native_config() if isinstance(setting, CustomSettingRequest) else {}
        legacy = set(native) & {"provider", "agent", "permission", "plugin", "autoupdate"}
        if legacy:
            raise ValueError("OpenCode 2.x does not support 1.x settings keys: " + ", ".join(sorted(legacy)))
        if isinstance(native.get("compaction"), dict) and "reserved" in native["compaction"]:
            raise ValueError("OpenCode 2.x uses compaction.buffer instead of compaction.reserved")
        if self.model.provider.model_id is not None:
            return
        model = native.get("model")
        if (not isinstance(model, str) or not model.startswith("model-proxy/")
                or not model.removeprefix("model-proxy/").strip()):
            raise ValueError("OpenCode setting.model must be model-proxy/<model_id>")

    def to_input(
        self, defaults: HarnessType.HarnessDefaults
    ) -> CreateSessionInput:
        harness_config = self.harness_config.to_config(
            defaults, harness_id=self.harness_id, model_id=self.model.provider.model_id,
        )
        harness_config = replace(harness_config, model_id=self.model.provider.model_id)
        return CreateSessionInput(
            harness_id=self.harness_id,
            session_id=self.session_id,
            model=self.model.to_config(),
            harness_config=harness_config,
            metadata=_frozen_mapping(self.metadata),
            artifacts=self.artifacts.to_config(),
        )


class GetSessionRequest(StrictModel):
    session_id: str = Field(pattern=ID_PATTERN)
    return_contains: list[Literal["history", "trajectory", "turns"]] = Field(
        default_factory=list
    )


class AbortSessionRequest(StrictModel):
    session_id: str = Field(pattern=ID_PATTERN)


class CreateSessionResponse(StrictModel):
    request_id: str
    status: str
    context: dict[str, Any]
    config: dict[str, Any]


class GetSessionResponse(StrictModel):
    request_id: str
    session_id: str
    status: str
    harness_id: str
    backend_session_id: Optional[str] = None
    message_count: int
    turn_count: int
    created_at: datetime
    updated_at: datetime
    history: Optional[list[dict[str, Any]]] = None
    trajectory: Optional[list[dict[str, Any]]] = None
    turns: Optional[dict[str, Any]] = None


class AbortSessionResponse(StrictModel):
    request_id: str
    session_id: str
    action: Literal["abort"] = "abort"
    status: str
    mode: Literal["best_effort", "noop"]
