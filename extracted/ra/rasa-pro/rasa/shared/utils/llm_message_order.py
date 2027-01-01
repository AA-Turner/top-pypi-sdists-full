"""Message-order handling for LLM routes that reject a trailing assistant turn.

Anthropic-format routes (Claude, direct or hosted) and Mistral reject a request
that ends on assistant text. ``config_rejects_trailing_assistant`` decides from
an LLM client config whether a call can reach such a route, and
``fold_trailing_assistant_text`` quotes the trailing text on the preceding user
turn so the request ends on the user.

Routes are recognised by name markers in the provider, model, or deployment, so
a deployment alias that hides the underlying model (for example an Azure
deployment called ``chat`` that fronts Claude) is not detected.
"""

from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Set, Tuple

import structlog

from rasa.shared.constants import (
    DEPLOYMENT_CONFIG_KEY,
    KEY_TOOL_CALLS,
    LITELLM_PARAMS_KEY,
    MODEL_CONFIG_KEY,
    MODEL_LIST_KEY,
    PROVIDER_CONFIG_KEY,
    ROLE_ASSISTANT,
    ROLE_SYSTEM,
    ROLE_TOOL,
    ROLE_USER,
)

# Mistral rejects such a request with ``invalid_request_message_order``, direct
# or through Bedrock. Add a marker when another provider fails the same way.
_REJECTING_ROUTE_MARKERS: Tuple[str, ...] = ("anthropic", "claude", "mistral")

_KEY_ROLE = "role"
_KEY_CONTENT = "content"
_CUSTOM_LLM_PROVIDER_KEY = "custom_llm_provider"

_NO_PREDECESSOR = -1

Message = Dict[str, Any]

structlogger = structlog.get_logger()


class _RouteNames(NamedTuple):
    """The names that identify where a call can be sent."""

    provider: object
    model: object
    deployment: object


def config_rejects_trailing_assistant(config: object) -> bool:
    """Return whether *config* can send a call to a route needing a user tail.

    A router counts when any member is such a route, because one message list is
    sent whichever member is selected. A config that cannot be read, including a
    router with an unusable member, counts as no route.

    Args:
        config: The ``config`` of an LLM client, direct or router.

    Returns:
        True if the request must not end on assistant text.
    """
    if not isinstance(config, Mapping):
        return False
    model_list = config.get(MODEL_LIST_KEY)
    if isinstance(model_list, list) and model_list:
        route_names = _router_route_names(model_list)
    else:
        route_names = [
            _RouteNames(
                provider=config.get(PROVIDER_CONFIG_KEY),
                model=config.get(MODEL_CONFIG_KEY),
                deployment=config.get(DEPLOYMENT_CONFIG_KEY),
            )
        ]
    return route_names is not None and any(
        _names_rejecting_route(names) for names in route_names
    )


def fold_trailing_assistant_text(messages: List[Message]) -> List[Message]:
    """Quote trailing assistant text on the preceding user turn.

    Trailing system messages are skipped when looking for the tail, because
    Anthropic-format adapters lift them out before checking the last role.
    Assistant messages that carry tool calls stay. The input list and its
    messages are not modified; the same list is returned when nothing changes.

    A user message before the reply::

        user: Can I borrow 40,000?
              You already told the user: "That loan amount is available."

    A tool result before the reply gets a new user message after it, and a reply
    with no earlier turn becomes a single user message::

        tool: declined; resume the previous skill
        user: You already told the user: "I can't help with wire transfers."

    Args:
        messages: The LLM request messages, oldest first.

    Returns:
        Messages that do not end on assistant text.
    """
    dropped, texts, predecessor_index = _trailing_assistant_turns(messages)
    if not dropped:
        return messages
    note = _already_told_note(texts)
    if predecessor_index == _NO_PREDECESSOR:
        return _replace_first_dropped_with_note(messages, dropped, note)
    predecessor = messages[predecessor_index]
    if predecessor.get(_KEY_ROLE) not in (ROLE_USER, ROLE_TOOL):
        structlogger.debug(
            "llm_message_order.fold_trailing_assistant_text.unsupported_predecessor",
            event_info="Trailing assistant text left in place: the message before it "
            "is neither a user nor a tool message.",
            predecessor_role=str(predecessor.get(_KEY_ROLE)),
        )
        return messages
    if predecessor.get(_KEY_ROLE) == ROLE_USER and isinstance(
        predecessor.get(_KEY_CONTENT), str
    ):
        return _append_note_to_user_message(messages, dropped, predecessor_index, note)
    return _insert_note_after(messages, dropped, predecessor_index, note)


