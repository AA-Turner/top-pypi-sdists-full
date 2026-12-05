"""The key of encrypted Sessions, which the customer's worker and session client hold. Experimental.

The key is a Workflows payload encryption key used in mode ``partial``: a value is sealed as an
``EncryptedValue``, whose ``data`` the Workflows codec format encrypts. Sealing and opening here use
that codec, so a value sealed by the session client opens in the worker, and a value the worker's
codec sealed opens in the client. The Agents API never holds the key.
"""

import binascii
import functools
import json
from typing import Any
from uuid import UUID

import pydantic
from pydantic import JsonValue, SecretStr

from mistralai.extra.exceptions import WorkflowPayloadEncryptionException
from mistralai.extra.workflows.encoding.config import (
    PayloadEncryptionConfig,
    PayloadEncryptionMode,
    WorkflowEncodingConfig,
)
from mistralai.extra.workflows.encoding.models import EncodedPayloadOptions
from mistralai.extra.workflows.encoding.payload_encoder import PayloadEncoder
from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.runtime.content_encryption import seal_for_codec
from mistralai.vibe.harness.session_values import EncryptedValue, UnknownValue
from mistralai.vibe_agents.sdk.app.config import ContentEncryptionSettings
from mistralai.vibe_agents.sdk.authoring.errors import SdkError, SessionDecryptionError

__all__ = [
    "SEALED_TAG",
    "ContentKey",
    "opened_callbacks_tree",
    "opened_frame",
    "parse_callback_id",
    "sealed_message",
    "sealed_params",
    "worker_content_key",
]

SEALED_TAG = harness_session.EncryptedContentBlock.model_fields["type"].default
"""The ``type`` of a sealed content block or history entry, and the ``kind`` of a sealed callback."""


class ContentKey:
    """Seals and opens the content of encrypted Sessions with the customer's key."""

    def __init__(self, key: SecretStr, previous_key: SecretStr | None = None) -> None:
        # The Workflows names: the main key seals and opens, the secondary key only opens.
        self.payload_encryption = PayloadEncryptionConfig(mode=PayloadEncryptionMode.PARTIAL)
        self.payload_encryption.main_key, self.payload_encryption.secondary_key = key, previous_key
        try:
            self._encoder = PayloadEncoder(WorkflowEncodingConfig(payload_encryption=self.payload_encryption))
        except (ValueError, WorkflowPayloadEncryptionException):
            # Never chain the cause: its text can quote the key.
            raise SdkError("The encryption key must be a hex AES key of 16, 24 or 32 bytes") from None

    async def seal(self, value: JsonValue) -> EncryptedValue:
        """``value`` sealed with the key."""

        unsealed = seal_for_codec(value).model_dump(mode="json")
        return EncryptedValue.model_validate(await self.seal_document(unsealed))

    async def open(self, value: EncryptedValue) -> JsonValue:
        """The value that ``value`` seals. Raises ``SessionDecryptionError`` when the key cannot open it."""

        opened = EncryptedValue.model_validate(await self.open_document(value.model_dump(mode="json")))
        try:
            return json.loads(opened.data)
        except json.JSONDecodeError as error:
            raise SessionDecryptionError("A sealed value does not hold JSON") from error

    async def seal_document(self, document: JsonValue) -> JsonValue:
        """``document`` with the ``data`` of each ``EncryptedValue`` in it sealed, as the worker's codec does."""

        data, _ = await self._encoder.encode_payload_content(json.dumps(document))
        return json.loads(data)

    async def open_document(self, document: JsonValue) -> JsonValue:
        """``document`` with each ``EncryptedValue`` in it opened back to its plain ``data``."""

        try:
            data = await self._encoder.decode_payload_content(
                json.dumps(document).encode(), [EncodedPayloadOptions.PARTIALLY_ENCRYPTED]
            )
        except (WorkflowPayloadEncryptionException, binascii.Error, ValueError) as error:
            raise SessionDecryptionError(
                "A sealed value of the Session does not open with this encryption key"
            ) from error
        return json.loads(data)


