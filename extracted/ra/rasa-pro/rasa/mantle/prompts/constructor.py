from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional, Sequence, Tuple

from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
from rasa.mantle.content.button_taps import prompt_text_for_user_utterance
from rasa.mantle.llm.client import resolve_llm_model_name
from rasa.mantle.prompts.canned_utter import canned_utter_delivered_this_turn
from rasa.mantle.prompts.memory_lines import PII_SET_PLACEHOLDER, render_memory_value
from rasa.mantle.prompts.messages import (
    DEFAULT_MAX_UTTERANCES,
    KEY_ROLE,
    LlmMessage,
    append_current_user_message,
    conversation_messages_from_tracker,
    insert_messages_before_trailing_tool_replay,
    llm_message,
    omit_trailing_user_text,
    set_memory_button_stored_instruction,
)
from rasa.mantle.prompts.renderer import render_template
from rasa.mantle.prompts.system_prompt import (
    active_skill_view_for,
    build_rephrase_system_prompt,
    canned_utter_reminder,
    datetime_notice,
    knowledge_answered_note,
    render_memory_notice,
    render_system_prompt,
    skipped_collect_reminder,
)
from rasa.mantle.prompts.templates import (
    CONFIRM_REPHRASE_INSTRUCTION_TEMPLATE,
    REPHRASE_INSTRUCTION_TEMPLATE,
)
from rasa.mantle.prompts.token_budget import (
    resolve_max_prompt_tokens,
    trim_history_to_budget,
)
from rasa.mantle.skills.catalog import ResolvedActivationTarget
from rasa.mantle.state.pending_tool_confirmation import PendingToolConfirmation
from rasa.mantle.state.turn import IncomingTurn
from rasa.mantle.turn_context.skipped_collects import SkippedCollectView
from rasa.shared.constants import ROLE_SYSTEM, ROLE_USER
from rasa.shared.core.trackers import DialogueStateTracker

if TYPE_CHECKING:
    from rasa.mantle.memory.correctable import CorrectableMemoryItem


@dataclass
class PromptContext:
    """Inputs for building LLM messages on one turn.

    ``active_target`` is the active skill's
    :class:`~rasa.mantle.skills.catalog.ResolvedActivationTarget` (every active frame
    resolves to one — prose entries use a virtual autonomous step); ``turn``
    carries the channel modality via ``turn.is_voice``.

    ``memory_values`` is the schema-scoped value view for the active skill
    (``SkillExecutor.current_memory_values``), keyed by fully-qualified slot
    name. Routing gating, tool schemas, and instruction filtering use this
    dict rather than raw tracker slots, so what the LLM sees matches what the
    executor permits at dispatch time (public/private/project and cross-skill
    scoping honoured). Empty for rephrase calls, which omit the skill/routing
    sections
    entirely.

    ``memory_entries`` is the parallel ``MemoryEntry`` view
    (``SkillExecutor.current_memory_entries`` → ``MemoryManager.read_all``)
    used to render the active-skill ``### Memory:`` listing (set values; PII
    shown as ``[set]`` without the raw value) and to substitute ``@memory``
    tokens in instruction prose. Prefer populating both from one
    ``current_memory_entries`` call so the listing and gating cannot drift.
    """

    tracker: Optional[DialogueStateTracker]
    bootstrap: AgentBootstrap
    turn: IncomingTurn
    active_target: Optional[ResolvedActivationTarget] = field(default=None)
    active_skill_id: Optional[str] = field(default=None)
    memory_values: dict = field(default_factory=dict)
    memory_entries: dict = field(default_factory=dict)
    max_utterances: int = DEFAULT_MAX_UTTERANCES
    # Set after a correction rewind cleared stale downstream memory, so the
    # active-skill prompt can warn the LLM to re-set safe values from history and
    # re-ask any that depend on the corrected one. Sourced from the persisted
    # ``system.*`` resume point (``TrackerHandle.correction_in_progress``), so it
    # can stay set across multiple turns — until the re-walk reaches the trigger
    # step again or the owning frame completes and leaves the stack.
    memory_cleared_by_correction: bool = False
    engine_repeats_question: bool = False
    # Pending confirmation when a builder tool is paused on ``requires_confirmation``.
    # Gates the pending-confirmation reminder and must stay in sync with the
    # ``resolve_tool_confirmation`` schema offered for the same turn.
    pending_tool_confirmation: Optional[PendingToolConfirmation] = None
    # ``search_knowledge`` has been called this turn. The active skill's
    # fine-grained instructions are dropped from the prompt (only its
    # name/description stay) so the grounded answer does not also re-drive the
    # skill's steps.
    knowledge_searched: bool = False
    # The acknowledgement guidance (section + examples) belongs only on the
    # turn's first LLM call; later loop iterations omit it. Defaults True so a
    # prompt built outside the loop behaves like the opening call. The
    # orchestrator sets it False from the second LLM iteration onward, mirroring
    # its own ack-reminder gate.
    is_first_llm_iteration: bool = True
    # False on a text collect step (unless its authored question was already
    # asked, where listen only goes with an acknowledgement), on a voice
    # collect step whose question has not been asked yet, and while a
    # post-search answer or pending tool confirmation owns the LLM call. The
    # same value gates both the listen schema and its prompt guidance.
    listen_available: bool = True
    # True when this turn has unset fields to record. Gates the fill, decline,
    # and resume lines. The memory notice lists earlier values regardless of
    # this flag. The resume line stays off when only earlier values are
    # offered, because ``wants_to_resume`` is not an argument then.
    set_memory_available: bool = False
    skipped_collects: Tuple[SkippedCollectView, ...] = ()
    # FAISS ∩ legal startable ids for this LLM iteration, or ``None`` when
    # skill retrieval is off (prompt and ``activate`` stay on the full legal list).
    allowed_target_ids: Optional[Tuple[str, ...]] = None
    # False when this call's tool list does not include ``activate``. The
    # lifecycle prompt must not tell the model to call a tool it was not offered.
    activate_tool_available: bool = True
    # False when this call's tool list does not include ``enter``. The
    # active-skill prompt must not tell the model to call a tool it was
    # not offered. Off after a knowledge search, where block ids stay on
    # ``activate``.
    enter_tool_available: bool = False
    # Earlier values ``set_memory`` offers as arguments this turn, and the unset
    # fields it also offers. The trailing memory notice names each earlier value
    # by its argument, so a correction does not change the system message.
    correctable_memory_items: Sequence[CorrectableMemoryItem] = ()
    settable_field_names: Tuple[str, ...] = ()
    # An answer from the knowledge base was just sent and the turn goes on with
    # the active skill. Adds the note that sends the model back to the skill.
    knowledge_answered: bool = False
    # Clock for this call's date line. ``None`` reads the real time.
    now: Optional[datetime] = None


