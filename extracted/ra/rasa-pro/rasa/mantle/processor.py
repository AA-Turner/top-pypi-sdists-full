"""Mantle message processor.

Houses the engine-version-specific behaviour for Mantle, kept separate from the
base :class:`rasa.core.processor.MessageProcessor` (CALM v1 / NLU) so that neither
path carries the other's branches. Instances are created by
:func:`rasa.core.processor.create_message_processor`, which selects this subtype
when a model's engine version is Mantle.
"""

import os
import time
from collections.abc import Awaitable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple, Union

import structlog

import rasa.core.actions.action
from rasa.agents.core.cancellation import OperationCancelled
from rasa.api.brokers.v1.http import HttpEventBroker
from rasa.api.channels._collector import CollectingOutputChannelMarker
from rasa.api.channels._tracker_store_outage import record_tracker_store_outage
from rasa.api.tracker._exceptions import MissingMandatoryEventPropertiesError
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import observe
from rasa.core import turn_latency
from rasa.core._tracker_store_outage import (
    log_outage_turn_failed,
    log_unsolicited_turn_dropped,
    tracker_store_outage_in,
)
from rasa.core.actions.action_hangup import request_agent_hangup
from rasa.core.channels.channel import (
    OutputChannel,
    UserMessage,
    complete_channel_turn,
)
from rasa.core.channels.constants import (
    USER_CONVERSATION_SESSION_END,
    USER_CONVERSATION_SESSION_START,
)
from rasa.core.nlg import NaturalLanguageGenerator
from rasa.core.policies.policy import PolicyPrediction
from rasa.core.processor import BaseMessageProcessor
from rasa.core.voice.dtmf import ActiveDTMFCollect
from rasa.core.voice.event_composition.composer import get_current_turn_input_queue
from rasa.core.voice.event_composition.events import (
    CompositeEvent,
    SessionEndedInteractionEvent,
    SilenceTimeoutInteractionEvent,
    UserTranscript,
)
from rasa.core.voice.interruptions import InterruptionConfig
from rasa.exceptions import TrackerStoreUnavailable
from rasa.mantle.agent_archive.bootstrap import (
    AgentBootstrap,
    resolve_static_data_from_archive,
)
from rasa.mantle.builtin_skills import (
    UTTER_OUTSIDE_TURN_ERROR,
    ErrorHandledBy,
    InternalErrorReason,
)
from rasa.mantle.hooks.constants import (
    UTTER_CONVERSATION_RESTARTED,
    UTTER_INCOMING_MESSAGE_REJECTED,
)
from rasa.mantle.hooks.outgoing_message import (
    OutgoingDelivery,
    OutgoingRejectionFallback,
    outgoing_delivery,
)
from rasa.mantle.llm.client import resolve_llm_model_name
from rasa.mantle.memory.coercion import unconverted_type_mismatch
from rasa.mantle.memory.field import DiscoveredFact, MemoryField
from rasa.mantle.memory.manager import SESSION_START_METADATA_ENTRY
from rasa.mantle.memory.session_init import apply_session_initial_values
from rasa.mantle.orchestration.hooks import (
    apply_incoming_message_hooks,
    mark_logged_user_utterance_discarded,
    resolve_outgoing_rejection_fallback,
)
from rasa.mantle.orchestration.turn_loop.internal_error import (
    TURN_ERROR_DEFAULT_TEXT,
    usable_turn_error_text,
)
from rasa.mantle.skills.availability import PROJECT_KEY_PREFIX
from rasa.mantle.skills.stack_frame_helpers import find_collect_step_being_answered
from rasa.mantle.skills.steps import CollectStep
from rasa.mantle.state.turn import incoming_turn_from_user_message
from rasa.mantle.turn_context import MessageTurnContext
from rasa.mantle.turn_context.segmenter.loader import load_sentence_segmenter
from rasa.mantle.turn_context.sentence_channel import SentenceSegmenter
from rasa.plugin import plugin_manager
from rasa.privacy.mantle_anonymization import (
    MantlePrivacySettings,
    build_mantle_privacy_settings,
    pii_field_anonymization_rules,
)
from rasa.shared.constants import DEFAULT_SENDER_ID
from rasa.shared.core.constants import SESSION_START_METADATA_KEYS
from rasa.shared.core.domain import SessionConfig
from rasa.shared.core.events import (
    Event,
    InternalErrorHandled,
    MemorySet,
    ReminderScheduled,
    SessionEnded,
    SessionStarted,
    UserInputSuppressed,
    UserSilenceTimeout,
)
from rasa.shared.core.trackers import DialogueStateTracker, EventVerbosity
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION
from rasa.shared.exceptions import InvalidConfigException, RasaException
from rasa.shared.nlu.constants import (
    COMMANDS,
    ENTITIES,
    INTENT,
    INTENT_NAME_KEY,
    PREDICTED_CONFIDENCE_KEY,
    TEXT,
)
from rasa.shared.utils.tiktoken_utils import resolve_tiktoken_encode
from rasa.tracing import turn as turn_tracing
from rasa.tracing import voice as voice_tracing
from rasa.tracing.genai.spans import (
    current_turn_span,
    record_turn_latency,
)
from rasa.tracing.turn import bind_turn_input_anchor
from rasa.tracing.voice.shared.context import turn_input_anchor_from_event
from rasa.utils.log_utils import conversation_log_context

if TYPE_CHECKING:
    from rasa.agents.core.cancellation import CancellationToken
    from rasa.core.available_agents import AvailableAgents
    from rasa.mantle.orchestration.skill_executor import SkillExecutor
    from rasa.mantle.orchestration.turn_result import ResolvedUtterance, TurnResult
    from rasa.mantle.state.session_continuation import SessionRefusal
    from rasa.mantle.state.tracker_handle import TrackerHandle
    from rasa.mantle.state.turn import IncomingTurn
    from rasa.mantle.tools.mcp_runtime import MCPRuntime
    from rasa.shared.core.flows import FlowsList

structlogger = structlog.get_logger()


class SessionStartFailedError(RasaException):
    """Raised when starting a session fails, with the original error as the cause.

    Lets ``handle_message`` tell a session-start failure apart from any other
    tracker failure, without matching on the message of the original error.
    """


_REASONS_WITH_TRACKER_IN_DOUBT = frozenset(
    {
        InternalErrorReason.SESSION_START_FAILED.value,
        InternalErrorReason.TRACKER_FAILED.value,
    }
)
"""Reasons whose tracker may be half written, so the reply never touches it."""


