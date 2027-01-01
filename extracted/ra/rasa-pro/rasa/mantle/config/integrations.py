"""Integration configuration types.

``integrations.yml`` is copied into the agent build at train time. Runtime
readers use different copies:

- The orchestrator names its group in ``agent.yml``. Definitions are read
  from the live ``model_groups`` section so a restart picks up LLM changes
  without retraining. A leftover ``llm:`` section is invalid.
- Model groups used for reference embeddings are resolved from the packaged
  snapshot so query vectors match the index built at train time.

These types are the validated representation of that file.
"""

from __future__ import annotations

from typing import Any, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from rasa.core.config.available_endpoints import MCPMetaMapConfig
from rasa.mantle.config.urls import validate_http_url
from rasa.shared.agents.auth.utils import validate_secrets_in_params
from rasa.shared.project_structure import MANTLE_AGENT_FILE, MANTLE_INTEGRATIONS_FILE

LEFTOVER_LLM_SECTION_MESSAGE = (
    f"'{MANTLE_INTEGRATIONS_FILE}' must not contain an 'llm:' section. "
    f"Set 'orchestrator.model_group' in '{MANTLE_AGENT_FILE}' instead."
)

# Same fold as CALM ``MCPServerConfig``: these stay on the model, everything
# else (token / api_key / oauth / module, plus header knobs) lands in
# ``additional_params`` for AgentAuthManager. ``pre_call_hook`` is a first-class
# CALM field and is intentionally omitted here.
_MCP_ADDITIONAL_PARAMS_KEY = "additional_params"
_MCP_SERVER_BASE_FIELDS = frozenset(
    {"name", "url", "type", "meta_map", "tool_timeout", _MCP_ADDITIONAL_PARAMS_KEY}
)
_MCP_SUPPORTED_TYPES = frozenset({"http", "https"})
_MCP_URL_NAME = "MCP server URL"
_MCP_AUTH_KEYS = frozenset({"token", "api_key", "oauth", "module"})
_MCP_UNSUPPORTED_FIELDS = frozenset(
    {"auth", "token_env", "pre_call_hook", "protocol_version"}
)


def _infer_mcp_server_type(url: str) -> str:
    """Infer ``http`` / ``https`` from the URL scheme."""
    return urlparse(validate_http_url(url, name=_MCP_URL_NAME)).scheme.lower()


class MCPServerSpec(BaseModel):
    """One MCP tool server from ``integrations.yml``.

    A named record. Extra keys fold into ``additional_params``. ``type`` is
    inferred from the URL when omitted. ``tool_timeout`` is its own field.
    ``pre_call_hook`` and ``meta_map.from_slots`` are rejected.
    ``meta_map.from_memory`` maps skill or project memory into ``_meta``.
    """

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        ...,
        min_length=1,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$",
        description=(
            "The name of the MCP server. Same charset as ``mcp/<name>:<tool>`` "
            "imports: letters, digits, ``_``, ``.``, and ``-``."
        ),
    )
    url: str = Field(..., description="The URL of the MCP server.")
    type: str = Field(
        default="http",
        description="The type of the MCP server (``http`` or ``https``).",
    )
    additional_params: dict[str, Any] = Field(
        default_factory=dict,
        description="Auth and extra transport parameters for the MCP server.",
    )
    meta_map: Optional[MCPMetaMapConfig] = Field(
        default=None,
        description=(
            "Optional _meta sent with MCP tool calls. ``static`` is fixed; "
            "``from_memory`` is read from skill or project memory at call time."
        ),
    )
    tool_timeout: Optional[float] = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="Per-call timeout in seconds for tools on this server.",
    )

    @model_validator(mode="before")
    @classmethod
    def collect_additional_params(cls, values: Any) -> Any:
        """Fold top-level extras into ``additional_params`` (same as CALM)."""
        if not isinstance(values, dict):
            return values
        data = dict(values)
        extras = {k: v for k, v in data.items() if k not in _MCP_SERVER_BASE_FIELDS}
        if extras:
            merged = dict(data.get(_MCP_ADDITIONAL_PARAMS_KEY) or {})
            merged.update(extras)
            data[_MCP_ADDITIONAL_PARAMS_KEY] = merged
            for key in extras:
                data.pop(key, None)
        if not data.get("type") and data.get("url"):
            data["type"] = _infer_mcp_server_type(str(data["url"]))
        return data

    @model_validator(mode="after")
    def validate_server(self) -> "MCPServerSpec":
        """Validate type, URL, auth, secrets, and unsupported CALM-only keys."""
        if self.type not in _MCP_SUPPORTED_TYPES:
            raise ValueError(f"Invalid MCP server type: {self.type}")
        if not self.name.strip() or not self.url.strip():
            raise ValueError("Name and URL cannot be empty")
        validate_http_url(self.url, name=_MCP_URL_NAME)
        unsupported = sorted(
            _MCP_UNSUPPORTED_FIELDS.intersection(self.additional_params)
        )
        if unsupported:
            raise ValueError(
                "Unsupported MCP server field(s): "
                f"{unsupported}. Any additional key is currently not supported."
            )
        configured_auth = sorted(_MCP_AUTH_KEYS.intersection(self.additional_params))
        if len(configured_auth) > 1:
            raise ValueError(
                "Configure at most one MCP transport auth method; found "
                f"{configured_auth}."
            )
        if self.additional_params:
            validate_secrets_in_params(self.additional_params, "MCP server")
        if self.meta_map is not None and self.meta_map.from_slots is not None:
            raise ValueError(
                "meta_map.from_slots is not supported. Use meta_map.from_memory "
                "for skill memory, or meta_map.static for fixed per-call MCP _meta."
            )
        return self