async def sealed_params(params: harness_session.SessionModel, key: ContentKey) -> harness_session.SessionModel:
    """``params`` with their content sealed, as an encrypted Session takes it; other params unchanged.

    Called once per call, before any retry, so every attempt sends the same sealed bytes.
    """

    match params:
        case harness_session.CallbackResultParams(result=harness_session.CallbackResult() as result):
            # The canonical id inside and outside, as the transport sends the plain one: the worker
            # refuses a sealed answer whose id differs from its plain id.
            result = result.model_copy(update={"callback_id": str(parse_callback_id(result.callback_id))})
            sealed_result = harness_session.EncryptedCallbackResult(
                callback_id=result.callback_id, encrypted=await key.seal(result.model_dump(mode="json"))
            )
            return params.model_copy(update={"result": sealed_result})
        case (
            harness_session.MessageSendParams()
            | harness_session.TurnStartParams()
            | harness_session.TurnSteerParams()
            | harness_session.InitialTurn()
        ):
            return await sealed_message(params, key)
        case harness_session.InstructionsUpsertParams(content=str() as text):
            return params.model_copy(update={"content": await key.seal(text)})
        case harness_session.TurnInterruptParams() | harness_session.SessionCancelParams():
            # The Session API has no sealed reason, and a caller's own text would go plain: send the default.
            return params.model_copy(update={"reason": type(params).model_fields["reason"].default})
    return params


def parse_callback_id(callback_id: str) -> UUID:
    """``callback_id`` as the Agents API names a callback. Raises ``SdkError`` when it is not a UUID."""

    try:
        return UUID(callback_id)
    except ValueError:
        raise SdkError(f"Remote callback id must be a UUID: {callback_id!r}") from None


async def sealed_message[MessageT: pydantic.BaseModel](message: MessageT, key: ContentKey) -> MessageT:
    """A user message, as a Session procedure or the worker's own-Session send carries it, sealed.

    Its blocks, its context messages' blocks and its output type are sealed; ids stay plain.
    """

    contexts: list[harness_session.ContextMessage] = getattr(message, "context_messages", [])
    update: dict[str, object] = {
        "context_messages": [
            context.model_copy(update={"content": await _sealed_blocks(context.content, key)}) for context in contexts
        ]
    }
    blocks: list[harness_session.ContentBlock] | None = getattr(message, "message", None)
    if blocks is not None:
        update["message"] = await _sealed_blocks(blocks, key)
    output_type = getattr(message, "output_type", None)
    if output_type is not None and not isinstance(output_type, EncryptedValue):
        update["output_type"] = await key.seal(output_type.model_dump(mode="json"))
    return message.model_copy(update=update)


async def _sealed_blocks(
    blocks: list[harness_session.ContentBlock], key: ContentKey
) -> list[harness_session.ContentBlock]:
    return [
        block
        if isinstance(block, harness_session.EncryptedContentBlock)
        else harness_session.EncryptedContentBlock(encrypted=await key.seal(block.model_dump(mode="json")))
        for block in blocks
    ]


