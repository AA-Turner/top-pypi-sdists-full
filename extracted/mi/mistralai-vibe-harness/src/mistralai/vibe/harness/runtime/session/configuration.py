"""Harness-owned defaults and configuration rules for portable Session behavior."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from pydantic import JsonValue

from ...app_server.session.models.configuration import AgentHarnessState, PartialAgentHarnessState
from ...core import protocol as core_protocol
from ...core._native import ContextDoesNotFitError, InvalidConfigurationError
from ..completion.config import parse_completion_config, response_format_provider
from ..completion.extensions import completion_config_keys
from ..completion.profile.types import ProfileError
from .programs import DEFAULT_PROGRAM_EXECUTION_POLICY

BASH_DEFAULT_TIMEOUT_SECONDS = 120
"""Seconds a bash command runs on an agents SDK host when the call does not say."""
BASH_MAX_TIMEOUT_SECONDS = 300
"""The longest timeout a bash call may ask for on an agents SDK host."""
BASH_TIMEOUT = core_protocol.BashTimeoutSettings(
    default_seconds=BASH_DEFAULT_TIMEOUT_SECONDS, max_seconds=BASH_MAX_TIMEOUT_SECONDS
)
"""The bash timeouts an agents SDK host runs, which Core states to the model and fills
into a call without its own. A Host may pass its own instead."""


@dataclass(frozen=True, slots=True)
class DeclaredBashMaxTimeout:
    """The bash maximum a Host declared, and the setting it was declared by.

    Core rejects a call above ``seconds``. The sandbox a Session opens, and the Host
    that runs it, each refuse a maximum they cannot honour, naming ``setting``.
    """

    seconds: int
    setting: str


BASH_MAX_TIMEOUT = DeclaredBashMaxTimeout(
    seconds=BASH_MAX_TIMEOUT_SECONDS,
    setting="the agents SDK bash maximum timeout (BASH_MAX_TIMEOUT_SECONDS)",
)
"""The bash maximum of a Host that declares none: ``BASH_TIMEOUT``'s."""


def declared_bash_max_timeout(
    bash_timeout: core_protocol.BashTimeoutSettings | None, *, setting: str
) -> DeclaredBashMaxTimeout:
    """The bash maximum a Host running ``bash_timeout`` declares, named ``setting``.

    ``None`` is ``BASH_TIMEOUT``, what a Host without its own runs, so it declares
    ``BASH_MAX_TIMEOUT``. A Session composition calls this once and gives the result to
    its sandbox and its Host, so both check the maximum the Session runs.
    """
    if bash_timeout is None:
        return BASH_MAX_TIMEOUT
    return DeclaredBashMaxTimeout(seconds=bash_timeout.max_seconds, setting=setting)


class BashMaxTimeoutRefusedError(ValueError):
    """A sandbox or Host cannot run bash commands as long as the declared maximum."""

    def __init__(
        self,
        declared: DeclaredBashMaxTimeout,
        *,
        ceiling_seconds: int,
        holder: str,
        reason: str,
    ) -> None:
        super().__init__(
            f"{declared.setting} is {declared.seconds}s, but {holder} cannot run a command "
            f"longer than {ceiling_seconds}s: {reason}. "
            f"Set {declared.setting} to {ceiling_seconds} or less."
        )
        self.declared = declared
        self.ceiling_seconds = ceiling_seconds
        self.holder = holder


def bash_timeout(
    default_seconds: int | None,
    max_seconds: int | None,
    *,
    default_setting: str,
    max_setting: str,
) -> core_protocol.BashTimeoutSettings:
    """The bash timeouts a Session runs: the default and maximum set in its Host's
    configuration, or ``BASH_TIMEOUT`` when neither is set.

    The default is what a call without a timeout gets; the maximum caps what a call
    may ask for. They are set together: one without the other is a configuration
    error naming both ``default_setting`` and ``max_setting``, the names they are set
    by. Neither is worked out from the other.

    The Vibe local harness has a twin of this function, as neither package depends on
    the other; change both together.
    """
    if default_seconds is None and max_seconds is None:
        return BASH_TIMEOUT
    if default_seconds is None or max_seconds is None:
        set_alone, missing = (
            (default_setting, max_setting)
            if max_seconds is None
            else (max_setting, default_setting)
        )
        raise ValueError(f"{set_alone} is set without {missing}. Set both, or neither.")
    return core_protocol.BashTimeoutSettings(
        default_seconds=default_seconds, max_seconds=max_seconds
    )


