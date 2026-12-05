"""How the worker runs encrypted Sessions. Experimental.

A Session runs in the form its start input carries: ``content_encrypted`` decides, never the key.
A worker with ``AGENTS_SDK_ENCRYPTION_KEY`` runs only encrypted Sessions: the plain form of each
activity that carries content refuses to run. A worker without the key refuses an encrypted Session
at start, before any content moves. Workflow code reads the key only to refuse or open an encrypted
start; a plain Session takes the same path with or without it. Activities are not replayed, so a plain
history still replays on a worker with the key. A plain Session still running
when the key is added fails at its next activity. Removing the key stops the encrypted Sessions,
which cannot open without it.
The worker's Workflows codec seals ``EncryptedValue`` data with the same key in mode
``partial``. A value that a client or a parent worker sealed reaches the Workflow as ciphertext, so
it is opened here with the key. A value that this Workflow's previous run carried across
continue-as-new went through the codec, so it is already plain.
"""

from pydantic import JsonValue, ValidationError

from mistralai.vibe.harness.agent_messages import AgentMessageInput, AgentResultInput, EncryptedAgentInput
from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.runtime.agents.control_plane import (
    SendAgentMessageRequest,
    SendAgentResultRequest,
    SendAgentTaskRequest,
)
from mistralai.vibe.harness.runtime.agents.models import EncryptedStartSessionRequest, StartSessionRequest
from mistralai.vibe.harness.runtime.content_encryption import open_from_codec, seal_for_codec, sealed_child_start
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import (
    open_compact_from_codec,
    refuse_plain_activity_payloads,
    seal_compact_for_codec,
)
from mistralai.vibe.harness.runtime.session.commands import AgentMessageCommand
from mistralai.vibe.harness.session_values import EncryptedValue
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import continuation
from mistralai.vibe_agents.sdk.app.worker.start_input import StartInputRefusal, read_child_session, read_child_start
from mistralai.vibe_agents.sdk.authoring.errors import SdkError, SessionDecryptionError
from mistralai.vibe_agents.sdk.authoring.experimental import warn_experimental
from mistralai.vibe_agents.sdk.content_encryption import SEALED_TAG, ContentKey, worker_content_key
from mistralai.vibe_agents.session_workflow.inputs import WorkflowUserMessage
from mistralai.workflows.core.config.config import PayloadEncryptionConfig as WorkflowsPayloadEncryptionConfig
from mistralai.workflows.core.config.config import config as workflow_config

_CONTINUE_AS_NEW_KEY = "continue_as_new"


async def open_start_input(params: wire.SessionWorkflowStartInput) -> wire.SessionWorkflowStartInput:
    """``params`` with its sealed values opened, or ``StartInputRefusal`` when this worker cannot run it."""

    key = worker_content_key()
    if key is None:
        if params.content_encrypted:
            raise StartInputRefusal(
                "This worker has no encryption key, so it does not run encrypted Sessions",
                code=wire.SessionStartFailureCode.START_INPUT_INVALID,
            )
        return params
    if not params.content_encrypted:
        return params
    if params.session_protocol != "session_v1":
        # Only the Session v1 publisher seals; another protocol would send the opened content back in clear.
        raise StartInputRefusal(
            "An encrypted Session runs only the Session v1 protocol",
            code=wire.SessionStartFailureCode.START_INPUT_INVALID,
        )
    carried = continuation.is_genuine_continuation()

    async def open_value(value: EncryptedValue) -> JsonValue:
        if carried:
            return open_from_codec(value)
        try:
            return await key.open(value)
        except SessionDecryptionError:
            raise StartInputRefusal(
                "A sealed value of the start does not open with this worker's encryption key",
                code=wire.SessionStartFailureCode.START_INPUT_INVALID,
            ) from None

    update: dict[str, object] = {
        "encrypted_session_inputs": None,
        "encrypted_additional_instructions": None,
        "encrypted_continuation_state": None,
    }
    if params.encrypted_continuation_state is not None:
        update["continuation_state"] = open_compact_from_codec(params.encrypted_continuation_state)
    if params.encrypted_session_inputs is not None:
        update["session_inputs"] = await open_value(params.encrypted_session_inputs)
    if params.encrypted_additional_instructions is not None:
        instructions = await open_value(params.encrypted_additional_instructions)
        agent = params.agent or wire.SessionAgentCustomization()
        update["agent"] = agent.model_copy(update={"additional_instructions": instructions})
    if params.child_session is not None and "encrypted" in params.child_session:
        try:
            # A continuation's child start reads as saved state, as a plain Session's does.
            sealed = read_child_start(EncryptedStartSessionRequest, params.child_session)
            child = read_child_session(await open_value(sealed.encrypted))
        except ValidationError:
            # Without the validation error, which quotes the opened child task.
            raise StartInputRefusal(
                "The sealed child start does not hold a child Session start",
                code=wire.SessionStartFailureCode.START_INPUT_INVALID,
            ) from None
        # The control plane sets the child Turn limit from the tree's policy, in plain text.
        child = child.model_copy(update={"concurrent_child_turn_limit": sealed.concurrent_child_turn_limit})
        update["child_session"] = child.model_dump(mode="json")
    if params.initial_turn is not None:
        try:
            update["initial_turn"] = await open_user_message(params.initial_turn, encrypted=True)
        except (SessionDecryptionError, ValueError):
            raise StartInputRefusal(
                "The first message does not open with this worker's encryption key",
                code=wire.SessionStartFailureCode.START_INPUT_INVALID,
            ) from None
    if carried and isinstance(params.app_context, dict):
        app_context = dict(params.app_context)
        carried_state = app_context.get(_CONTINUE_AS_NEW_KEY)
        if isinstance(carried_state, dict) and "encrypted" in carried_state:
            app_context[_CONTINUE_AS_NEW_KEY] = open_compact_from_codec(
                EncryptedValue.model_validate(carried_state["encrypted"])
            )
            update["app_context"] = app_context
    return params.model_copy(update=update)