class MantleMessageProcessor(BaseMessageProcessor):
    """Message processor for Mantle agents.

    Overrides only the points where Mantle diverges from the v1 / NLU engine:
    construction-time static-data resolution, message parsing (a minimal stub),
    the dialogue-engine turn (the orchestrator loop) and the command processor
    (a no-op). The remaining v1-only engine methods are not yet implemented for
    Mantle and raise ``NotImplementedError``. Everything else is inherited from
    :class:`BaseMessageProcessor`.
    """

    def _init_engine_specific_state(self) -> None:
        """Resolve the Mantle static bootstrap from the agent build."""
        # `model_filename` is the archive basename, so reconstruct the full path
        # when `model_path` points at a directory rather than the archive itself.
        archive = (
            self.model_path
            if os.path.isfile(self.model_path)
            else self.model_path / self.model_filename
        )
        # ``resolve_static_data_from_archive`` returns a ``AgentBootstrap`` and raises
        # for non-Mantle models, so no narrowing/assert is needed here.
        self.mantle_static_data: AgentBootstrap = resolve_static_data_from_archive(
            archive,
            self.engine_version,
            project_root=Path.cwd(),
        )
        resolve_tiktoken_encode(resolve_llm_model_name(self.mantle_static_data.llm))
        # Only sentence mode needs it; an agent that never uses it must not fail
        # at startup on a missing segmenter package.
        self.sentence_segmenter: Optional[SentenceSegmenter] = (
            load_sentence_segmenter(self.mantle_static_data.agent.language)
            if outgoing_delivery(self.mantle_static_data.hooks)
            is OutgoingDelivery.BY_SENTENCE
            else None
        )
        self.mcp_runtime: Optional["MCPRuntime"] = None
        # Mantle is always a CALM assistant; ``is_calm_assistant`` is declared on
        # the ``MessageProcessor`` ABC and set per engine (v1 computes it from the
        # graph, v2 sets it here).
        self.is_calm_assistant = True

    def _prepare_privacy(self) -> None:
        """Build and validate the agent's privacy settings without applying them.

        The shared privacy manager keeps serving the current model until this
        processor is installed (see :meth:`install_privacy`).

        Raises:
            InvalidConfigException: If events are anonymized live, with
                ``stream_pii: false``, but the model marks no field as PII,
                so the model is refused before it serves a turn.
        """
        self._privacy_settings: Optional[MantlePrivacySettings] = (
            build_mantle_privacy_settings(self.mantle_static_data, self.domain)
            if self.privacy_manager is not None
            else None
        )
        if (
            self.privacy_manager is not None
            and self.privacy_manager.live_anonymization
            and not pii_field_anonymization_rules(self.mantle_static_data)
        ):
            raise InvalidConfigException(
                "The event broker has `stream_pii: false`, but this model marks "
                "no memory field with `pii: true`, so every event, including "
                "message text, would be sent as it is. Mark the fields that "
                "hold PII with `pii: true`, or set `stream_pii: true`. Only "
                "marked fields are anonymized; PII typed into messages that is "
                "not stored in one of them is sent as it is."
            )

    def install_privacy(self) -> None:
        """Apply the prepared privacy settings to the shared privacy manager.

        Also warns when this model's PII fields are sent to Studio unanonymized.
        """
        self._warn_if_pii_fields_are_sent_unanonymized()
        if self.privacy_manager is None or self._privacy_settings is None:
            return None
        self.privacy_manager.apply_mantle_privacy_settings(
            self._privacy_settings, self.domain
        )
        return None

    def _warn_if_pii_fields_are_sent_unanonymized(self) -> None:
        """Warn when the HTTP broker sends this model's PII fields unanonymized.

        Runs for each model that starts serving, since each model can mark
        different fields. Gives the number of fields, never their values.
        """
        event_broker = self.tracker_store.event_broker
        if (
            not isinstance(event_broker, HttpEventBroker)
            or not event_broker.publishes_pii()
        ):
            return None
        pii_field_count = len(pii_field_anonymization_rules(self.mantle_static_data))
        if not pii_field_count:
            return None
        structlogger.warning(
            "mantle.privacy.pii_fields_sent_unanonymized",
            event_info=(
                "The event broker has `stream_pii: true`, so the values of "
                "memory fields marked `pii: true` are sent to Rasa Studio "
                "unanonymized. Set `stream_pii: false` on the event broker in "
                "integrations.yml to send them anonymized."
            ),
            pii_field_count=pii_field_count,
        )
        return None

    def voice_silence_timeout(self) -> Optional[float]:
        """Return ``voice.silence_timeout`` from agent.yml, or ``None`` if unset."""
        return self.mantle_static_data.agent.voice.configured_silence_timeout

    def voice_interruptions(self) -> Optional[InterruptionConfig]:
        """Return ``voice.interruptions`` from agent.yml."""
        return self.mantle_static_data.agent.voice.interruptions

    @property
    def recovers_from_outside_turn_failures(self) -> bool:
        """Mantle answers every failed turn itself, a store outage included.

        :meth:`recover_from_outside_turn_failure` is the only code that
        answers the user, and it records a tracker store outage on the output
        channel. The agent-level outage answer is for engines without it.
        """
        return True

    @observe(
        name="rasa.message_processing",
        as_type="agent",
        capture_input=False,
        capture_output=False,
    )
    async def handle_message(
        self,
        message: UserMessage,
        *,
        tracker: Optional[DialogueStateTracker] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """Handle a message after applying Mantle's incoming-text hooks.

        A message whose text is exactly ``/session_end`` ends the session on
        any channel, with no engine turn and no model call.

        Rejected and fail-closed user text is still logged as discarded and
        answered with the hook response, unless the loaded session cannot be
        continued. That text never reaches the orchestrator as a user-message
        turn. If this payload opened a session, the user utterance is stamped
        discarded, ``builtin_session_start`` runs so its memory writes apply,
        then the hook reply is resolved and sent.

        ``tracker`` is the conversation's tracker when the caller already loaded
        it under the conversation lock; the turn then does not read it again.
        """
        from rasa.mantle.state.session_continuation import refusal_for_tracker
        from rasa.tracing.engine_token_usage import bind_engine_token_session

        with (
            conversation_log_context(message.sender_id),
            bind_engine_token_session(message.sender_id),
            self._langfuse_turn_attributes(message),
        ):
            if message.text == USER_CONVERSATION_SESSION_END:
                return await self._handle_session_end_signal(
                    message.sender_id,
                    message.metadata,
                    message.output_channel,
                )

            await message.output_channel.notify_message_processing_started()
            self.time_turn_start = time.time()

            rejection_response = await apply_incoming_message_hooks(
                self.mantle_static_data.hooks,
                message,
            )
            # Record the turn's trace context after hooks so redacted or
            # rewritten text is what a trace backend stores, not the pre-hook
            # payload.
            trace_context = self._record_turn_trace_context(message)
            # Discarded turns still emit ``SessionStarted`` so a later accepted
            # message has a session. Stamp the opener discarded before session
            # start so that skill cannot treat rejected text as routing input;
            # send the hook reply afterward so named templates see session-start
            # memory writes.
            # A tracker the caller loaded was readable. Only a read made here
            # can find an unreadable conversation, and its retry reads again.
            preloaded = tracker
            try:
                tracker, restarted = await self._load_tracker_or_restart_conversation(
                    message.sender_id,
                    lambda: self.log_message(
                        message, should_save_tracker=False, tracker=preloaded
                    ),
                )
            except OperationCancelled:
                raise
            except Exception as exc:
                reason = (
                    InternalErrorReason.SESSION_START_FAILED
                    if isinstance(exc, SessionStartFailedError)
                    else InternalErrorReason.TRACKER_FAILED
                )
                answered = await self.recover_from_outside_turn_failure(
                    reason.value,
                    exc,
                    message.sender_id,
                    message.output_channel,
                    input_channel=message.input_channel,
                )
                # A tracker store outage went through the recovery once, which
                # recorded it on the channel. Raising it again would hand the
                # same turn to the agent's outage handling a second time.
                if not answered and tracker_store_outage_in(exc) is None:
                    raise
                await message.output_channel.notify_message_processing_completed()
                if isinstance(message.output_channel, CollectingOutputChannelMarker):
                    return message.output_channel.messages
                return None
            turn_event_start_idx = len(tracker.events)

            if restarted and rejection_response is None:
                await self._send_named_response(
                    incoming_turn_from_user_message(message),
                    message.output_channel,
                    tracker,
                    UTTER_CONVERSATION_RESTARTED,
                    discarded=False,
                )

            if rejection_response is None:
                tracker = await self._run_engine_turn(message, tracker)
            else:
                was_logged = mark_logged_user_utterance_discarded(tracker, message)
                tracker = await self._run_implicit_session_start_turn(message, tracker)
                refusal = refusal_for_tracker(tracker)
                if refusal is not None:
                    self._record_refused_turn(tracker, refusal)
                elif was_logged:
                    await self._finalize_discarded_incoming_message(
                        message,
                        tracker,
                        rejection_response,
                    )

            return await self._finalize_turn(
                message=message,
                tracker=tracker,
                turn_event_start_idx=turn_event_start_idx,
                trace_context=trace_context,
            )

    async def recover_from_outside_turn_failure(
        self,
        reason: str,
        error: BaseException,
        sender_id: str,
        output_channel: OutputChannel,
        *,
        input_channel: Optional[str] = None,
    ) -> bool:
        """Answer a failure outside an engine turn with ``utter_outside_turn_error``.

        The reply is spoken as the builder wrote it, or as the packaged sentence.
        When the tracker cannot be trusted or read, the packaged sentence goes
        straight to the channel and nothing is recorded, so a half written
        session cannot be marked as handled. Otherwise the reply goes through the
        turn context, so outgoing hooks and the tracker see it, and an
        ``InternalErrorHandled`` event is recorded after the send.

        A failure that is, or was raised for, a tracker store outage gets the
        same single reply. The outage is also recorded on the output channel
        and logged once, and so is a store that fails to save after the reply
        went out. The store is not read again for such a reply, so it is the
        packaged sentence. The log line names ``input_channel``; without it,
        the name of the output channel.

        Never raises: a failing recovery reports ``False`` and the caller keeps
        its own failure handling. A cancelled turn, a finished conversation, and
        a refused session are not answered. A tracker that fails to save after
        the reply went out still counts as answered, so the caller does not send
        a second error.

        Returns:
            Whether the user was answered.
        """
        structlogger.error(
            "mantle.processor.outside_turn_failure",
            reason=reason,
            error_type=type(error).__name__,
        )
        outage = tracker_store_outage_in(error)
        if outage is not None and not self._signal_tracker_store_outage(
            outage, sender_id, output_channel, input_channel=input_channel
        ):
            # The channel declined the reply: the user did not start this turn.
            return True
        if isinstance(error, OperationCancelled):
            return False
        cancellation = self._active_cancellation_tokens.get(sender_id)
        if cancellation is not None and cancellation.is_cancelled:
            return False
        try:
            tracker = (
                # The store just failed, so the reply does not wait for it again.
                None
                if outage is not None
                else await self._tracker_for_outside_turn_reply(reason, sender_id)
            )
            if tracker is not None and not self._can_answer_on(tracker):
                return False
            return await self._speak_outside_turn_reply(
                reason,
                sender_id,
                output_channel,
                tracker,
                cancellation,
                input_channel=input_channel,
            )
        except Exception as exc:
            structlogger.error(
                "mantle.processor.outside_turn_reply_failed",
                reason=reason,
                error_type=type(exc).__name__,
            )
            return False

    def _signal_tracker_store_outage(
        self,
        outage: TrackerStoreUnavailable,
        sender_id: str,
        output_channel: OutputChannel,
        *,
        replies_already_sent: int = 0,
        input_channel: Optional[str] = None,
    ) -> bool:
        """Tell the channel and the log that a turn failed on a store outage.

        The outage is a signal next to the reply, not a second reply: a
        channel with the hook reports it on its own transport, such as status
        503 or an error event, and other channels ignore it. The turn counts
        as executed when the failed call was a save. The log line names
        ``input_channel``, or the output channel when the caller does not know
        the input channel.

        Returns:
            Whether the channel wants the reply. ``False`` for a turn the user
            did not start, such as a silence timer.
        """
        turn_executed = outage.operation == "save"
        wants_reply = record_tracker_store_outage(
            output_channel, turn_executed, replies_already_sent=replies_already_sent
        )
        if wants_reply:
            log_outage_turn_failed(
                sender_id,
                outage,
                turn_executed=turn_executed,
                input_channel=input_channel or output_channel.name(),
            )
        else:
            log_unsolicited_turn_dropped(
                f"{output_channel.name()}_channel", sender_id, outage
            )
        return wants_reply

    async def _tracker_for_outside_turn_reply(
        self, reason: str, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Load the tracker for the reply, or ``None`` when it is in doubt."""
        if reason in _REASONS_WITH_TRACKER_IN_DOUBT:
            return None
        try:
            return await self.get_tracker(sender_id)
        except Exception as exc:
            structlogger.warning(
                "mantle.processor.outside_turn_tracker_unavailable",
                error_type=type(exc).__name__,
            )
            return None

    @staticmethod
    def _can_answer_on(tracker: DialogueStateTracker) -> bool:
        from rasa.mantle.state.session_continuation import refusal_for_tracker

        return not tracker.terminated and refusal_for_tracker(tracker) is None

    async def _speak_outside_turn_reply(
        self,
        reason: str,
        sender_id: str,
        output_channel: OutputChannel,
        tracker: Optional[DialogueStateTracker],
        cancellation: Optional["CancellationToken"],
        *,
        input_channel: Optional[str] = None,
    ) -> bool:
        """Speak the reply and record it. Returns whether the user got it."""
        from rasa.mantle.state.tracker_handle import make_tracker_handle
        from rasa.mantle.state.turn import IncomingTurn

        if tracker is None:
            if cancellation is not None and cancellation.is_cancelled:
                return False
            await output_channel.send_text_message(sender_id, TURN_ERROR_DEFAULT_TEXT)
            return True

        handle = make_tracker_handle(tracker, self.mantle_static_data)
        skill_executor = self._make_skill_executor()
        utterance = skill_executor.resolve_response_name(
            UTTER_OUTSIDE_TURN_ERROR, handle
        )
        text = usable_turn_error_text(utterance.text, UTTER_OUTSIDE_TURN_ERROR)
        handled_by = ErrorHandledBy.BUILTIN_REPLY
        if text is None:
            text = TURN_ERROR_DEFAULT_TEXT
            handled_by = ErrorHandledBy.FIXED_FALLBACK
        async with MessageTurnContext(
            tracker_handle=handle,
            turn=IncomingTurn(
                text="",
                sender_id=sender_id,
                is_voice=reason == InternalErrorReason.VOICE_TURN_FAILED.value,
            ),
            output_channel=output_channel,
            sender_id=sender_id,
            cancellation=cancellation,
            hooks=self.mantle_static_data.hooks,
            resolve_rejection_fallback=self._bind_outgoing_rejection_fallback(
                handle, skill_executor
            ),
        ) as ctx:
            await ctx.send(
                text,
                response_name=UTTER_OUTSIDE_TURN_ERROR,
                buttons=utterance.buttons,
                variant_metadata=utterance.variant_metadata,
                custom=utterance.custom,
            )
            delivered = not ctx.is_cancelled
            if delivered:
                handle.apply_events(
                    [InternalErrorHandled(reason=reason, handled_by=handled_by.value)]
                )
        try:
            await self.save_tracker(tracker)
        except Exception as exc:
            # The user already has the reply, so the caller must not re-raise and
            # send a second error on top of it.
            structlogger.error(
                "mantle.processor.outside_turn_save_failed",
                reason=reason,
                error_type=type(exc).__name__,
            )
            save_outage = tracker_store_outage_in(exc)
            if save_outage is not None:
                # No second sentence, but the channel still learns that the
                # turn was not stored.
                self._signal_tracker_store_outage(
                    save_outage,
                    sender_id,
                    output_channel,
                    replies_already_sent=1 if delivered else 0,
                    input_channel=input_channel,
                )
        return delivered

    async def _load_tracker_or_restart_conversation(
        self,
        sender_id: Optional[str],
        load: Callable[[], Awaitable[DialogueStateTracker]],
    ) -> tuple[DialogueStateTracker, bool]:
        """Load the tracker, restarting the conversation if it cannot be loaded.

        A stored session whose events lost their identity cannot be continued.
        The store restarts it and ``load`` runs again on the new session, so the
        user gets a reply instead of an error.

        Returns:
            The tracker ``load`` returned, and whether the conversation was
            restarted.
        """
        try:
            return await load(), False
        except MissingMandatoryEventPropertiesError as error:
            await self._restart_unreadable_conversation(sender_id, error)
            return await load(), True

    async def _restart_unreadable_conversation(
        self, sender_id: Optional[str], error: MissingMandatoryEventPropertiesError
    ) -> None:
        """Start a new session for a conversation whose stored events cannot load."""
        structlogger.warning(
            "mantle.processor.conversation_restarted", **error.log_fields
        )
        privacy_settings = self._privacy_settings
        await self.tracker_store.restart_unreadable_conversation(
            sender_id or DEFAULT_SENDER_ID,
            archive_retention_seconds=(
                None
                if privacy_settings is None
                else privacy_settings.deletion_retention_seconds
            ),
        )

    def _incoming_message_rejection_response(
        self,
        response_name: str,
        tracker_handle: "TrackerHandle",
        skill_executor: "SkillExecutor",
    ) -> tuple[str, "ResolvedUtterance"]:
        """Resolve a hook rejection response against current tracker memory.

        Uses the same variant selection, ``{session.*}`` substitution, and
        static-button wiring as engine utterances. On an opening reject this
        runs after ``builtin_session_start``, so skill memory writes from that
        turn are visible. Unknown names, and names whose conditioned variants
        all miss, fall back to the packaged template instead of leaking an
        ``utter_*`` name. LLM rephrase is skipped: this path does not run the
        user-message orchestrator.
        """
        registry = self.mantle_static_data.response_registry
        resolved_name = response_name
        if (
            registry.select_variant(
                resolved_name, skill_executor.current_memory_values(tracker_handle)
            )
            is None
        ):
            structlogger.warning(
                "mantle.hooks.incoming_message.response_not_found",
                response_name=response_name,
                fallback_response_name=UTTER_INCOMING_MESSAGE_REJECTED,
                in_registry=response_name in registry.responses,
            )
            resolved_name = UTTER_INCOMING_MESSAGE_REJECTED

        utterance = skill_executor.resolve_response_name(resolved_name, tracker_handle)
        return resolved_name, utterance

    async def _finalize_discarded_incoming_message(
        self,
        message: UserMessage,
        tracker: DialogueStateTracker,
        response_name: str,
    ) -> None:
        """Utter and finalize a discarded inbound turn already stamped on the tracker.

        The caller stamps the user utterance discarded (and may run session
        start) before this method. Terminated conversations never reach here.

        The fallback ``BotUttered`` is also marked discarded so LLM history
        omits the pair and keeps alternating roles.
        Delivery goes through ``MessageTurnContext.send`` so outgoing-text
        hooks see the same ambient identity as every other utterance.
        """
        await self._send_named_response(
            incoming_turn_from_user_message(message),
            message.output_channel,
            tracker,
            response_name,
            discarded=True,
        )

        self._record_turn_latency_on_span()
        # Inspector / plugins expect the same turn-boundary signal as
        # orchestrator turns (which fire this inside ``_run_orchestrator_turn``).
        plugin_manager().hook.after_prediction_loop_end(tracker=tracker)

    async def _send_named_response(
        self,
        turn: "IncomingTurn",
        output_channel: OutputChannel,
        tracker: DialogueStateTracker,
        response_name: str,
        *,
        discarded: bool,
    ) -> None:
        """Resolve a named response against the tracker and deliver it.

        Delivery goes through ``MessageTurnContext.send`` so outgoing-text
        hooks see the same ambient identity as every other utterance.
        """
        from rasa.mantle.state.tracker_handle import make_tracker_handle

        handle = make_tracker_handle(tracker, self.mantle_static_data)
        skill_executor = self._make_skill_executor()
        response_name, utterance = self._incoming_message_rejection_response(
            response_name, handle, skill_executor
        )
        cancellation = self._active_cancellation_tokens.get(turn.sender_id or "")
        async with MessageTurnContext(
            tracker_handle=handle,
            turn=turn,
            output_channel=output_channel,
            sender_id=turn.sender_id or "",
            cancellation=cancellation,
            hooks=self.mantle_static_data.hooks,
            resolve_rejection_fallback=self._bind_outgoing_rejection_fallback(
                handle, skill_executor
            ),
            sentence_segmenter=self.sentence_segmenter,
        ) as ctx:
            await ctx.send(
                utterance.text,
                response_name=response_name,
                buttons=utterance.buttons,
                variant_metadata=utterance.variant_metadata,
                custom=utterance.custom,
                discarded=discarded,
            )

    def _make_skill_executor(self) -> "SkillExecutor":
        """Build a per-turn :class:`SkillExecutor` wired from static bootstrap."""
        from rasa.mantle.orchestration.skill_executor import SkillExecutor

        return SkillExecutor(
            skill_catalog=self.mantle_static_data.skill_catalog,
            tool_funcs=self.mantle_static_data.tool_funcs,
            response_registry=self.mantle_static_data.response_registry,
            mcp_runtime=self.mcp_runtime,
            tool_timeout=self.mantle_static_data.agent.tool_timeout,
            hooks=self.mantle_static_data.hooks,
            preconditions=self.mantle_static_data.agent.preconditions,
            builtin_tool_constraints=(
                self.mantle_static_data.agent.orchestrator.tool_constraints
            ),
        )

    async def _handle_voice_barge_in(
        self, output_channel: OutputChannel, sender_id: str
    ) -> None:
        """Stop the active response without cancelling the turn.

        The turn keeps running; its output stays withheld while the user has the
        floor, until it takes in the user's input.
        """
        await output_channel.interrupt_response()

    async def _take_queued_voice_input(
        self, tracker_handle: "TrackerHandle", output_channel: OutputChannel
    ) -> Optional["IncomingTurn"]:
        """Append voice input that arrived during the turn to its live tracker.

        Takes transcripts, DTMF input and barge-in signals up to the next
        lifecycle or silence event, which stays queued for the voice loop. Each
        message passes the incoming-message hooks first, as at the start of a
        turn: rewritten text is what gets stored, and rejected text is answered
        without becoming the turn's input.

        Returns:
            The latest accepted user input as an ``IncomingTurn``, or ``None``
            when no user input was accepted.
        """
        from rasa.mantle.state.turn import incoming_turn_from_user_message

        queue = get_current_turn_input_queue()
        if queue is None:
            return None
        sender_id = tracker_handle.tracker.sender_id
        latest_turn = None
        for event in await queue.drain_while(lambda queued: queued.is_user_input):
            signal_event = event.to_tracker_event()
            if signal_event is not None:
                tracker_handle.apply_events([signal_event])
                continue
            if isinstance(
                event, UserTranscript
            ) and await self._should_reject_transcript_during_dtmf(sender_id):
                voice_tracing.record_transcript_rejected(
                    reason="dtmf_audio_input_disabled"
                )
                structlogger.info(
                    "processor.voice_input.transcript_rejected_during_dtmf",
                    sender_id=sender_id,
                )
                tracker_handle.apply_events(
                    [
                        UserInputSuppressed(
                            text=event.text,
                            modality="audio",
                            reason="dtmf_audio_input_disabled",
                            metadata=event.metadata,
                        )
                    ]
                )
                continue
            message = event.to_user_message(
                output_channel, sender_id, queue.input_channel
            )
            if message is None:
                continue
            rejection_response = await apply_incoming_message_hooks(
                self.mantle_static_data.hooks, message
            )
            await self._handle_message_with_tracker(message, tracker_handle.tracker)
            if rejection_response is not None:
                await self._reply_to_rejected_queued_input(
                    message, tracker_handle, output_channel, rejection_response
                )
                continue
            latest_turn = incoming_turn_from_user_message(message)
        return latest_turn

    async def _reply_to_rejected_queued_input(
        self,
        message: UserMessage,
        tracker_handle: "TrackerHandle",
        output_channel: OutputChannel,
        response_name: str,
    ) -> None:
        """Discard input an incoming hook rejected mid-turn and send the reply.

        As at the start of a turn, the logged utterance is stamped discarded and
        the hook's reply is sent, also discarded so LLM history omits the pair.
        The floor goes back to the bot so the reply is heard; the running turn
        then continues with its own input.
        """
        from rasa.mantle.turn_context import current_turn_context

        if not mark_logged_user_utterance_discarded(tracker_handle.tracker, message):
            return
        response_name, utterance = self._incoming_message_rejection_response(
            response_name, tracker_handle, self._make_skill_executor()
        )
        await output_channel.resume_response()
        await current_turn_context().send(
            utterance.text,
            response_name=response_name,
            buttons=utterance.buttons,
            variant_metadata=utterance.variant_metadata,
            custom=utterance.custom,
            discarded=True,
        )

    def _bind_outgoing_rejection_fallback(
        self,
        tracker_handle: "TrackerHandle",
        skill_executor: "SkillExecutor",
    ) -> Callable[[Optional[str]], OutgoingRejectionFallback]:
        """Close over this turn's executor so send() can resolve named fallbacks."""

        def resolve(
            response_message: Optional[str],
        ) -> OutgoingRejectionFallback:
            return resolve_outgoing_rejection_fallback(
                response_message=response_message,
                skill_executor=skill_executor,
                tracker_handle=tracker_handle,
                response_registry=self.mantle_static_data.response_registry,
            )

        return resolve

    async def _resolve_active_dtmf_collect(
        self, sender_id: str
    ) -> Optional[ActiveDTMFCollect]:
        """Map the keypad settings of the step being answered to the voice contract."""
        step = await self._find_collect_step_being_answered(sender_id)
        if step is None or step.dtmf is None:
            return None

        return ActiveDTMFCollect(
            field_name=step.collect,
            length=step.dtmf.length,
            finish_on_key=step.dtmf.finish_on_key,
            allow_audio_input=step.dtmf.allow_audio_input,
        )

    async def _resolve_step_silence_timeout(self, sender_id: str) -> Optional[float]:
        """Return the ``silence_timeout`` of the collect step being answered."""
        step = await self._find_collect_step_being_answered(sender_id)
        return step.silence_timeout if step is not None else None

    async def _find_collect_step_being_answered(
        self, sender_id: str
    ) -> Optional[CollectStep]:
        """Return the collect step the caller is answering, if any.

        A conversation that cannot be loaded has no step to answer. The next
        message restarts it, so both DTMF collection and the step silence
        timeout stay inactive.
        """
        try:
            tracker = await self.get_tracker(sender_id)
        except MissingMandatoryEventPropertiesError as error:
            structlogger.warning(
                "mantle.processor.collect_step_unreadable_conversation",
                **error.log_fields,
            )
            return None
        return find_collect_step_being_answered(
            tracker.stack, self.mantle_static_data.skill_catalog
        )

    async def _handle_voice_input_event(
        self,
        event: CompositeEvent,
        output_channel: OutputChannel,
        sender_id: str,
        input_channel: str,
    ) -> None:
        """Route engine-specific voice signals before shared message handling."""
        if isinstance(event, SessionEndedInteractionEvent):
            await self._handle_session_end_signal(
                sender_id,
                event.metadata,
                output_channel,
            )
            return

        if isinstance(event, SilenceTimeoutInteractionEvent):
            await output_channel.resume_response()
            await self._handle_silence_timeout(event, output_channel, sender_id)
            return

        await super()._handle_voice_input_event(
            event,
            output_channel,
            sender_id,
            input_channel,
        )

    # ------------------------------------------------------------------
    # Engine seams (implementations of the BaseMessageProcessor abstract
    # seams for the Mantle engine).
    # ------------------------------------------------------------------

    def _record_refused_turn(
        self,
        tracker: DialogueStateTracker,
        refusal: "SessionRefusal",
    ) -> None:
        """Tell operators a turn was refused, without answering it."""
        structlogger.error(
            "mantle.turn.session_refused",
            sender_id=tracker.sender_id,
            reason=refusal.reason,
            engine_version=refusal.engine_version,
            frame_types=refusal.frame_types,
        )
        turn_tracing.record_turn_error()

    async def _update_tracker_session(
        self,
        tracker: DialogueStateTracker,
        output_channel: OutputChannel,
        metadata: Optional[Dict] = None,
    ) -> None:
        """Keep a refused tracker from gaining a new session.

        ``applied_events()`` drops everything up to and including the latest
        ``SessionStarted``, so a tracker whose only applied event is that
        marker looks empty and the shared processor would start a session on
        top of it. The check uses the stored events instead.
        """
        from rasa.mantle.state.session_continuation import refusal_for_tracker

        if tracker.events:
            refusal = refusal_for_tracker(tracker)
            if refusal is not None:
                structlogger.warning(
                    "mantle.session.start_skipped",
                    sender_id=tracker.sender_id,
                    reason=refusal.reason,
                    engine_version=refusal.engine_version,
                    frame_types=refusal.frame_types,
                )
                return
        try:
            await super()._update_tracker_session(tracker, output_channel, metadata)
        except Exception as exc:
            raise SessionStartFailedError("Could not start the session.") from exc
        # Reported on every message, not only when a session starts: a call on a
        # pre-seeded conversation joins the session that seeding opened.
        # Seeding itself has no output channel, although the shared processor
        # types it as required.
        if output_channel is not None and tracker.current_session_id:
            await output_channel.notify_session_active(tracker.current_session_id)

    def _record_session_start_metadata(
        self,
        tracker: DialogueStateTracker,
        metadata: Optional[Dict] = None,
    ) -> None:
        """No-op: Mantle writes session metadata after ``SessionStarted``.

        The shared processor calls this before ``_start_new_session``. CALM v1
        persists a ``SlotSet`` here; Mantle emits ``MemorySet`` after the
        session reset so the value survives on the tracker.
        """
        return None

    async def _start_new_session(
        self,
        tracker: DialogueStateTracker,
        output_channel: OutputChannel,
        metadata: Optional[Dict] = None,
    ) -> None:
        """Initialise a new Mantle conversation session.

        Emits ``SessionStarted``, then a ``MemorySet`` for channel session
        metadata when present (so the value survives the session reset and
        carries write provenance). Seeds any project fields marked
        ``seed: true`` whose names match session-start metadata (top-level or
        ``extra``), then activates the built-in ``builtin_session_start`` skill
        so a project override can greet or seed before the first request.
        Incoming-message reject / fail-closed still activates that skill: the
        discarded user text is stamped, session start runs so memory writes
        apply, then the hook reply is sent. The discarded text never runs as a
        user-message orchestrator turn.
        There is no slot carry-over of authored memory — Mantle uses the memory
        layer rather than slots for those values.

        Unlike v1's ``action_session_start``, no bootstrap ``action_listen`` is
        appended: the engine immediately runs the session-start skill (the
        ``/session_start`` turn), so a listening state before it would misstate
        the conversation. Nothing on this path keys off that listen — session
        expiry uses ``UserUttered`` timestamps, and the engine turn loop does
        not consult ``latest_action_name``.
        """
        from rasa.mantle.builtin_skills import BUILTIN_SESSION_START
        from rasa.mantle.skills.catalog import entry_target_id_for_skill
        from rasa.mantle.state.tracker_handle import make_tracker_handle

        seed_metadata = _resolve_session_start_seed_metadata(tracker, metadata)
        tracker.update_with_events(
            [SessionStarted(engine_version=MANTLE_ENGINE_VERSION)]
        )

        handle = make_tracker_handle(tracker, self.mantle_static_data)
        # Write after the reset so the slot value survives SessionStarted.
        if isinstance(seed_metadata, Mapping) and seed_metadata:
            handle.memory.set_system(SESSION_START_METADATA_ENTRY, seed_metadata)
        _seed_project_memory_from_session_metadata(handle, seed_metadata)
        apply_session_initial_values(
            handle,
            self.mantle_static_data.skill_catalog,
            self.mantle_static_data.project_memory,
        )
        _log_unset_unavailable_condition_fields(
            handle, self.mantle_static_data.skill_catalog.locked_condition_fields
        )
        skill_executor = self._make_skill_executor()
        # Resolve the skill's actual entry target instead of hardcoding the
        # built-in "__main" block: a project override may restructure the
        # skill (prose-only, differently named blocks) and must still activate.
        skill_catalog = self.mantle_static_data.skill_catalog
        session_start_skill = skill_catalog.skill_by_id(BUILTIN_SESSION_START)
        entry_target_id = (
            entry_target_id_for_skill(session_start_skill)
            if session_start_skill is not None
            else None
        )
        if entry_target_id is None:
            structlogger.warning(
                "mantle.processor.session_start_skill_unavailable",
                event_info=(
                    "The session-start skill has no activatable entry target; "
                    "the session begins without running that skill."
                ),
            )
        else:
            # ``activate`` applies its lifecycle events through the
            # handle, which mutates ``tracker`` directly — no separate event
            # application is needed.
            skill_executor.activate(
                entry_target_id,
                handle,
                skill_id=BUILTIN_SESSION_START,
                block_id=skill_catalog.ordered_block_id_for_target(entry_target_id),
            )

        tracker.mark_session_start_executed_this_turn()
        await self._schedule_session_timer(tracker)

    async def _handle_silence_timeout(
        self,
        event: SilenceTimeoutInteractionEvent,
        output_channel: OutputChannel,
        sender_id: str,
    ) -> None:
        """Persist a silence signal and run its triggered engine turn.

        A conversation that cannot be loaded is restarted and the caller is
        told, then the new session starts. The silence is not recorded: it
        belonged to the lost conversation, and counting it would spend one of
        the new session's silence retries.
        """
        from rasa.mantle.state.turn import IncomingTurn, IncomingTurnTrigger

        with bind_turn_input_anchor(turn_input_anchor_from_event(event)):
            await output_channel.notify_message_processing_started()
            tracker: Optional[DialogueStateTracker] = None
            try:
                self.time_turn_start = time.time()
                turn = IncomingTurn(
                    sender_id=sender_id,
                    metadata=event.metadata or {},
                    is_voice=True,
                    trigger=IncomingTurnTrigger.SILENCE_TIMEOUT,
                )
                tracker, restarted = await self._load_tracker_or_restart_conversation(
                    sender_id,
                    lambda: self.fetch_tracker_and_update_session(
                        sender_id, output_channel, event.metadata
                    ),
                )
                if restarted:
                    await self._send_named_response(
                        turn,
                        output_channel,
                        tracker,
                        UTTER_CONVERSATION_RESTARTED,
                        discarded=False,
                    )
                    turn = _orchestrator_turn_for_session_start(turn)
                if tracker.terminated:
                    structlogger.debug(
                        "mantle.processor.silence_timeout.terminated_conversation",
                        sender_id=sender_id,
                    )
                    return
                if not restarted:
                    await self.record_event_on_tracker(
                        tracker,
                        UserSilenceTimeout(
                            timeout=event.timeout,
                            timeout_source=(
                                event.timeout_source.value
                                if event.timeout_source
                                else None
                            ),
                            metadata=event.metadata,
                        ),
                    )
                tracker = await self._run_orchestrator_turn(
                    turn, tracker, output_channel
                )
                await self.save_tracker(tracker)
                self.trigger_anonymization(tracker)
            finally:
                if tracker is not None:
                    await complete_channel_turn(output_channel, tracker)
                else:
                    # No tracker exists yet, so the channel cannot tell a
                    # collect pause from a finished turn. Notify anyway: A2A
                    # fails closed instead of publishing a false completion.
                    await output_channel.notify_message_processing_completed()

    @property
    def session_config(self) -> SessionConfig:
        """Mantle sources the session config from its own v2 config.

        Read from the packaged agent.yml (via the agent bootstrap) rather than
        the interim empty domain, so v2 session expiry / timer scheduling work
        off v2-native config (ENG-2875).
        """
        return self.mantle_static_data.session.to_session_config()

    async def _resolve_turn_flows(self) -> Optional["FlowsList"]:
        """Mantle has no separate targets list; the orchestrator owns routing."""
        return None

    async def _purge_stale_frames_for_turn(self, tracker: DialogueStateTracker) -> None:
        """No-op for Mantle (no stale-target-frame purge on the v2 turn path)."""
        return None

    def _cleanup_on_session_timeout(self, tracker: DialogueStateTracker) -> None:
        """No-op for Mantle (no processing-agent frames to expire)."""
        return None

    def _engine_prefill_commands(
        self, message_metadata: Dict[str, Any], parse_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """No engine prefill commands for Mantle (a2a-in-v2 is a follow-up)."""
        return []

    def _log_turn_slots(self, tracker: DialogueStateTracker) -> None:
        """No-op for Mantle turn slot logging."""
        # TODO(ENG-2865): v2 memory logging.
        return None

    async def execute_side_effects(
        self,
        events: List[Event],
        tracker: DialogueStateTracker,
        output_channel: Optional[OutputChannel],
    ) -> None:
        raise NotImplementedError(
            # TODO(ENG-2865): implement execute_side_effects for the Mantle engine.
            "execute_side_effects is not yet implemented for the Mantle engine."
        )

    async def _parse_message_for_engine(
        self,
        message: UserMessage,
        tracker: Optional[DialogueStateTracker] = None,
        only_output_properties: bool = True,
    ) -> Dict[str, Any]:
        """Return minimal parse_data for ``UserUttered`` logging.

        For Mantle the engine runs in ``_run_engine_turn`` (called from
        ``handle_message`` after ``log_message``). This only produces the
        parse_data stub needed to log the incoming user message — no LLM call,
        no commands.
        """
        return {
            TEXT: message.text or "",
            INTENT: {INTENT_NAME_KEY: None, PREDICTED_CONFIDENCE_KEY: 0.0},
            ENTITIES: [],
            COMMANDS: [],
        }

    def _record_turn_trace_context(
        self, message: UserMessage
    ) -> Optional[Dict[str, str]]:
        """Return ``None``: engine turns are traced by the ``rasa.turn`` span.

        They reach Langfuse through the OTLP span sink, and the turn's events
        get their Langfuse keys from that span (see :mod:`rasa.mantle.tracing`).
        """
        return None

    def _finalize_turn_tracing(
        self,
        message: UserMessage,
        tracker: DialogueStateTracker,
        turn_event_start_idx: int,
        trace_context: Optional[Dict[str, str]],
    ) -> None:
        """Do nothing: the ``rasa.turn`` span records the turn."""

    async def _run_engine_turn(
        self,
        message: UserMessage,
        tracker: DialogueStateTracker,
    ) -> DialogueStateTracker:
        """Execute Mantle engine turns after ``UserUttered`` is logged.

        Constructs a fresh ``Orchestrator`` per turn from the cached
        ``AgentBootstrap`` (no singleton — the orchestrator is stateless). The
        orchestrator rebuilds the LLM message list on every iteration internally,
        so no pre-built messages are needed here.

        When this message opened a new session with real user text, session start
        runs first as an isolated engine turn and the opener runs as a second turn
        in the same request. An explicit ``/session_start`` is still one engine
        turn in the request; it is normalized via
        ``_orchestrator_turn_for_session_start`` to ``SESSION_START`` with
        ``suppress_llm_user_message`` so routing does not treat the trigger as
        user input.

        Response emission is handled by a ``MessageTurnContext`` established
        for the duration of the turn: it records each ``BotUttered`` event and
        streams the text to the output channel. Exposed as an ambient context
        var, it is reachable by the orchestrator, skills, and tools without
        parameter threading. The caller's cancellation token remains available
        for teardown. Voice barge-in mutes delivery independently, and voice
        input that arrives during the turn is taken into this tracker by the
        turn itself. The tracker is returned so ``handle_message`` can finalize
        the turn.
        """
        from rasa.mantle.state.turn import incoming_turn_from_user_message

        # A finished conversation ignores further user text. Session start is
        # skipped separately so a rejected opener cannot restart it either.
        if tracker.terminated:
            structlogger.debug(
                "mantle.processor.engine_turn.terminated_conversation",
                sender_id=message.sender_id,
            )
            return tracker

        turn = incoming_turn_from_user_message(message)
        tracker = await self._run_implicit_session_start_turn(message, tracker)
        if tracker.terminated:
            return tracker
        if tracker.session_start_executed_this_turn and _is_session_start_trigger(
            turn.text
        ):
            turn = _orchestrator_turn_for_session_start(turn)
        return await self._run_orchestrator_turn(
            turn,
            tracker,
            message.output_channel,
        )

    async def _run_implicit_session_start_turn(
        self,
        message: UserMessage,
        tracker: DialogueStateTracker,
    ) -> DialogueStateTracker:
        """Run ``builtin_session_start`` when this request opened a session.

        The opener is already on the tracker as ``UserUttered``, including empty
        and rejected openers — those still execute the skill in this request so
        it is not parked onto the next message. The session-start prompt omits
        that text so the skill does not treat it as routing input. Explicit
        ``/session_start`` skips this path; ``_run_engine_turn`` applies the
        same SESSION_START turn shape for that trigger instead.
        """
        from rasa.mantle.state.turn import incoming_turn_from_user_message

        if tracker.terminated:
            structlogger.debug(
                "mantle.processor.engine_turn.terminated_conversation",
                sender_id=message.sender_id,
            )
            return tracker

        turn = incoming_turn_from_user_message(message)
        if not (
            tracker.session_start_executed_this_turn
            and not _is_session_start_trigger(turn.text)
        ):
            return tracker
        return await self._run_orchestrator_turn(
            _orchestrator_turn_for_session_start(turn),
            tracker,
            message.output_channel,
        )

    async def _run_orchestrator_turn(
        self,
        turn: "IncomingTurn",
        tracker: DialogueStateTracker,
        output_channel: OutputChannel,
    ) -> DialogueStateTracker:
        """Run one Mantle-native turn inside its output and cancellation context."""
        from rasa.mantle.orchestration.inbound.set_memory_button import (
            apply_inbound_set_memory_button_tap,
        )
        from rasa.mantle.orchestration.orchestrator import Orchestrator
        from rasa.mantle.prompts.constructor import PromptConstructor
        from rasa.mantle.state.session_continuation import refusal_for_tracker
        from rasa.mantle.state.tracker_handle import make_tracker_handle
        from rasa.mantle.state.turn import IncomingTurnTrigger, turn_id_for
        from rasa.mantle.tracing import traced_turn
        from rasa.mantle.turn_context import MessageTurnContext

        refusal = refusal_for_tracker(tracker)
        if refusal is not None:
            self._record_refused_turn(tracker, refusal)
            return tracker

        session = make_tracker_handle(tracker, self.mantle_static_data)
        turn_id = turn_id_for(turn)

        skill_executor = self._make_skill_executor()
        orchestrator = Orchestrator(
            skill_executor=skill_executor,
            prompt_constructor=PromptConstructor(),
            static_data=self.mantle_static_data,
        )

        # Uncomment with the discover_facts call below.
        # previous_target_id = session.active_target_id
        # previous_skill_id = session.active_skill_id

        cancellation = self._active_cancellation_tokens.get(turn.sender_id)
        # `rasa.turn` must open inside `engine_turn`, which re-attaches the
        # voice call context: the span then parents to the call's root span.
        with (
            voice_tracing.engine_turn() as observed_turn,
            traced_turn(tracker, turn_id) as traced,
            observed_turn.record_on(traced.span),
        ):
            if turn.trigger is IncomingTurnTrigger.USER_MESSAGE:
                # ``set:`` taps, including ones that arrived on the A2A channel,
                # write memory here, inside the turn span so their events are
                # attributed to the turn. A2A memory prefill is a separate
                # step beside this one and must not replace it.
                turn = await apply_inbound_set_memory_button_tap(
                    tracker_handle=session,
                    turn=turn,
                    skill_catalog=self.mantle_static_data.skill_catalog,
                    project_memory=self.mantle_static_data.project_memory,
                    tool_funcs=self.mantle_static_data.tool_funcs,
                    call_tool_func=skill_executor.call_tool_func,
                )
            async with MessageTurnContext(
                tracker_handle=session,
                turn=turn,
                output_channel=output_channel,
                sender_id=turn.sender_id,
                cancellation=cancellation,
                consume_pending_input=lambda handle: self._take_queued_voice_input(
                    handle, output_channel
                ),
                hooks=self.mantle_static_data.hooks,
                resolve_rejection_fallback=self._bind_outgoing_rejection_fallback(
                    session, skill_executor
                ),
                turn_id=turn_id,
                sentence_segmenter=self.sentence_segmenter,
            ) as turn_context:
                from rasa.mantle.orchestration.hooks.turn_lifecycle import (
                    fire_turn_finished,
                    fire_turn_started,
                )

                hooks = self.mantle_static_data.hooks
                fire_turn_started(hooks)
                turn_result: Optional["TurnResult"] = None
                try:
                    turn_result = await orchestrator.run_turn(session, turn)
                finally:
                    if turn_context.transfer_sent:
                        session.apply_events(
                            [
                                SessionEnded(
                                    metadata={
                                        "_reason": "transferred",
                                        "transfer_status": "requested",
                                    }
                                )
                            ]
                        )
                    # Observe-only: fire even when run_turn raises so builders
                    # always see a matching started/finished pair.
                    fire_turn_finished(hooks, turn_result)
                    traced.record_content(turn.text, turn_context.agent_messages)
                    # Also when the turn raised: audio may already have played.
                    self._record_turn_latency_on_span()
                    if turn_result is not None:
                        await output_channel.record_turn_outcome(turn_result)
            if (
                not turn_context.transfer_sent
                and turn_result is not None
                and turn_result.succeeded
                and not turn_result.cancelled
                and turn_result.hangup_requested
            ):
                session.apply_events(
                    await request_agent_hangup(output_channel, turn.sender_id)
                )
            if turn_result is not None and turn_result.error:
                structlogger.error(
                    "mantle.turn.failed",
                    error=turn_result.error,
                )
                # Do not raise — the caller (handle_message) must still reach
                # save_tracker and notify_message_processing_completed so that
                # partial bot output and tracker state are persisted correctly.
                turn_tracing.record_turn_error()
            interrupted = cancellation is not None and cancellation.is_cancelled
            if interrupted:
                turn_tracing.record_turn_interrupted()
            if turn_result is not None:
                traced.record_outcome(
                    error=turn_result.error,
                    interrupted=interrupted or turn_result.cancelled,
                )

        # No dialogue behavior reads discovered facts. Inspector still shows
        # any already stored. Disabled to cut cost and latency. Uncomment to
        # turn it back on.
        # if (
        #     turn_result is not None
        #     and not turn_result.error
        #     and not turn_result.cancelled
        #     and not turn_result.hangup_requested
        # ):
        #     # Skip post-turn discovery on barge-in: cancelled turns still
        #     # report error=None, but running another LLM call after interrupt
        #     # defeats the point of aborting promptly.
        #     with bind_correlation_ids(turn.sender_id, turn_id):
        #         await self._maybe_discover_facts(
        #             session, previous_target_id, previous_skill_id
        #         )

        # Notify plugins (e.g. the Inspector channel) that the turn is done.
        # The DM1 path does this inside _run_prediction_loop via
        # _on_prediction_loop_ended; Mantle bypasses that loop entirely so
        # the hook must be fired here, before returning to handle_message.
        plugin_manager().hook.after_prediction_loop_end(tracker=tracker)

        return tracker

    async def _maybe_discover_facts(
        self,
        session: "TrackerHandle",
        previous_target_id: Optional[str],
        previous_skill_id: Optional[str],
    ) -> None:
        """Run undeclared-fact discovery when this turn just switched targets.

        Best-effort: any failure is logged and swallowed, since a missed
        capture should never fail an otherwise-successful turn. A no-op when
        no target is active after the turn, or the active target did not change.

        Not called from the turn. The call site in ``_run_orchestrator_turn``
        is commented out because no dialogue behavior reads discovered facts
        (Inspector still renders any already stored), and the extra model call
        adds cost and latency.
        """
        new_target_id = session.active_target_id
        if new_target_id is None or new_target_id == previous_target_id:
            return

        try:
            from rasa.mantle.llm.client import LLMClient
            from rasa.mantle.memory.discovery import (
                ContextExtractor,
                build_discovery_memory_fields,
                filled_scoped_entries,
                known_discovered_fact_keys,
            )

            bootstrap = self.mantle_static_data
            capture_skill_id = previous_skill_id
            if capture_skill_id is None and previous_target_id is not None:
                previous_skill = bootstrap.skill_catalog.owning_skill_for_target_id(
                    previous_target_id
                )
                if previous_skill is not None:
                    capture_skill_id = previous_skill.id

            writable_memory_fields = build_discovery_memory_fields(
                bootstrap.skill_catalog,
                bootstrap.project_memory,
                observing_skill_id=capture_skill_id,
            )
            already_filled = filled_scoped_entries(
                session.memory,
                writable_memory_fields,
                observing_skill_id=capture_skill_id,
            )
            known_keys = known_discovered_fact_keys(session.memory)

            extractor = ContextExtractor(
                LLMClient.from_bootstrap(bootstrap),
                request_model=resolve_llm_model_name(bootstrap.llm) or None,
            )
            facts = await extractor.discover_facts(
                session.tracker,
                already_filled,
                writable_memory_fields,
                known_discovered_keys=known_keys,
                captured_by_skill=capture_skill_id,
                apply_facts=_fact_writer(session),
            )
            structlogger.info(
                "mantle.processor.discover_facts.completed",
                previous_target_id=previous_target_id,
                new_target_id=new_target_id,
                captured_by_skill=capture_skill_id,
                facts_count=len(facts),
                fact_keys=[fact.key for fact in facts],
            )
        except Exception:
            structlogger.warning(
                "mantle.processor.discover_facts.failed",
                exc_info=True,
            )

    async def run_command_processor(
        self, tracker: DialogueStateTracker
    ) -> DialogueStateTracker:
        """Return the tracker unchanged — Mantle has no graph command processor."""
        return tracker

    async def prepare_runtime_integrations(self) -> None:
        """Connect MCP servers imported by skills; mappings live on the runtime."""
        if self.mcp_runtime is not None:
            return

        from rasa.mantle.tools.mcp_runtime import MCPRuntime

        mcp_runtime = MCPRuntime(
            default_tool_timeout=self.mantle_static_data.agent.tool_timeout
        )
        prepared = False
        try:
            await mcp_runtime.prepare(self.mantle_static_data)
            prepared = True
        finally:
            if not prepared:
                await mcp_runtime.close()

        self.mcp_runtime = mcp_runtime

    async def close_runtime_integrations(self) -> None:
        """Close MCP connections owned by this processor. Idempotent."""
        if self.mcp_runtime is not None:
            await self.mcp_runtime.close()
            self.mcp_runtime = None

    async def prepare_subagents(self, sub_agents: "AvailableAgents") -> None:
        """No-op for Mantle (for now).

        Mantle models have an empty graph (no ``flows_provider`` node), so
        sub-agent initialisation via the CALM v1 ``get_flows()`` path would raise a
        ``GraphRunError`` at startup.

        TODO(ENG-2826 follow-up): Mantle will need its own sub-agent / A2A
        initialisation once that support lands; implement it here rather than
        inheriting the v1 target-based wiring.
        """
        return None

    async def get_flows(self) -> "FlowsList":
        """Return an empty targets list — Mantle has no CALM v1 targets.

        The inspector consumes the native skill catalog
        (:meth:`inspector_data`) instead of a lossy v1 conversion. Callers
        reaching this method are on a v1-target code path that should not run
        against the skill engine — a DEBUG log surfaces them for developers
        without alarming operators at WARNING.
        """
        from rasa.shared.core.flows import FlowsList

        structlogger.debug(
            "mantle.processor.get_targets_called",
            event_info=(
                "get_flows() was called on the Mantle processor. The skill "
                "engine has no v1 targets; this call site should consume the "
                "skill catalog instead."
            ),
        )
        return FlowsList([])

    async def inspector_data(self) -> Dict[str, Any]:
        """Extend the base inspector payload with the serialized skill catalog.

        Declares ``engine="mantle"`` outright so the frontend knows it is in
        skill mode; the skills catalog is shipped as data, not as the engine
        signal.
        """
        from rasa.mantle.inspector import (
            serialize_memory_fields,
            serialize_skill_catalog,
        )

        data = await super().inspector_data()
        data["engine"] = "mantle"
        data["skills"] = serialize_skill_catalog(self.mantle_static_data.skill_catalog)
        data["project_memory_fields"] = serialize_memory_fields(
            self.mantle_static_data.project_memory.fields
        )
        return data

    async def run_action_extract_slots(
        self,
        output_channel: OutputChannel,
        tracker: DialogueStateTracker,
    ) -> DialogueStateTracker:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement run_action_extract_slots for the
            # Mantle engine.
            "run_action_extract_slots is not yet implemented for the Mantle engine."
        )

    async def run_prediction_loop(
        self,
        output_channel: OutputChannel,
        tracker: DialogueStateTracker,
        cancellation_token: Optional["CancellationToken"] = None,
    ) -> None:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement run_prediction_loop for the
            # Mantle engine.
            "run_prediction_loop is not yet implemented for the Mantle engine."
        )

    async def process_tracker(
        self,
        output_channel: OutputChannel,
        tracker: DialogueStateTracker,
        cancellation_token: Optional["CancellationToken"] = None,
    ) -> None:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement process_tracker for the Mantle
            # engine.
            "process_tracker is not yet implemented for the Mantle engine."
        )

    async def predict_next_with_tracker_if_should(
        self,
        tracker: DialogueStateTracker,
        output_channel: Optional[OutputChannel] = None,
        cancellation_token: Optional["CancellationToken"] = None,
    ) -> Tuple[rasa.core.actions.action.Action, PolicyPrediction]:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement predict_next_with_tracker_if_should
            # for the Mantle engine.
            "predict_next_with_tracker_if_should is not yet implemented for the "
            "Mantle engine."
        )

    async def predict_next_with_tracker(
        self,
        tracker: DialogueStateTracker,
        verbosity: EventVerbosity = EventVerbosity.AFTER_RESTART,
    ) -> Optional[Dict[str, Any]]:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement predict_next_with_tracker for the
            # Mantle engine.
            "predict_next_with_tracker is not yet implemented for the Mantle engine."
        )

    async def predict_next_for_sender_id(
        self, sender_id: str
    ) -> Optional[Dict[str, Any]]:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement predict_next_for_sender_id for the
            # Mantle engine.
            "predict_next_for_sender_id is not yet implemented for the Mantle engine."
        )

    async def execute_action(
        self,
        sender_id: str,
        action_name: str,
        output_channel: OutputChannel,
        nlg: NaturalLanguageGenerator,
        prediction: PolicyPrediction,
    ) -> Optional[DialogueStateTracker]:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement execute_action for the Mantle
            # engine.
            "execute_action is not yet implemented for the Mantle engine."
        )

    async def trigger_external_user_uttered(
        self,
        intent_name: str,
        entities: Optional[Union[List[Dict[str, Any]], Dict[str, str]]],
        tracker: DialogueStateTracker,
        output_channel: OutputChannel,
    ) -> None:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement trigger_external_user_uttered for
            # the Mantle engine.
            "trigger_external_user_uttered is not yet implemented for the "
            "Mantle engine."
        )

    async def handle_reminder(
        self,
        reminder_event: ReminderScheduled,
        sender_id: str,
        output_channel: OutputChannel,
    ) -> None:
        raise NotImplementedError(
            # TODO(ENG-2826 follow-up): implement handle_reminder for the Mantle
            # engine.
            "handle_reminder is not yet implemented for the Mantle engine."
        )

    # ------------------------------------------------------------------
    # Turn latency
    # ------------------------------------------------------------------

    def _compute_rasa_processing_ms(self) -> Optional[float]:
        """Return the current turn's whole-turn Rasa processing time (ms).

        Measured from the per-turn ``MessageTurnContext`` start marker to now.
        The marker lives on the context (not on ``self``) so concurrent turns on
        the shared processor instance don't clobber each other. Returns ``None``
        when called outside an active turn context or before the marker is
        stamped.
        """
        from rasa.mantle.turn_context import current_turn_context

        try:
            ctx = current_turn_context()
        except LookupError:
            return None
        turn_start_time = ctx.turn_start_time
        if turn_start_time is None:
            return None
        return (time.time() - turn_start_time) * 1000

    @staticmethod
    def _compute_user_perceived_latency_ms() -> Optional[float]:
        """Return latency from the turn trigger to its first audio output."""
        turn_observability = turn_tracing.get_current_turn_observability_context()
        if (
            turn_observability is None
            or turn_observability.first_audio_output_monotonic is None
        ):
            return None
        return turn_observability.user_perceived_latency_ms

    @staticmethod
    def _compute_first_voice_response() -> Optional[turn_latency.VoiceResponseLatency]:
        """Return TTS timing of the message that produced the first audio."""
        turn_observability = turn_tracing.get_current_turn_observability_context()
        if (
            turn_observability is None
            or turn_observability.first_audio_tts_time_to_first_byte_ms is None
        ):
            return None
        return turn_latency.VoiceResponseLatency(
            tts_time_to_first_byte_ms=(
                turn_observability.first_audio_tts_time_to_first_byte_ms
            )
        )

    def _record_turn_latency_on_span(self) -> None:
        """Stamp the turn's latency breakdown on the ``rasa.turn`` span."""
        genai_turn_span = current_turn_span()
        if not genai_turn_span.is_recording():
            return
        latency_breakdown = self._latency_breakdown(
            self._compute_user_perceived_latency_ms(),
            self._compute_first_voice_response(),
        )
        record_turn_latency(
            genai_turn_span,
            {
                **latency_breakdown,
                "rasa_processing_ms": self._compute_rasa_processing_ms(),
            },
        )

    @staticmethod
    def _latency_breakdown(
        user_perceived_latency_ms: Optional[float],
        first_voice_response: Optional[turn_latency.VoiceResponseLatency],
    ) -> Dict[str, Any]:
        """Return the current turn's latency breakdown as a plain dict.

        LLM timing comes from the ambient turn context; outside a turn only
        the voice timing is available.
        """
        from rasa.mantle.turn_context import current_turn_context

        try:
            ctx = current_turn_context()
        except LookupError:
            first_agent_response = None
            llm_generation_before_first_output_ms = None
        else:
            first_agent_response = ctx.first_agent_response
            llm_generation_before_first_output_ms = (
                ctx.llm_generation_before_first_output_ms
            )
        return turn_latency.build_mantle_latency_breakdown(
            user_perceived_latency_ms,
            first_agent_response=first_agent_response,
            llm_generation_before_first_output_ms=llm_generation_before_first_output_ms,
            first_voice_response=first_voice_response,
        ).model_dump(exclude_none=True)


