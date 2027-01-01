"""Trailing assistant text handling for routes that reject it.

Anthropic-format routes and Mistral reject a request that ends on assistant
text. This module quotes that text on the preceding user turn so the request
ends on the user. ``message_order_routes`` decides which routes need it.
"""

from __future__ import annotations

from typing import List, cast

from rasa.mantle.prompts.messages import (
    KEY_CONTENT,
    KEY_ROLE,
    KEY_TOOL_CALLS,
    LlmMessage,
    llm_message,
)
from rasa.shared.constants import (
    ROLE_ASSISTANT,
    ROLE_SYSTEM,
    ROLE_TOOL,
    ROLE_USER,
)


def fold_trailing_assistant_text(messages: List[LlmMessage]) -> List[LlmMessage]:
    """Quote trailing assistant text on the preceding user turn.

    Anthropic-format routes and Mistral reject a request that ends on the
    assistant. The tool result string is not
    edited. Assistant messages that carry tool calls stay. The input list is
    not modified.

    A user message before the reply::

        user: Can I borrow 40,000?
              You already told the user: "That loan amount is available."

    A tool result before the reply::

        tool: declined; resume the previous skill
        user: You already told the user: "I can't help with wire transfers."

    A user message whose content is not a string keeps that payload. The note
    is the next user message.

    A reply with no earlier user or tool turn, such as a greeting on the turn
    that started the session::

        user: You already told the user: "Hello."
    """
    drop: set[int] = set()
    texts_newest_first: List[str] = []
    index = len(messages) - 1
    while index >= 0 and messages[index].get(KEY_ROLE) == ROLE_SYSTEM:
        index -= 1
    while index >= 0 and _is_plain_assistant_text(messages[index]):
        drop.add(index)
        texts_newest_first.append(str(messages[index].get(KEY_CONTENT)))
        index -= 1
        while index >= 0 and messages[index].get(KEY_ROLE) == ROLE_SYSTEM:
            index -= 1
    if not drop:
        return messages
    note = _already_told_note(list(reversed(texts_newest_first)))
    if index < 0:
        folded: List[LlmMessage] = []
        inserted = False
        for message_index, message in enumerate(messages):
            if message_index in drop:
                if not inserted:
                    folded.append(llm_message(ROLE_USER, note))
                    inserted = True
                continue
            folded.append(message)
        return folded
    predecessor = messages[index]
    role = predecessor.get(KEY_ROLE)
    if role not in (ROLE_USER, ROLE_TOOL):
        return messages
    predecessor_index = index
    content = predecessor.get(KEY_CONTENT)
    if role == ROLE_USER and isinstance(content, str):
        combined = f"{content}\n{note}" if content else note
        # Unpacking a TypedDict widens to dict.
        replacement = cast(LlmMessage, {**predecessor, KEY_CONTENT: combined})
        return [
            replacement if message_index == predecessor_index else message
            for message_index, message in enumerate(messages)
            if message_index not in drop
        ]
    with_note: List[LlmMessage] = []
    for message_index, message in enumerate(messages):
        if message_index in drop:
            continue
        with_note.append(message)
        if message_index == predecessor_index:
            with_note.append(llm_message(ROLE_USER, note))
    return with_note


def _is_plain_assistant_text(message: LlmMessage) -> bool:
    """Return whether *message* is assistant text with no tool call."""
    if message.get(KEY_ROLE) != ROLE_ASSISTANT:
        return False
    if message.get(KEY_TOOL_CALLS):
        return False
    content = message.get(KEY_CONTENT)
    return isinstance(content, str) and content != ""


def _already_told_note(texts: List[str]) -> str:
    """Return the user-turn note quoting each already-sent line.

    Quotes and backslashes inside a line are escaped so the note stays one
    quoted sentence.
    """
    lines = []
    for text in texts:
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'You already told the user: "{escaped}"')
    return "\n".join(lines)