@dataclass(frozen=True, slots=True)
class CompactionModelFacts:
    """What Core needs to know about a separate compaction model."""

    input_modalities: list[core_protocol.InputModality] | None
    """What it reads, or ``None`` when it reads what the agent model reads."""
    window: core_protocol.CompactionModelWindow
    """Its window, which sizes the summary requests."""
    instruction_bundle: str | None = None
    max_images: int | None = None
    """The most images one of its requests holds, or ``None`` for the agent model's limit."""


def build_default_harness_settings(
    *,
    compaction: core_protocol.CompactionPolicy,
    model_facts: core_protocol.ModelFacts,
    compaction_model: CompactionModelFacts | None = None,
    in_context: str | None = None,
    turn: core_protocol.TurnSettings | None = None,
    command_environment: core_protocol.CommandEnvironment | None = None,
    large_output: core_protocol.LargeOutputPolicy | None = None,
    bash_timeout: core_protocol.BashTimeoutSettings | None = None,
    bash: core_protocol.BashSettings | None = None,
    catalogs: core_protocol.CatalogPlacement | None = None,
    permissions: core_protocol.PermissionPolicy | None = None,
    file_system: bool = True,
    skills: bool = True,
    programmatic: bool = True,
    programmatic_sleep: bool = True,
    sessions: bool = False,
) -> core_protocol.HarnessSettings:
    """Build complete Core settings from portable Runtime defaults.

    ``sessions`` offers the experimental ``tools.sessions`` (it needs ``programmatic``).

    ``bash_timeout`` is what the Host runs bash commands with; ``None`` is
    ``BASH_TIMEOUT``. ``bash`` is the Host's bash settings, such as whether the
    bash input offers an optional ``description``. ``catalogs`` is where Core places its
    catalogs (system prompt by default, omitted on wire, or keyed user-role instructions).
    ``compaction_model`` holds the facts of a separate compaction model; ``None`` when
    compaction runs on the agent model.
    """

    return core_protocol.HarnessSettings(
        route_instruction=in_context,
        turn=turn or core_protocol.TurnSettings(),
        context=core_protocol.ContextSettings(
            compaction=compaction,
            model_facts=model_facts,
            compaction_model_input_modalities=(
                compaction_model.input_modalities if compaction_model is not None else None
            ),
            compaction_model_window=(
                compaction_model.window if compaction_model is not None else None
            ),
            compaction_model_max_images=(
                compaction_model.max_images if compaction_model is not None else None
            ),
            catalogs=catalogs,
        ),
        tools=core_protocol.ToolSettings(
            programmatic=core_protocol.ProgrammaticToolSettings(
                mode="enabled" if programmatic else "disabled",
                sleep="enabled" if programmatic and programmatic_sleep else "disabled",
                max_effects=DEFAULT_PROGRAM_EXECUTION_POLICY.max_effects,
                max_operations=DEFAULT_PROGRAM_EXECUTION_POLICY.max_operations,
                max_elapsed_ms=DEFAULT_PROGRAM_EXECUTION_POLICY.elapsed_budget_ms,
                max_sleep_ms=DEFAULT_PROGRAM_EXECUTION_POLICY.max_sleep_ms,
            ),
            subagents=core_protocol.DisabledRuntimeToolFeature(),
            background_processes=core_protocol.DisabledRuntimeToolFeature(),
            file_system=(
                core_protocol.EnabledFileSystem(
                    read_file=core_protocol.ReadFileSupport(images="native")
                )
                if file_system
                else core_protocol.DisabledRuntimeToolFeature()
            ),
            command_environment=command_environment or core_protocol.UnixCommandEnvironment(),
            skills=(
                core_protocol.EnabledRuntimeToolFeature()
                if skills
                else core_protocol.DisabledRuntimeToolFeature()
            ),
            large_output=large_output or core_protocol.DisabledLargeOutputPolicy(),
            bash_timeout=bash_timeout or BASH_TIMEOUT,
            bash=bash or core_protocol.BashSettings(),
            permissions=permissions,
            sessions=(
                core_protocol.EnabledRuntimeToolFeature()
                if sessions
                else core_protocol.DisabledRuntimeToolFeature()
            ),
        ),
    )