def _fact_writer(session: "TrackerHandle") -> Callable[[List[DiscoveredFact]], None]:
    """Return a callback that stores discovered facts in *session*'s memory."""

    def write_facts(facts: List[DiscoveredFact]) -> None:
        for fact in facts:
            session.memory.add_discovered_fact(fact)

    return write_facts


def _is_session_start_trigger(text: str) -> bool:
    """Test whether text is the session-start trigger a client sends itself."""
    return text == USER_CONVERSATION_SESSION_START


def _orchestrator_turn_for_session_start(turn: "IncomingTurn") -> "IncomingTurn":
    """Return a turn shaped for session-start lifecycle without routing the opener."""
    from rasa.mantle.state.turn import IncomingTurnTrigger

    return turn.model_copy(
        update={
            "trigger": IncomingTurnTrigger.SESSION_START,
            "suppress_llm_user_message": True,
        }
    )


def _resolve_session_start_seed_metadata(
    tracker: DialogueStateTracker,
    metadata: Optional[Any],
) -> Optional[Any]:
    """Return session-start metadata to seed from, if any.

    Prefers the caller-supplied ``metadata`` argument. Otherwise reads
    ``system.session_started_metadata``, then the bare
    ``session_started_metadata`` key for trackers written before the rename.
    Does **not** reuse a ``MemorySet`` of either key that survived from the
    previous session after ``SessionStarted`` — a metadata-less restart must
    not re-emit the prior session's channel blob.
    """
    if metadata:
        return metadata
    if _has_surviving_post_session_metadata(tracker):
        return None
    for key in SESSION_START_METADATA_KEYS:
        from_slot = tracker.get_slot(key)
        if from_slot is not None:
            return from_slot
    return None