async def opened_frame(event: dict[str, Any], key: ContentKey) -> dict[str, Any]:
    """One ``/events`` frame of an encrypted Session, with each sealed part opened to its plain form.

    Raises ``SessionDecryptionError`` when the key cannot open a part: sealed text never reads as content.
    """

    payload = event.get("payload")
    if not isinstance(payload, dict):
        return event
    payload = dict(payload)
    match payload.get("type"):
        case "history_entry_added" | "history_entry_completed" if _is_sealed(payload.get("entry"), "type"):
            sealed_entry = harness_session.EncryptedHistoryEntry.model_validate(payload["entry"])
            entry = await key.open(sealed_entry.encrypted)
            if not isinstance(entry, dict):
                raise SessionDecryptionError("A sealed history entry does not hold an entry")
            # The control plane updates these three, so the plain ones are current.
            plain = sealed_entry.model_dump(mode="json", include={"index", "generation_status", "updated_at"})
            payload["entry"] = {**_without(entry, "index", "generation_status", "updated_at"), **plain}
        case "history_entry_patched_encrypted":
            sealed_patches = harness_session.HistoryEntryPatchedEncryptedEvent.model_validate(payload)
            payload = harness_session.HistoryEntryPatchedEvent.model_validate(
                {
                    "entry_id": sealed_patches.entry_id,
                    "entry_index": sealed_patches.entry_index,
                    "patches": await key.open(sealed_patches.patches),
                }
            ).model_dump(mode="json")
        case "callback_opened" if _is_sealed(payload.get("callback"), "kind"):
            sealed_callback = harness_session.EncryptedCallback.model_validate(payload["callback"])
            payload["callback"] = await key.open(sealed_callback.encrypted)
        case "turn_started" | "turn_updated" | "turn_terminated" if isinstance(payload.get("turn"), dict):
            payload["turn"] = await _opened_termination_holder(payload["turn"], key)
        case "session_updated" if isinstance(payload.get("session"), dict):
            payload["session"] = await _opened_termination_holder(payload["session"], key)
    return {**event, "payload": payload}


async def opened_callbacks_tree(
    tree: harness_session.CallbacksTreeResponse, key: ContentKey
) -> harness_session.CallbacksTreeResponse:
    """The open callbacks of an encrypted Session tree, each sealed callback opened.

    A callback of a kind this SDK does not know is left out, as a plain Session's tree leaves it
    out. A known kind that does not read raises ``SessionDecryptionError``: left out, it would
    block its Turn unseen.
    """

    callbacks = []
    for item in tree.callbacks:
        callback = item.callback
        if isinstance(callback, harness_session.EncryptedCallback):
            if isinstance(callback.callback_kind, UnknownValue):
                continue
            try:
                callback = harness_session.SessionCallbackAdapter.validate_python(await key.open(callback.encrypted))
            except pydantic.ValidationError:
                # Without the validation error, which quotes the opened content.
                raise SessionDecryptionError(
                    f"The sealed callback {callback.id} does not hold a {callback.callback_kind} callback"
                ) from None
        callbacks.append(item.model_copy(update={"callback": callback}))
    return tree.model_copy(update={"callbacks": callbacks})


def _is_sealed(value: object, tag: str) -> bool:
    return isinstance(value, dict) and value.get(tag) == SEALED_TAG


def _without(document: dict[str, Any], *names: str) -> dict[str, Any]:
    return {name: value for name, value in document.items() if name not in names}


# The wire dumps the Session model by alias; an in-process dump by field name must open too, or the
# Turn would end with an empty output and no error.
_SEALED_OUTPUT_NAMES = ("encryptedOutput", "encrypted_output")


async def _opened_termination_holder(holder: dict[str, Any], key: ContentKey) -> dict[str, Any]:
    termination = holder.get("termination")
    if not isinstance(termination, dict):
        return holder
    for name in _SEALED_OUTPUT_NAMES:
        sealed_output = termination.get(name)
        if isinstance(sealed_output, dict):
            output = await key.open(EncryptedValue.model_validate(sealed_output))
            return {**holder, "termination": {**_without(termination, name), "output": output}}
    return holder


# Read once per process: the worker opens with the key its Workflows codec was keyed with at startup,
# and the turn path does not rebuild the cipher.
@functools.cache
def worker_content_key() -> ContentKey | None:
    """The worker's key, from ``AGENTS_SDK_ENCRYPTION_KEY`` and ``AGENTS_SDK_ENCRYPTION_PREVIOUS_KEY``, if set.

    A session client takes both keys in code, and reads neither variable.
    """

    settings = ContentEncryptionSettings()
    if settings.encryption_key is None:
        if settings.encryption_previous_key is not None:
            raise SdkError("AGENTS_SDK_ENCRYPTION_PREVIOUS_KEY needs AGENTS_SDK_ENCRYPTION_KEY")
        return None
    return ContentKey(settings.encryption_key, settings.encryption_previous_key)
