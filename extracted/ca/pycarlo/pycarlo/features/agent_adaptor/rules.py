"""Which attribute keys an adaptor may pass through the ``attributes`` argument.

The contract: messages, model, token counts, tool payloads and ids go only through helper
arguments. ``attributes`` carries metadata AO doesn't interpret: keys under the source's own
namespace (``cortex.*``, ``salesforce.*``, a customer's ``acme.*``) and standard ``gen_ai.*``
keys the helpers don't own. Namespaces that AO's readers interpret are rejected, because
AO reads them ahead of, or on top of, what the helpers write. A field a platform needs from
one of them becomes a helper argument instead.
"""

from typing import Any, Dict, List, Mapping, Optional, Tuple

from pycarlo.features.agent_adaptor import constants as c
from pycarlo.features.agent_adaptor.encoding import check_utf8, encode_value
from pycarlo.features.agent_adaptor.errors import TraceOutputError

# Set by the MC Agent runtime or the SaaS stack. The runtime rejects a batch that has them.
_RUNTIME_OWNED = frozenset({"montecarlo.agent_name", "montecarlo.agent_mcon"})
_RUNTIME_OWNED_PREFIXES = ("mcd.",)

# Set by the helpers from typed arguments, so the rules can be checked.
_HELPER_OWNED = frozenset(
    {
        c.CONVERSATION_ID,
        c.OPERATION_NAME,
        c.REQUEST_MODEL,
        c.INPUT_MESSAGES,
        c.OUTPUT_MESSAGES,
        c.SYSTEM_INSTRUCTIONS,
        c.TOOL_NAME,
        c.TOOL_TYPE,
        c.TOOL_CALL_ID,
        c.TOOL_CALL_ARGUMENTS,
        c.TOOL_CALL_RESULT,
        c.DATA_SOURCE_ID,
        c.USER_ID,
        c.SOURCE_AGENT_ID,
        c.COLLECTED_TS,
        c.DURATION_BASIS,
        c.AGENT_VERSION,
        c.INPUT_TOKENS,
        c.OUTPUT_TOKENS,
        c.CACHE_READ_INPUT_TOKENS,
        c.CACHE_CREATION_INPUT_TOKENS,
        "gen_ai.agent.version",
        c.AGENT_VERSION_ALIAS,
        c.USER_ROLE,
        c.WORKFLOW,
        c.REQUEST_TYPE,
        c.TURN_USER_INPUT,
        c.TURN_REPLY,
    }
)
_HELPER_OWNED_PREFIXES = (
    "gen_ai.evaluation.",
    "montecarlo.feedback.",
    c.COST_PREFIX,
    "exception.",
)
# Namespaces AO's readers interpret for messages, models, tokens, tool payloads, span kind
# or conversation ids: instrumentation formats code agents use (OpenLLMetry, OpenInference,
# Google ADK, TruLens, the older gen_ai.prompt.N / gen_ai.completion.N), MC's own keys,
# and platform keys AO reads today (snow.*). All token counts are helper arguments.
_AO_READ_PREFIXES = (
    "llm.",
    "traceloop.",
    "openinference.",
    "gcp.vertex.",
    "ai.observability.",
    "montecarlo.",
    "snow.",
    "session.",
    "gen_ai.prompt.",
    "gen_ai.completion.",
    "gen_ai.usage.",
)
# Parents of keys the helpers write (gen_ai, gen_ai.input, user, ...). ClickHouse stores span
# attributes as nested JSON, so a bare gen_ai.input next to gen_ai.input.messages makes AO
# read the messages as empty.
_HELPER_OWNED_PARENTS = frozenset(
    ".".join(parts[:i])
    for parts in (key.split(".") for key in _HELPER_OWNED)
    for i in range(1, len(parts))
)
# Keys nested under ones the helpers write (user.id.hash, gen_ai.input.messages.count): AO's
# span attribute panel flattens the nested JSON and then drops the helper key.
_HELPER_OWNED_CHILD_PREFIXES = tuple(sorted(key + "." for key in _HELPER_OWNED))
# Request and response details belong on LLM spans only.
_LLM_ONLY_PREFIXES = ("gen_ai.request.", "gen_ai.response.")


def check_runtime_owned(key: str) -> None:
    if key in _RUNTIME_OWNED or key.startswith(_RUNTIME_OWNED_PREFIXES):
        raise TraceOutputError(f"Attribute {key} is set by the MC runtime, not the adaptor")


def check_ao_namespace(key: str) -> None:
    if key.startswith(_AO_READ_PREFIXES):
        raise TraceOutputError(
            f"Attribute {key} is in a namespace AO reads; use a helper argument or the "
            "source's own namespace"
        )


def extra_attributes(
    attributes: Optional[Mapping[str, Any]], *, is_llm: bool = False
) -> Dict[str, Any]:
    """Validate pass-through attributes and return a copy without ``None`` values."""
    result: Dict[str, Any] = {}
    for key, value in _items(attributes):
        check_runtime_owned(key)
        if key in _HELPER_OWNED or key.startswith(_HELPER_OWNED_PREFIXES):
            raise TraceOutputError(f"Attribute {key} is set by the helpers; use the argument")
        check_ao_namespace(key)
        if key in _HELPER_OWNED_PARENTS:
            raise TraceOutputError(f"Attribute {key} is a parent of keys the helpers write")
        if key.startswith(_HELPER_OWNED_CHILD_PREFIXES):
            raise TraceOutputError(f"Attribute {key} is nested under a key the helpers write")
        if not is_llm and key.startswith(_LLM_ONLY_PREFIXES):
            raise TraceOutputError(f"Attribute {key} is allowed on LLM spans only")
        if value is None:
            continue
        encode_value(value, key)  # fail on the call that added it, not at build()
        result[key] = _frozen(value)
    return result


def resource_attributes(attributes: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in _items(attributes):
        check_runtime_owned(key)
        check_ao_namespace(key)
        if value is None:
            continue
        encode_value(value, key)
        result[key] = _frozen(value)
    return result


def _items(attributes: Optional[Mapping[str, Any]]) -> List[Tuple[str, Any]]:
    if attributes is None:
        return []
    if not isinstance(attributes, Mapping):
        raise TraceOutputError("attributes must be a mapping")
    items = list(attributes.items())
    for key, _ in items:
        if not isinstance(key, str) or not key:
            raise TraceOutputError("Attribute keys must be non-empty strings")
        check_utf8(key, "Attribute keys")
    return items


def _frozen(value: Any) -> Any:
    # A list the caller changes later must not change the span, or skip the check above.
    return tuple(value) if isinstance(value, list) else value