def _last_session_started_index(tracker: DialogueStateTracker) -> Optional[int]:
    """Return the index of the latest ``SessionStarted``, or ``None``."""
    for index in range(len(tracker.events) - 1, -1, -1):
        if isinstance(tracker.events[index], SessionStarted):
            return index
    return None


def _has_surviving_post_session_metadata(tracker: DialogueStateTracker) -> bool:
    """True when a MemorySet after the latest SessionStarted still holds metadata."""
    last_session_index = _last_session_started_index(tracker)
    if last_session_index is None:
        return False
    for index in range(last_session_index + 1, len(tracker.events)):
        event = tracker.events[index]
        if isinstance(event, MemorySet) and event.key in SESSION_START_METADATA_KEYS:
            return True
    return False


def _metadata_value_for_project_field(
    metadata: Mapping[str, Any], field_name: str
) -> Any:
    """Return the session metadata value for a project field, if present."""
    if field_name in metadata:
        return metadata[field_name]
    extra = metadata.get("extra")
    if isinstance(extra, Mapping) and field_name in extra:
        return extra[field_name]
    return None


def _value_matches_field_type(field: MemoryField, value: Any) -> bool:
    """Check whether a metadata value fits the field's declared type as sent.

    Stricter than a memory write: session metadata comes from the channel and
    is not trusted, so a value that only fits after conversion (``"true"`` for
    a ``bool``, ``"EN"`` for categorical ``en``) is refused rather than
    converted.
    """
    return unconverted_type_mismatch(value, field) is None