WRITABLE_COMPLETION_KEYS = frozenset(
    {
        "model",
        "temperature",
        "top_p",
        "reasoning_effort",
        "max_tokens",
        "context_window",
        "max_output_tokens",
        "input_modalities",
        "max_images",
        "thinking",
        "think",
    }
)
"""The `completion` keys a running Session applies through `config/write`: the model, its
sampling and reasoning settings, and its limits. The provider keys
(`_PROVIDER_COMPLETION_KEYS`) change only as a provider move (`moves_provider`); any other
key (retries, timeouts) is refused as `completion.<key>`."""
_PROVIDER_COMPLETION_KEYS = frozenset(
    {"type", "base_url", "api_key_env_var", "access_token_env_var", "project_id", "region"}
)
"""The `completion` keys that name the provider: its type, endpoint and credential variable
(`access_token_env_var` on Vertex AI), and a cloud's project and region (Vertex AI, Amazon
Bedrock), which name its endpoint too.
A `config/write` that changes them moves the Session to that provider (`moves_provider`):
between Turns only, and with the compaction model, which must name the same provider."""
WRITABLE_CONFIG_FIELDS = frozenset(
    {
        "auto_compact_threshold",
        "max_iterations",
        "tools",
        "hooks",
        "mcps",
        "connectors",
        "subagents",
        "plugins",
        "plugin_sources",
        "plugin_listing_key",
        "skills",
        "skill_catalog_fingerprint",
        "skill_sources",
    }
)
"""The `AgentHarnessState` fields, besides the writable keys of `completion` and
`compaction_completion`, that `config/write` changes on a running Session."""
MOVE_WRITABLE_CONFIG_FIELDS = frozenset(
    {
        "workdir",
        "instructions",
    }
)
"""Besides `WRITABLE_CONFIG_FIELDS`, the `AgentHarnessState` fields a `config/write` that moves the
Session to another folder changes: the folder, and what the new folder brings."""

_COMPLETION_FIELDS = frozenset({"completion", "compaction_completion"})
_RESPONSE_FORMAT_KEY = "response_format"


def refused_config_fields(
    current: AgentHarnessState,
    written: AgentHarnessState,
    *,
    writable: frozenset[str],
) -> tuple[str, ...]:
    """The fields, sorted, that `written` changes but a running Session keeps.

    A field outside `writable` is named by its name; a `completion` or
    `compaction_completion` key outside `WRITABLE_COMPLETION_KEYS` by a dotted name, such
    as `completion.api_timeout`. The provider keys (`_PROVIDER_COMPLETION_KEYS`) are writable
    when `written` moves the provider (`moves_provider`), which may also drop the keys of the
    old provider's settings; the compaction model's provider keys must then name the new
    provider.
    """
    # Open item for the permission-mode rework: hooks and subagents are replaced as written,
    # so a caller can drop the parent's permission hook here (the agents_sdk
    # `agents-sdk:permission:<mode>` hook, root or child) that assembly otherwise carries.
    # Deliberately not guarded; the rework owns the fix.
    changed_fields = {
        field_name
        for field_name in type(current).model_fields
        if field_name not in _COMPLETION_FIELDS
        and getattr(current, field_name) != getattr(written, field_name)
    }
    moves = moves_provider(current.completion, written.completion)
    refused = (
        (changed_fields - writable)
        | _refused_completion_keys(current.completion, written.completion, moves=moves)
        | _refused_compaction_completion_fields(
            current.compaction_completion,
            written.compaction_completion,
            written.completion,
            moves=moves,
        )
    )
    return tuple(sorted(refused))


def moves_provider(current: Mapping[str, object], written: Mapping[str, object]) -> bool:
    """Whether the `completion` `written` names another provider than `current` does: another
    type, endpoint, credential variable, or cloud project or region, as written (a key left out
    reads as null).

    `config/write`'s rule (`refused_config_fields`) and the Runtime's check that no Turn runs
    when the move commits both read it, so they cannot disagree."""
    return _provider_keys(current) != _provider_keys(written)