def sealed_continue_as_new_input(params: wire.SessionWorkflowStartInput) -> wire.SessionWorkflowStartInput:
    """The continue-as-new input of an encrypted Session, with its content sealed for the codec.

    The next run opens it with ``open_start_input``.
    """

    update: dict[str, object] = {"session_inputs": None}
    if params.continuation_state is not None:
        update["encrypted_continuation_state"] = seal_compact_for_codec(params.continuation_state)
        update["continuation_state"] = None
    if params.session_inputs:
        update["encrypted_session_inputs"] = seal_for_codec(params.session_inputs)
    if params.agent is not None and params.agent.additional_instructions:
        update["agent"] = params.agent.model_copy(update={"additional_instructions": ""})
        update["encrypted_additional_instructions"] = seal_for_codec(params.agent.additional_instructions)
    if params.child_session is not None:
        child = StartSessionRequest.model_validate(params.child_session)
        update["child_session"] = sealed_child_start(child).model_dump(mode="json")
    if isinstance(params.app_context, dict) and _CONTINUE_AS_NEW_KEY in params.app_context:
        app_context = dict(params.app_context)
        app_context[_CONTINUE_AS_NEW_KEY] = {
            "encrypted": seal_compact_for_codec(app_context[_CONTINUE_AS_NEW_KEY]).model_dump(mode="json")
        }
        update["app_context"] = app_context
    return params.model_copy(update=update)


async def open_user_message[MessageT: WorkflowUserMessage](message: MessageT, *, encrypted: bool) -> MessageT:
    """``message`` with the blocks, context messages and output type a client sealed opened.

    A message with nothing sealed comes back as it is. In a plain Session, or without the key, sealed
    parts stay sealed and the Turn refuses them, as a plain worker does.
    """

    key = _session_key(encrypted)
    output_type = getattr(message, "output_type", None)
    if key is None or not (_has_sealed_blocks(message) or isinstance(output_type, EncryptedValue)):
        return message
    update: dict[str, object] = {
        "message": None if message.message is None else [await _open_block(block, key) for block in message.message],
        "context_messages": [
            {**context, "content": [await _open_block(block, key) for block in _blocks(context.get("content"))]}
            if isinstance(context.get("content"), list)
            else context
            for context in message.context_messages
        ],
    }
    if isinstance(output_type, EncryptedValue):
        # model_copy does not validate, and later code reads the model, not its JSON.
        update["output_type"] = harness_session.OutputType.model_validate(await key.open(output_type))
    return message.model_copy(update=update)


async def open_sealed_text(value: str | EncryptedValue, *, encrypted: bool) -> str:
    """The text a client sealed, such as instructions; a plain text as it is."""

    if not isinstance(value, EncryptedValue):
        return value
    key = _session_key(encrypted)
    if key is None:
        raise ValueError(_NO_SESSION_KEY)
    opened = await key.open(value)
    if not isinstance(opened, str):
        raise ValueError("A sealed text does not hold a string")
    return opened


