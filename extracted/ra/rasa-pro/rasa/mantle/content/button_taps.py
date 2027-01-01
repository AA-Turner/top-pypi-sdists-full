"""Button-title text for prompts and the packaged skip notice.

These helpers only read a user line and channel metadata. The inbound tap
that writes memory stays in ``orchestration/inbound/set_memory_button``.
"""

from __future__ import annotations

from typing import Any, Mapping

from rasa.mantle.content.static_buttons import (
    ConfirmationPayloadKind,
    classify_confirmation_payload,
    is_set_memory_payload,
)

# Packaged in the ``builtin_button_skipped`` skill's ``responses.yml``;
# builders reword it there.
UTTER_SET_MEMORY_BUTTON_SKIPPED = "utter_set_memory_button_skipped"
# Channel metadata key and matching placeholder in the packaged skip notice.
BUTTON_TITLE_METADATA_KEY = "button_title"
BUTTON_TITLE_PLACEHOLDER = f"{{{BUTTON_TITLE_METADATA_KEY}}}"


def prompt_text_for_user_utterance(
    text: str, metadata: Mapping[str, Any]
) -> str | None:
    """Return prompt text for a user line, hiding reserved button payloads.

    Plain text is unchanged. A ``set:`` line becomes the sanitized button
    title, or ``None`` when the channel sent no title. A reserved confirmation
    payload (``set:memory.system.confirmation=``) is omitted: the payload is
    the decision, and the button title must not stand in for it.
    ``Set:memory.system.confirmation=true`` does not use the prefix, so it
    stays as typed.
    """
    if (
        classify_confirmation_payload(text)
        is not ConfirmationPayloadKind.NOT_CONFIRMATION
    ):
        return None
    return prompt_text_for_set_memory_utterance(text, metadata)


def prompt_text_for_set_memory_utterance(
    text: str, metadata: Mapping[str, Any]
) -> str | None:
    """Return prompt text for a user line, hiding a raw ``set:`` payload.

    Plain text is unchanged. A ``set:`` line becomes the sanitized button
    title, or ``None`` when the channel sent no title so the payload is omitted.
    """
    if not is_set_memory_payload(text):
        return text
    return button_title_from_metadata(metadata)


def button_title_from_metadata(metadata: Mapping[str, Any]) -> str | None:
    """Return the button title from channel metadata when the channel supplies it.

    Curly braces are stripped so a client-supplied title cannot inject
    ``{memory…}`` or bare ``{entry}`` tokens into a later
    :func:`~rasa.mantle.orchestration.memory_utils.substitute_memory_placeholders`
    pass (for example a REST body with
    ``metadata.button_title: "{memory.order.credit_card}"``).
    """
    raw_title = metadata.get(BUTTON_TITLE_METADATA_KEY)
    if not isinstance(raw_title, str):
        return None
    sanitized = raw_title.replace("{", "").replace("}", "").strip()
    return sanitized or None


def fill_set_memory_button_skip_notice(
    template: str, metadata: Mapping[str, Any]
) -> str:
    """Insert ``button_title`` into the skip-button notice template.

    Call this **after** memory placeholder substitution, which leaves a bare
    ``{button_title}`` alone. The title is then inserted last and is never
    scanned again, so it cannot name a memory entry.

    Channels that forward ``button_title`` get
    ``That selection 'Gold' is no longer available or an invalid value…``.
    When the title is missing, the quoted ``{button_title}`` token is removed
    so the line stays grammatical. The inserted title is untrusted channel
    input; the packaged skip utterance does not rephrase, so the title is not
    sent to an LLM. Callers must still keep the raw ``set:`` payload out of any
    prompt that does run.
    """
    title = button_title_from_metadata(metadata)
    if title is not None:
        return template.replace(BUTTON_TITLE_PLACEHOLDER, title)
    return (
        template.replace(f" '{BUTTON_TITLE_PLACEHOLDER}'", "")
        .replace(f"'{BUTTON_TITLE_PLACEHOLDER}'", "")
        .replace(BUTTON_TITLE_PLACEHOLDER, "")
    )


def fill_button_title_in_custom(
    custom: Mapping[str, Any] | None,
    metadata: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Insert ``button_title`` into string values of a skip-notice ``custom`` object.

    Call this after memory substitution, matching
    :func:`fill_set_memory_button_skip_notice`. Builds a new tree. Object keys
    and non-string values are left unchanged. Returns ``None`` when *custom*
    is ``None``.
    """
    if custom is None:
        return None
    filled = _fill_button_title_value(custom, metadata)
    if not isinstance(filled, dict):
        return None
    return filled


def _fill_button_title_value(value: object, metadata: Mapping[str, Any]) -> object:
    if isinstance(value, str):
        return fill_set_memory_button_skip_notice(value, metadata)
    if isinstance(value, Mapping):
        return {
            key: _fill_button_title_value(item, metadata) for key, item in value.items()
        }
    if isinstance(value, list):
        return [_fill_button_title_value(item, metadata) for item in value]
    return value