def _provider_keys(completion: Mapping[str, object]) -> dict[str, object]:
    return {key: completion.get(key) for key in _PROVIDER_COMPLETION_KEYS}


def refused_patch_fields(
    patch: PartialAgentHarnessState,
    *,
    writable: frozenset[str],
    writable_completion_keys: frozenset[str],
) -> tuple[str, ...]:
    """The fields, sorted, that `patch` sets but the host keeps, named as `refused_config_fields`
    names them.

    For a host that checks a patch without the Session's whole configuration, such as a durable
    host's fork, which holds only the settings it stores. A field outside `writable` is named by
    its name; in a `completion` or `compaction_completion` field inside `writable`, a key outside
    `writable_completion_keys` by a dotted name, such as `completion.top_p`, and null, which would
    remove the whole field, by the field's name. Unlike
    `refused_config_fields`, a field the patch sets to the value it already has is named too: the
    current value is not known here.
    """
    refused: set[str] = set()
    for field_name in patch.model_fields_set:
        if field_name not in writable:
            refused.add(field_name)
        elif field_name in _COMPLETION_FIELDS:
            keys = getattr(patch, field_name)
            if keys is None:
                refused.add(field_name)
                continue
            refused.update(
                f"{field_name}.{key}" for key in keys if key not in writable_completion_keys
            )
    return tuple(sorted(refused))


def immutable_config_message(refused: tuple[str, ...]) -> str:
    """The message of a refusal of the fields `refused_config_fields` names: a `config/write`
    or a fork that changes what the running Session keeps."""
    if refused == ("subagent_policy",):
        return (
            "A running Session cannot change its subagent policy; the Session Tree keeps "
            "the policy it started with"
        )
    return f"Local Session configuration cannot change immutable field(s): {', '.join(refused)}"


def config_refusal_code(
    error: Exception,
) -> Literal["context_does_not_fit", "invalid_config"] | None:
    """The `SessionConfigRejectedCode` of a configuration that the Session cannot run, or None for
    another failure.

    `context_does_not_fit`: the Session's context cannot move to the new model.
    `invalid_config`: a model setting that the profile refuses, or a Core configuration error,
    which names the Core setting it concerns.
    """
    if isinstance(error, ContextDoesNotFitError):
        return "context_does_not_fit"
    if isinstance(error, ProfileError | InvalidConfigurationError):
        return "invalid_config"
    return None


def merge_config_patch(
    current: AgentHarnessState, patch: PartialAgentHarnessState
) -> AgentHarnessState:
    """`current` with `patch` applied, validated as a whole.

    A field `patch` leaves out keeps its value and a field it sets replaces it, null
    included. The keys `patch` gives in `completion` and `compaction_completion` replace
    those keys and keep the others; a compaction model added to a configuration without one
    starts from the patched `completion`. Raises `pydantic.ValidationError` when the result is not
    a valid `AgentHarnessState`.
    """
    merged = {field_name: getattr(current, field_name) for field_name in type(current).model_fields}
    for field_name in patch.model_fields_set:
        merged[field_name] = getattr(patch, field_name)
    if patch.completion is not None:
        merged["completion"] = _merge_completion(current.completion, patch.completion)
    if patch.compaction_completion is not None:
        compaction_base = current.compaction_completion
        if compaction_base is None:
            # Without a compaction model, compaction runs on `completion`; an added one
            # starts from it, as `config/write` checks it against `completion`.
            compaction_base = merged["completion"]
        merged["compaction_completion"] = _merge_completion(
            compaction_base, patch.compaction_completion
        )
    return AgentHarnessState.model_validate(merged, by_name=True).model_copy(deep=True)


def _merge_completion(
    current: Mapping[str, JsonValue], patch: Mapping[str, JsonValue]
) -> dict[str, JsonValue]:
    return {**current, **patch}