_NO_SESSION_KEY = "A sealed value reaches only an encrypted Session on a worker with the encryption key"


def _session_key(encrypted: bool) -> ContentKey | None:
    """The worker's key in an encrypted Session; None in a plain one, which opens nothing sealed.

    Otherwise a sealed value copied from an encrypted Session into a plain one would run there in clear.
    It covers what the worker opens with its key, not a value the Workflows codec decrypted.
    """

    if not encrypted:
        return None
    return worker_content_key()


def _has_sealed_blocks(message: WorkflowUserMessage) -> bool:
    blocks = [*(message.message or [])]
    for context in message.context_messages:
        blocks.extend(_blocks(context.get("content")))
    return any(block.get("type") == SEALED_TAG for block in blocks)


def _blocks(content: JsonValue) -> list[dict[str, JsonValue]]:
    if not isinstance(content, list):
        return []
    return [block for block in content if isinstance(block, dict)]


async def _open_block(block: dict[str, JsonValue], key: ContentKey) -> dict[str, JsonValue]:
    if block.get("type") != SEALED_TAG:
        return block
    opened = await key.open(EncryptedValue.model_validate(block.get("encrypted")))
    if not isinstance(opened, dict):
        raise ValueError("A sealed content block does not hold a block")
    return opened


async def open_callback_result(
    result: harness_session.CallbackResult | harness_session.EncryptedCallbackResult, *, encrypted: bool
) -> harness_session.CallbackResult:
    """The answer a client sealed, opened; a plain answer as it is."""

    if not isinstance(result, harness_session.EncryptedCallbackResult):
        return result
    key = _session_key(encrypted)
    if key is None:
        raise ValueError(_NO_SESSION_KEY)
    opened = harness_session.CallbackResult.model_validate(await key.open(result.encrypted))
    if opened.callback_id != result.callback_id:
        raise ValueError("A sealed answer names another callback than its plain id")
    return opened


async def open_agent_command(command: AgentMessageCommand, *, encrypted: bool) -> AgentMessageCommand:
    """``command`` with the request another agent's worker sealed opened into the plain input.

    The ids and the routing stay those the control plane resolved; the sealed request gives the
    text, the result and the trace parent.
    """

    sealed = command.message
    if not isinstance(sealed, EncryptedAgentInput):
        return command
    key = _session_key(encrypted)
    if key is None:
        raise ValueError(_NO_SESSION_KEY)
    opened = await key.open(sealed.encrypted)
    identity = {"message_id": sealed.message_id, "source": sealed.source, "recipient": sealed.recipient}
    if sealed.input_kind == "result":
        result = SendAgentResultRequest.model_validate(opened)
        plain: AgentMessageInput | AgentResultInput = AgentResultInput(
            **identity, source_turn_id=result.source_turn_id, termination=result.termination
        )
        return command.model_copy(update={"message": plain})
    request_type = SendAgentTaskRequest if sealed.input_kind == "task" else SendAgentMessageRequest
    request = request_type.model_validate(opened)
    plain = AgentMessageInput(**identity, kind=sealed.input_kind, text=request.message)
    return command.model_copy(update={"message": plain, "genai_trace_parent": request.genai_trace_parent})


def use_worker_payload_encryption() -> None:
    """Key the Workflows payload codec with this worker's key of encrypted Sessions, in mode ``partial``.

    Every activity that carries content then refuses its plain form, so the worker runs only
    encrypted Sessions. Set on the global Workflows config, as the payload compression default is,
    before the worker starts. Raises ``SdkError`` when another Workflows encryption setting is set:
    the codec must seal with the key the worker opens with, mode ``full`` would hide what the Agents
    API must read, and replacing the setting would stop the Sessions it encrypted from decoding.
    """

    key = worker_content_key()
    if key is None:
        return
    warn_experimental("AGENTS_SDK_ENCRYPTION_KEY", stacklevel=2)
    worker = workflow_config.worker
    wanted = WorkflowsPayloadEncryptionConfig.model_validate(key.payload_encryption.model_dump())
    if worker.temporal_payload_encryption not in (None, wanted):
        raise SdkError(
            "AGENTS_SDK_ENCRYPTION_KEY sets the Workflows payload encryption, which is already set: unset one of them"
        )
    worker.temporal_payload_encryption = wanted
    refuse_plain_activity_payloads()
    common = workflow_config.common
    if common.otel_logs_endpoint is None:
        # The default log ingest is Mistral's, and a log record can quote Session content. An operator
        # who points the export at their own collector keeps it.
        common.mistral_workflows_otel_logs_export = False