def _router_route_names(model_list: List[object]) -> Optional[List[_RouteNames]]:
    """Return the names of each router member, or None if any is unusable.

    A member is unusable when it has no ``litellm_params`` mapping or names no
    model string. ``custom_llm_provider`` wins over ``provider``.
    """
    route_names: List[_RouteNames] = []
    for entry in model_list:
        params = entry.get(LITELLM_PARAMS_KEY) if isinstance(entry, Mapping) else None
        model = params.get(MODEL_CONFIG_KEY) if isinstance(params, Mapping) else None
        if not isinstance(params, Mapping) or not isinstance(model, str):
            return None
        provider = params.get(_CUSTOM_LLM_PROVIDER_KEY)
        if not isinstance(provider, str):
            provider = params.get(PROVIDER_CONFIG_KEY)
        route_names.append(_RouteNames(provider, model, deployment=None))
    return route_names


def _names_rejecting_route(names: _RouteNames) -> bool:
    """Return whether any of the provider, model, or deployment marks a route.

    Mistral family names such as ``magistral`` do not contain ``mistral``, so a
    bare one is caught by its provider.
    """
    return any(
        isinstance(name, str)
        and any(marker in name.lower() for marker in _REJECTING_ROUTE_MARKERS)
        for name in names
    )


def _trailing_assistant_turns(
    messages: List[Message],
) -> Tuple[Set[int], List[str], int]:
    """Find the trailing plain assistant text, skipping interleaved system messages.

    Returns:
        The indices of the assistant messages, their texts oldest first, and the
        index of the last message before them (or ``_NO_PREDECESSOR``).
    """
    dropped: Set[int] = set()
    texts_newest_first: List[str] = []
    index = _skip_system_messages_backwards(messages, len(messages) - 1)
    while index >= 0 and _is_plain_assistant_text(messages[index]):
        dropped.add(index)
        texts_newest_first.append(messages[index][_KEY_CONTENT])
        index = _skip_system_messages_backwards(messages, index - 1)
    return dropped, list(reversed(texts_newest_first)), index


def _skip_system_messages_backwards(messages: List[Message], index: int) -> int:
    while index >= 0 and messages[index].get(_KEY_ROLE) == ROLE_SYSTEM:
        index -= 1
    return index


def _is_plain_assistant_text(message: Message) -> bool:
    """Return whether *message* is non-empty assistant text with no tool call."""
    content = message.get(_KEY_CONTENT)
    return (
        message.get(_KEY_ROLE) == ROLE_ASSISTANT
        and not message.get(KEY_TOOL_CALLS)
        and isinstance(content, str)
        and content != ""
    )


def _already_told_note(texts: List[str]) -> str:
    """Return the note quoting each already-sent line.

    Quotes and backslashes inside a line are escaped so the note stays one
    quoted sentence.
    """
    return "\n".join(f'You already told the user: "{_escape(text)}"' for text in texts)


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _user_message(content: str) -> Message:
    return {_KEY_ROLE: ROLE_USER, _KEY_CONTENT: content}


def _replace_first_dropped_with_note(
    messages: List[Message], dropped: Set[int], note: str
) -> List[Message]:
    folded: List[Message] = []
    note_added = False
    for index, message in enumerate(messages):
        if index not in dropped:
            folded.append(message)
        elif not note_added:
            folded.append(_user_message(note))
            note_added = True
    return folded


def _append_note_to_user_message(
    messages: List[Message], dropped: Set[int], user_index: int, note: str
) -> List[Message]:
    user_message = messages[user_index]
    content = user_message[_KEY_CONTENT]
    combined = f"{content}\n{note}" if content else note
    return [
        {**user_message, _KEY_CONTENT: combined} if index == user_index else message
        for index, message in enumerate(messages)
        if index not in dropped
    ]


def _insert_note_after(
    messages: List[Message], dropped: Set[int], predecessor_index: int, note: str
) -> List[Message]:
    folded: List[Message] = []
    for index, message in enumerate(messages):
        if index in dropped:
            continue
        folded.append(message)
        if index == predecessor_index:
            folded.append(_user_message(note))
    return folded