def _log_unset_unavailable_condition_fields(
    handle: "TrackerHandle", locked_fields: frozenset[str]
) -> None:
    """Log per seed field an ``unavailable`` condition reads but nothing seeded.

    An unset field makes the conditional skills unavailable for the whole
    session, which is otherwise invisible to the builder. It is the designed
    way to turn those skills off, so this is not a warning.
    """
    for field_name in sorted(locked_fields):
        if handle.get_slot(f"{PROJECT_KEY_PREFIX}{field_name}") is None:
            structlogger.info(
                "mantle.processor.unavailable_condition_seed_unset",
                field_name=field_name,
                event_info=(
                    "Session-start metadata did not seed this field, so skills "
                    "whose unavailable condition reads it are unavailable for "
                    "this session."
                ),
            )


def _seed_project_memory_from_session_metadata(
    handle: "TrackerHandle",
    metadata: Optional[Any],
) -> None:
    """Copy opted-in project fields from matching session metadata keys."""
    from rasa.mantle.memory.manager import MemoryWriteError

    if not isinstance(metadata, Mapping):
        return

    memory = handle.memory
    for field_name, field in memory.project_memory.fields.items():
        if not field.seed:
            continue
        value = _metadata_value_for_project_field(metadata, field_name)
        if value is None:
            continue
        if not _value_matches_field_type(field, value):
            structlogger.warning(
                "mantle.processor.project_memory_seed_type_mismatch",
                field_name=field_name,
                expected_type=field.type,
                actual_type=type(value).__name__,
            )
            continue
        try:
            memory.seed_project_field(field_name, value)
        except MemoryWriteError as exc:
            structlogger.debug(
                "mantle.processor.project_memory_seed_skipped",
                field_name=field_name,
                reason=str(exc),
            )