_BUILTIN_KNOWLEDGE_STORE_TYPES = frozenset({"qdrant", "milvus", "faiss"})


_KNOWLEDGE_STORE_BASE_FIELDS = frozenset({"id", "type", "embeddings", "params"})


def _knowledge_store_json_schema(schema: dict[str, Any]) -> None:
    """Open the authoring schema for connection keys written beside ``id``.

    ``extra="forbid"`` closes the generated schema, but train folds those keys
    into ``params`` before that check. Studio validates the schema, so it has
    to accept the same YAML.
    """
    schema["additionalProperties"] = True


def _accepted_builtin_settings(store_type: str) -> Optional[frozenset[str]]:
    """Returns keys ``connect`` reads for a builtin, or None for a custom class.

    The allowlist comes from the published knowledge API, and only once a
    builtin entry is validated, for that entry's store alone. Importing this
    module does not pin a version or load the vector clients, and validating
    one store does not load the other two.
    """
    if store_type not in _BUILTIN_KNOWLEDGE_STORE_TYPES:
        return None
    from rasa.api.knowledge._factory import builtin_connect_param_keys

    return builtin_connect_param_keys(store_type=store_type)[store_type]


class KnowledgeStoreConfig(BaseModel):
    """Config for one searchable knowledge store from ``knowledge_stores:``.

    A store the agent can retrieve from via the built-in ``search_knowledge``
    tool. ``type`` is a builtin short name (``faiss`` / ``qdrant`` / ``milvus``)
    or a ``module.path.ClassName`` import of a Mantle
    ``rasa.api.knowledge.v1.KnowledgeStore`` subclass. This model checks only
    the shape of ``type`` and never imports the class: project validation
    imports it, with the project on ``sys.path``, and requires a
    ``KnowledgeStore`` subclass. ``embeddings`` names a
    model group in the live ``integrations.yml``. The external collection is not
    built by train, so a URL or key change does not require a retrain.

    Any other key is a connection setting for the store. Keys are folded into
    ``params``, which the store receives as ``KnowledgeStoreSettings.params``.
    A nested ``params`` mapping is merged with them, and a flat key wins over
    the same key in the nested mapping. When ``params`` is not a mapping, the
    flat keys stay in place so validation reports the type error and those
    keys. A builtin store rejects a key its ``connect`` method does not read.
    A custom class keeps every key, because train cannot see which names that
    class reads.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        hide_input_in_errors=True,
        json_schema_extra=_knowledge_store_json_schema,
    )

    id: str = Field(min_length=1)
    type: str = Field(min_length=1)
    embeddings: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _fold_settings_into_params(cls, values: Any) -> Any:
        """Move flat connection keys into ``params`` when it can be merged.

        A non-mapping ``params`` is left as given, with the flat keys still
        present, so validation reports the type error and the unexpected keys.
        """
        if not isinstance(values, dict):
            return values
        nested_params = values.get("params")
        if nested_params is not None and not isinstance(nested_params, dict):
            return values
        data = dict(values)
        flat_settings = {
            key: data.pop(key)
            for key in list(data)
            if key not in _KNOWLEDGE_STORE_BASE_FIELDS
        }
        if flat_settings:
            data["params"] = {**(nested_params or {}), **flat_settings}
        return data

    @property
    def is_custom_class(self) -> bool:
        """Whether ``type`` is a ``module.path.ClassName`` import, not a builtin."""
        return self.type not in _BUILTIN_KNOWLEDGE_STORE_TYPES

    @field_validator("type")
    @classmethod
    def _validate_knowledge_store_type(cls, value: str) -> str:
        if value in _BUILTIN_KNOWLEDGE_STORE_TYPES or "." in value:
            return value
        allowed = ", ".join(sorted(_BUILTIN_KNOWLEDGE_STORE_TYPES))
        raise ValueError(
            f"Unknown knowledge store type '{value}'. "
            f"Use a builtin ({allowed}) or a module.path.ClassName import path."
        )

    @model_validator(mode="after")
    def _reject_unknown_builtin_settings(self) -> "KnowledgeStoreConfig":
        """Reject a builtin setting that ``connect`` would ignore."""
        accepted = _accepted_builtin_settings(self.type)
        if accepted is None:
            return self
        unknown = sorted(set(self.params) - accepted)
        if not unknown:
            return self
        if len(accepted) == 0:
            raise ValueError(
                f"Knowledge store type '{self.type}' does not accept connection "
                f"settings; unknown setting(s): {', '.join(unknown)}."
            )
        names = ", ".join(sorted(accepted))
        raise ValueError(
            f"Unknown setting(s) for knowledge store type '{self.type}': "
            f"{', '.join(unknown)}. Accepted settings: {names}."
        )


class IntegrationConfig(BaseModel):
    """Sections of ``integrations.yml`` this model owns.

    ``channels`` and ``tracing`` are real sections parsed elsewhere, so unknown
    keys stay ignored. A leftover ``llm:`` key is rejected: the orchestrator
    names its group in ``agent.yml``.
    """

    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)

    mcp_servers: list[MCPServerSpec] = Field(default_factory=list)
    knowledge_stores: list[KnowledgeStoreConfig] = Field(default_factory=list)
    model_groups: list[dict[str, Any]] = Field(default_factory=list)
    """Raw model-group declarations (``{id, models: [...]}``).

    Parsed/validated via ``ModelGroupConfig`` in ``config/validation.py`` and
    resolved at runtime by ``resolve_model_client_config``.
    """

    @model_validator(mode="before")
    @classmethod
    def _reject_leftover_llm_section(cls, values: Any) -> Any:
        """Reject ``llm:`` so dropping the field does not hide the section."""
        if isinstance(values, dict) and "llm" in values:
            raise ValueError(LEFTOVER_LLM_SECTION_MESSAGE)
        return values