def _refused_completion_keys(
    current: Mapping[str, object],
    written: Mapping[str, object],
    *,
    field: str = "completion",
    moves: bool = False,
) -> set[str]:
    """The `field` keys outside `WRITABLE_COMPLETION_KEYS` that `written` adds, removes or
    changes.

    A provider move (`moves`) may also change the provider keys (`_PROVIDER_COMPLETION_KEYS`),
    and drop the keys the new provider does not take, which belong to the old provider's
    settings only, but not add, change or drop another one. It cannot carry an output type
    (`response_format`) to a provider that sends it in another payload shape, such as from
    Mistral to Anthropic, or to or from a provider without structured outputs. Each is named as
    a dotted field, such as `completion.api_timeout`.
    """
    writable = (
        WRITABLE_COMPLETION_KEYS | _PROVIDER_COMPLETION_KEYS if moves else WRITABLE_COMPLETION_KEYS
    )
    taken = _keys_taken(written) if moves else frozenset()
    reshaped = (
        moves
        and current.get(_RESPONSE_FORMAT_KEY) is not None
        and _reshapes_output_type(current, written)
    )

    def refused(key: str) -> bool:
        if key == _RESPONSE_FORMAT_KEY and reshaped:
            return True
        if key in written:
            return key not in current or current[key] != written[key]
        return not moves or key in taken

    return {
        f"{field}.{key}"
        for key in set(current) | set(written)
        if key not in writable and refused(key)
    }


def _keys_taken(completion: Mapping[str, object]) -> frozenset[str]:
    """The keys the provider `completion` names takes; none when `completion` is not valid,
    which its own validation refuses."""
    try:
        config = parse_completion_config(completion)
    except ValueError:
        return frozenset()
    return completion_config_keys(type(config))


def _reshapes_output_type(current: Mapping[str, object], written: Mapping[str, object]) -> bool:
    """Whether the provider `written` names takes an output type in another payload shape than
    `current`'s: Mistral and OpenAI share theirs, and a provider without structured outputs has
    its own, in both directions, since a stored output type's shape is known only from the
    provider it was written for. False when either is not valid, which its own validation
    refuses."""
    try:
        old, new = (
            response_format_provider(parse_completion_config(c)) for c in (current, written)
        )
    except ValueError:
        return False
    return _payload_shape(old) != _payload_shape(new)


def _payload_shape(provider: str | None) -> str | None:
    return "chat_completions" if provider in ("mistral", "openai") else provider


def _refused_compaction_completion_fields(
    current: Mapping[str, object] | None,
    written: Mapping[str, object] | None,
    completion: Mapping[str, object],
    *,
    moves: bool = False,
) -> set[str]:
    """What a write changes in `compaction_completion` that a running Session keeps.

    The compaction calls carry the whole Session context, so they move to another provider,
    endpoint or credential only with the model: when the write moves `completion`'s provider,
    the compaction model must name the provider `completion` now names. A compaction model
    already set follows the rule of `completion`. One added mid-Session may differ from
    `completion` only in the writable keys, since a custom provider can route on any other
    key. Removing it is refused.
    """
    if current is None and written is None:
        return set()
    if written is None:
        return {"compaction_completion"}
    refused = _refused_completion_keys(
        completion if current is None else current,
        written,
        field="compaction_completion",
        # One added mid-Session follows `completion` whole, a move or not.
        moves=moves and current is not None,
    )
    if moves:
        refused |= {
            f"compaction_completion.{key}"
            for key in _PROVIDER_COMPLETION_KEYS
            if written.get(key) != completion.get(key)
        }
    return refused


__all__ = [
    "BASH_DEFAULT_TIMEOUT_SECONDS",
    "BASH_MAX_TIMEOUT",
    "BASH_MAX_TIMEOUT_SECONDS",
    "BASH_TIMEOUT",
    "MOVE_WRITABLE_CONFIG_FIELDS",
    "WRITABLE_COMPLETION_KEYS",
    "WRITABLE_CONFIG_FIELDS",
    "BashMaxTimeoutRefusedError",
    "CompactionModelFacts",
    "DeclaredBashMaxTimeout",
    "bash_timeout",
    "build_default_harness_settings",
    "config_refusal_code",
    "declared_bash_max_timeout",
    "immutable_config_message",
    "merge_config_patch",
    "moves_provider",
    "refused_config_fields",
    "refused_patch_fields",
]