class PromptConstructor:
    """Builds LLM chat messages for one engine turn.

    Entry points assemble a system message, conversation history, and the
    current user turn for normal, rephrase, and memory-extraction calls.

    Budget contract: :meth:`build_messages` does **not** trim — the orchestrator
    is the single point that enforces :func:`trim_history_to_budget` after
    rebuilding history (including tool replay) from the tracker.
    Dedicated follow-up calls add a protected instruction suffix and trim
    themselves.
    """

    def build_messages(self, context: PromptContext) -> List[LlmMessage]:
        """Build system, history, and current-user messages for one LLM request.

        Returns the assembled messages untrimmed; the caller enforces the
        prompt token budget after rebuilding history from the tracker (see
        the budget contract in the class docstring).

        Turn-scoped system notes are placed before same-turn tool replay so they
        are not read as a new request after tools that already ran. The current
        date and time always comes first, followed by the memory notice, the
        skipped-collect reminder, the canned-utter reminder, and the button-stored
        instruction, when each applies.
        The memory notice is a note, not part of the system message, because its
        values change as fields are filled and would drop the cached history after
        them. The knowledge-answered note is the exception: it refers to the answer
        that closes the replay, so it comes last.
        """
        active = active_skill_view_for(context)
        messages = self._assemble_messages(
            context, render_system_prompt(context, active)
        )
        turn_notes: List[LlmMessage] = [
            llm_message(ROLE_SYSTEM, datetime_notice(context.now))
        ]
        memory = render_memory_notice(context, active)
        if memory:
            turn_notes.append(llm_message(ROLE_SYSTEM, memory))
        reminder = skipped_collect_reminder(context.skipped_collects)
        if reminder:
            turn_notes.append(llm_message(ROLE_SYSTEM, reminder))
        if canned_utter_delivered_this_turn(context.tracker):
            turn_notes.append(llm_message(ROLE_SYSTEM, canned_utter_reminder()))
        written_key = context.turn.set_memory_button_written_key
        if written_key:
            turn_notes.append(
                llm_message(
                    ROLE_SYSTEM,
                    set_memory_button_stored_instruction(written_key),
                )
            )
        messages = insert_messages_before_trailing_tool_replay(messages, turn_notes)
        if context.knowledge_answered:
            # Unlike the notes above, this one refers to the answer that closes
            # the replay, so it must come after it rather than before the tools.
            messages = [
                *messages,
                llm_message(
                    ROLE_SYSTEM,
                    knowledge_answered_note(listen_available=context.listen_available),
                ),
            ]
        return messages

    def build_rephrase_messages(
        self, context: PromptContext, text_to_rephrase: str
    ) -> List[LlmMessage]:
        """Build a message list that instructs the LLM to rephrase *text_to_rephrase*.

        A minimal system prompt (persona, rules, channel rules — no skills or
        tools) plus the standard conversation history, followed by a final
        message carrying the rephrasing instruction.  That message is a system
        message, or a user message when the history has no user message (see
        ``_instruction_message``).  Callers must suppress tools for this call
        (rephrase mode — no tool calls allowed).
        """
        messages = self._assemble_messages(
            context, build_rephrase_system_prompt(context)
        )
        instruction = render_template(
            REPHRASE_INSTRUCTION_TEMPLATE, text=text_to_rephrase
        )
        # Budget is applied AFTER appending the instruction so the trim accounts
        # for it (the instruction sits in the protected suffix and is kept).
        return self._trimmed_to_budget(
            [*messages, self._instruction_message(messages, instruction)], context
        )

    def build_confirm_rephrase_messages(
        self,
        context: PromptContext,
        text_to_rephrase: str,
        *,
        field_name: str,
        value: object,
        field_description: Optional[str] = None,
    ) -> List[LlmMessage]:
        """Build messages for a filled collect confirmation-rephrase call."""
        field_label = field_description or field_name
        value_display = _format_confirm_rephrase_value(value)
        messages = self._assemble_messages(
            context, build_rephrase_system_prompt(context)
        )
        instruction = render_template(
            CONFIRM_REPHRASE_INSTRUCTION_TEMPLATE,
            field_label=field_label,
            value_display=value_display,
            text=text_to_rephrase,
        )
        return self._trimmed_to_budget(
            [*messages, self._instruction_message(messages, instruction)], context
        )

    @staticmethod
    def _instruction_message(
        messages: List[LlmMessage], instruction: str
    ) -> LlmMessage:
        """Rephrase instruction is a user message when the history has no user message.

        Session start drops the opener, so the request would hold only system
        messages, which Bedrock and Anthropic reject. With a user message already
        present the instruction stays a system message, as it always was.
        """
        has_user_message = any(
            message.get(KEY_ROLE) == ROLE_USER for message in messages
        )
        return llm_message(ROLE_SYSTEM if has_user_message else ROLE_USER, instruction)

    def _assemble_messages(
        self, context: PromptContext, system_content: str
    ) -> List[LlmMessage]:
        """System message plus conversation history and the current user turn."""
        messages: List[LlmMessage] = [llm_message(ROLE_SYSTEM, system_content)]
        history = conversation_messages_from_tracker(
            context.tracker, max_utterances=context.max_utterances
        )
        current_turn_user_already_present = False
        insert_at = history.user_insert_at
        if context.turn.suppress_llm_user_message:
            # History may already show this turn as prompt text (usually a
            # button title) before same-turn tool replay. Three cases:
            # 1. history_user_text == llm_user_message → leave it; omit +
            #    re-append would move it after the tools.
            # 2. history has text, llm_user_message is None → omit (e.g.
            #    session start should not show the title).
            # 3. they differ → omit history text so append can insert
            #    llm_user_message before trailing tools.
            # A confirmation tap is already omitted from history.
            history_user_text = prompt_text_for_user_utterance(
                context.turn.text, context.turn.metadata
            )
            llm_user_message = context.turn.llm_user_message
            if history_user_text and history_user_text == llm_user_message:
                current_turn_user_already_present = True
                insert_at = None
            elif history_user_text:
                history = omit_trailing_user_text(history, history_user_text)
                insert_at = history.user_insert_at
        else:
            current_turn_user_already_present = (
                history.latest_user_text == context.turn.text
            )
            if current_turn_user_already_present:
                insert_at = None
        prefix_len = len(messages)
        messages.extend(history.messages)
        absolute_insert_at = None if insert_at is None else prefix_len + insert_at
        return append_current_user_message(
            messages,
            context.turn,
            current_turn_user_already_present=current_turn_user_already_present,
            insert_at=absolute_insert_at,
        )

    @staticmethod
    def _trimmed_to_budget(
        messages: List[LlmMessage], context: PromptContext
    ) -> List[LlmMessage]:
        """Trim a rephrase prompt using the resolved rephrase config.

        Only the two rephrase builders call this. The main turn trims
        separately. An unset rephrase group uses the orchestrator config.
        Load copies ``orchestrator.max_prompt_tokens`` onto the rephrase
        config, replacing a budget on the group, so both calls share one
        budget. The tokenizer name is the rephrase model's when that group
        is set.
        """
        bootstrap = context.bootstrap
        config = (
            bootstrap.rephrase_llm
            if bootstrap.rephrase_llm is not None
            else bootstrap.llm
        )
        return trim_history_to_budget(
            messages,
            max_tokens=resolve_max_prompt_tokens(config),
            model_name=resolve_llm_model_name(config),
        )


def _format_confirm_rephrase_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value == PII_SET_PLACEHOLDER:
        return PII_SET_PLACEHOLDER
    return render_memory_value(value)
