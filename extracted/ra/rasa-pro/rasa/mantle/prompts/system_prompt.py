"""Assemble the system prompt from template sections.

Section order favours prompt-prefix caching: deploy-stable sections first
(persona/rules, general rules, channel rules, current turn, acknowledgement), then
episode-stable framework sections (lifecycle tools, optional out-of-scope
handling), then turn-local skill or routing content and any pending tool
confirmation. The date and time and the memory listings are not in this prompt:
the constructor places them after the history, because they change as values
are filled. The prompt is rebuilt from
the live tracker every orchestrator iteration, so tool availability and phase
position always reflect current state.

State derivation lives in :mod:`rasa.mantle.prompts.state`; this module
only orders the sections and feeds the views into the templates.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence

from rasa.mantle.builtin_skills import (
    BUILTIN_COMPLETED,
    BUILTIN_CONTINUE_INTERRUPTED,
)
from rasa.mantle.config.agent_spec import AgentSpec, resolve_ack_enabled
from rasa.mantle.config.builtin_tool_constraints import (
    builtin_tool_enabled,
    knowledge_base_configured,
    knowledge_search_offered,
)
from rasa.mantle.llm.tool_names import TOOL_CANCEL, TOOL_CANNOT_HELP, TOOL_COMPLETE
from rasa.mantle.memory.correctable import (
    correctable_set_memory_item_arguments,
)
from rasa.mantle.prompts import state
from rasa.mantle.prompts.memory_lines import (
    format_correctable_prompt_lines,
    format_memory_prompt_lines,
    partition_prompt_memory_entries,
)
from rasa.mantle.prompts.messages import (
    KEY_ROLE,
    LlmMessage,
    is_tool_run_event,
    llm_message,
)
from rasa.mantle.prompts.renderer import join_sections, render_template
from rasa.mantle.prompts.templates import (
    ACK_DEFAULT_EXAMPLES_TEMPLATE,
    ACK_REMINDER_TEMPLATE,
    ACKNOWLEDGEMENT_TEMPLATE,
    ACTIVE_SKILL_TEMPLATE,
    AGENT_HEADER_TEMPLATE,
    CANNED_UTTER_NOTICE_TEMPLATE,
    CHANNEL_RULES_TEMPLATE,
    CURRENT_DATETIME_TEMPLATE,
    CURRENT_TURN_TEMPLATE,
    GENERAL_RULES_TEMPLATE,
    KNOWLEDGE_ANSWERED_NOTE_TEMPLATE,
    KNOWLEDGE_ANSWERING_TEMPLATE,
    LIFECYCLE_TOOLS_TEMPLATE,
    MEMORY_TEMPLATE,
    PENDING_TOOL_CONFIRMATION_TEMPLATE,
    PROJECT_TEMPLATE,
    REPHRASE_TASK_TEMPLATE,
    ROUTING_CATALOG_TEMPLATE,
    SCOPE_HANDLING_TEMPLATE,
    SKIPPED_COLLECT_NOTICE_TEMPLATE,
)
from rasa.mantle.skills.complete_offer import should_offer_complete
from rasa.mantle.skills.skill_retrieval import apply_allowed_target_ids
from rasa.mantle.turn_context.skipped_collects import SkippedCollectView
from rasa.shared.constants import ROLE_SYSTEM, ROLE_USER
from rasa.shared.core.events import BotUttered, UserUttered

if TYPE_CHECKING:
    from rasa.mantle.memory.correctable import CorrectableMemoryItem
    from rasa.mantle.prompts.constructor import PromptContext
    from rasa.mantle.skills.skill import Skill
    from rasa.shared.core.trackers import DialogueStateTracker

_DATETIME_FORMAT = "%Y-%m-%d %H:%M"


def inject_additional_system_prompt(
    messages: List[LlmMessage], content: str
) -> List[LlmMessage]:
    """Insert a system message right after the last user message.

    Returns *messages* unchanged when *content* is empty/whitespace or there
    is no user message to anchor after. Callers build the reminder text; this
    helper only decides placement so the model reads it immediately before
    responding.
    """
    if not content.strip():
        return messages

    last_user_index = next(
        (
            index
            for index in range(len(messages) - 1, -1, -1)
            if messages[index].get(KEY_ROLE) == ROLE_USER
        ),
        None,
    )
    if last_user_index is None:
        return messages

    insert_at = last_user_index + 1
    return [
        *messages[:insert_at],
        llm_message(ROLE_SYSTEM, content),
        *messages[insert_at:],
    ]


def inject_ack_reminder(
    messages: List[LlmMessage], agent: AgentSpec
) -> List[LlmMessage]:
    """Insert a short ack reminder right after the last user message.

    Mirrors the POC ``inject_ack_reminder``: a system message reinforcing the
    tool-call acknowledgement is placed immediately after the user's request so
    it is the last thing the model reads before responding.  Returns *messages*
    unchanged when there is no user message.  The caller decides when to apply
    this (first LLM iteration only, acknowledgement enabled, no active collect
    step — the ack rule otherwise competes with collect prompting).
    """
    reminder = agent.fillers.reminder.strip() or render_template(ACK_REMINDER_TEMPLATE)
    return inject_additional_system_prompt(messages, reminder)


def skipped_collect_reminder(
    skipped_collects: Sequence[SkippedCollectView],
) -> str:
    """Same-turn reminder that collects were skipped because they are already set.

    Empty when nothing was skipped. Callers append this after history so it
    sits after in-turn tool results. The active-skill section embeds the same
    template text when a skill is on the stack.
    """
    if not skipped_collects:
        return ""
    return render_template(
        SKIPPED_COLLECT_NOTICE_TEMPLATE, skipped_collects=skipped_collects
    )


def canned_utter_reminder() -> str:
    """Return the reminder that prevents repeating a delivered canned reply."""
    return render_template(CANNED_UTTER_NOTICE_TEMPLATE)


def knowledge_answered_note(*, listen_available: bool) -> str:
    """Return the note that sends the next iteration back to the skill after an answer.

    Sent as a trailing system message rather than part of the system prompt so
    the cached prompt prefix stays intact. *listen_available* gates the
    ``listen`` hint, since naming a tool the model was not offered would
    invite a refused call.
    """
    return render_template(
        KNOWLEDGE_ANSWERED_NOTE_TEMPLATE, listen_available=listen_available
    )


def active_skill_view_for(context: "PromptContext") -> Optional[state.ActiveSkillView]:
    """The active-skill view for this prompt build, or ``None`` in routing mode.

    Callers building more than one section from it pass the same result to
    :func:`render_system_prompt` and :func:`render_memory_notice`, so the
    tracker is read once per iteration.
    """
    return state.active_skill_view(
        context.tracker,
        context.bootstrap.skill_catalog,
        context.memory_values,
        memory_cleared_by_correction=context.memory_cleared_by_correction,
        memory_entries=context.memory_entries,
        pending_tool_confirmation=context.pending_tool_confirmation,
        skipped_collects=context.skipped_collects,
        engine_repeats_question=context.engine_repeats_question,
        correctable_memory_keys=frozenset(
            item.memory_key for item in _named_correctable_items(context).values()
        ),
    )


def build_system_prompt(context: "PromptContext") -> str:
    """Build the full per-iteration system prompt on its own.

    Reads the active-skill view itself. :class:`PromptConstructor` builds the
    system message and the memory notice together, so it calls
    :func:`render_system_prompt` with one shared view instead. This entry point
    is for callers that need only the system prompt.

    Args:
        context: Per-iteration prompt inputs (live tracker, bootstrap, current
            turn incl. channel modality).
    """
    return render_system_prompt(context, active_skill_view_for(context))


def render_system_prompt(
    context: "PromptContext",
    active: Optional[state.ActiveSkillView],
) -> str:
    """Render the system prompt around an already-built active-skill view.

    Args:
        context: Per-iteration prompt inputs.
        active: Result of :func:`active_skill_view_for` for the same context.
    """
    agent = context.bootstrap.agent
    catalog = context.bootstrap.skill_catalog
    active_target_id = state.active_target_id(context.tracker)
    paused_block_ids = state.paused_ordered_block_target_ids(context.tracker, catalog)
    activate_available = context.activate_tool_available and bool(
        apply_allowed_target_ids(
            catalog.get_startable_candidate_target_ids(
                context.memory_values,
                active_target_id=active_target_id,
                paused_block_ids=paused_block_ids,
            ),
            context.allowed_target_ids,
        )
    )

    sections: List[str] = [
        _persona_rules_section(agent),
        render_template(GENERAL_RULES_TEMPLATE),
        _channel_rules_section(agent, context.turn.is_voice),
    ]
    # Only once this turn already has agent output: later calls must treat this
    # turn's earlier agent messages (e.g. a pre-tool filler) as delivered.
    if _turn_has_agent_output(context.tracker):
        sections.append(render_template(CURRENT_TURN_TEMPLATE))
    # First LLM call only. Later iterations omit it so the model is not told
    # to acknowledge again mid-turn.
    ack_enabled = (
        resolve_ack_enabled(agent.fillers, is_voice=context.turn.is_voice)
        and context.is_first_llm_iteration
    )
    if ack_enabled:
        sections.append(_acknowledgement_section(agent))
    constraints = agent.orchestrator.tool_constraints
    # When search_knowledge is offered the prompt steers informational questions
    # to it (and away from the unsupported-request handler).
    knowledge_available = knowledge_search_offered(
        constraints, knowledge_base_configured(context.bootstrap)
    )
    # Mirror the cannot_help tool gate in the offer builder: with a knowledge
    # base configured the tool is withheld until a search has run this turn (so
    # the model cannot decline before the context is possibly complete); with no
    # knowledge base it is offered from the first round. All cannot_help guidance
    # must track this flag so the prompt never advertises a tool that is not
    # currently offered.
    cannot_help_offered = builtin_tool_enabled(constraints, TOOL_CANNOT_HELP) and (
        context.knowledge_searched or not knowledge_available
    )
    # After a knowledge search this turn the lifecycle tools are trimmed to
    # activate + search_knowledge (see the offer tool builder), so suppress the
    # complete / cancel guidance to match the offered tool set.
    has_active_skill = active is not None and not context.knowledge_searched
    complete_available = (
        has_active_skill
        and should_offer_complete(catalog, active_target_id)
        and builtin_tool_enabled(constraints, TOOL_COMPLETE)
    )
    cancel_available = has_active_skill and builtin_tool_enabled(
        constraints, TOOL_CANCEL
    )
    sections.append(
        _lifecycle_tools_section(
            context,
            has_active_skill,
            knowledge_available,
            cannot_help_offered,
            activate_available,
            complete_available,
            cancel_available,
            context.set_memory_available,
            active_collect_field=(
                active.collect_task.field_name
                if active is not None and active.collect_task is not None
                else None
            ),
        )
    )

    # The scope_handling section is static cannot_help guidance, so it renders
    # only when the handler is not already active (see should_render_scope_handling)
    # and while the tool is actually offered — suppressed when cannot_help is
    # withheld (KB configured, no search yet this turn).
    if (
        state.should_render_scope_handling(
            catalog, state.active_target_id(context.tracker)
        )
        and cannot_help_offered
    ):
        sections.append(
            render_template(
                SCOPE_HANDLING_TEMPLATE,
                knowledge_available=knowledge_available,
            )
        )

    if active is not None:
        # Once search_knowledge has run this turn, render the compact
        # answer-from-knowledge section instead of the full active-skill section,
        # so the grounded answer does not also re-drive the skill's steps.
        active_skill_template = (
            KNOWLEDGE_ANSWERING_TEMPLATE
            if context.knowledge_searched
            else ACTIVE_SKILL_TEMPLATE
        )
        sections.append(
            render_template(
                active_skill_template,
                skill=active,
                skipped_collect_notice=skipped_collect_reminder(
                    active.skipped_collects
                ),
                set_memory_available=context.set_memory_available,
                enter_available=context.enter_tool_available,
                resume_target_id=_resume_target_id(context),
            )
        )
    else:
        sections.append(_routing_catalog_section(context, agent))

    # Advertise resolve whenever the tool is offered (mirrors the offer builder).
    # Kept outside the knowledge-answering swap so a clarifying search during
    # requires_confirmation does not strand the pending gate.
    if context.pending_tool_confirmation is not None:
        sections.append(
            render_template(
                PENDING_TOOL_CONFIRMATION_TEMPLATE,
                pending_tool_confirmation=context.pending_tool_confirmation,
            )
        )

    return join_sections(sections)


def memory_notice(context: "PromptContext") -> str:
    """Skill and project memory listings, then the correctable earlier values.

    Empty when nothing is set. Callers append it after the history. A listing
    inside the system message changes as values are filled, which drops the
    cached history. Skill instructions and ``@memory`` substitution stay in
    the system message. Skill lines are omitted during a knowledge answer,
    matching the compact section that replaces the active skill then.

    Reads the active-skill view itself. :class:`PromptConstructor` builds the
    system message and this notice together, so it calls
    :func:`render_memory_notice` with one shared view instead. This entry point
    is for callers that need only the notice.
    """
    return render_memory_notice(context, active_skill_view_for(context))


def render_memory_notice(
    context: "PromptContext", active: Optional[state.ActiveSkillView]
) -> str:
    """Render :func:`memory_notice` around an already-built active-skill view.

    Args:
        context: Per-iteration prompt inputs.
        active: Result of :func:`active_skill_view_for` for the same context.
    """
    sections = list(_project_section(context))
    memory_section = _memory_section(context, active)
    if memory_section:
        sections.append(memory_section)
    return join_sections(sections)


def _named_correctable_items(
    context: "PromptContext",
) -> Dict[str, "CorrectableMemoryItem"]:
    """Earlier values ``set_memory`` can change this call, by argument name.

    Empty when ``set_memory`` is not offered: a knowledge answer drops it, and
    no earlier value is correctable. Names follow the same mapping the tool
    schema uses, so each name is one the dispatcher accepts.
    """
    if context.knowledge_searched or not context.correctable_memory_items:
        return {}
    return correctable_set_memory_item_arguments(
        context.correctable_memory_items,
        _owning_skill_id(context),
        set(context.settable_field_names),
    )


def _owning_skill_id(context: "PromptContext") -> Optional[str]:
    """Skill that owns the active target, as the tool builder resolves it."""
    active_target_id = state.active_target_id(context.tracker)
    if not active_target_id:
        return None
    owning = context.bootstrap.skill_catalog.owning_skill_for_target_id(
        active_target_id
    )
    return owning.id if owning is not None else None


def _resume_target_id(context: "PromptContext") -> Optional[str]:
    """Return the skill id ``activate`` resumes after a knowledge search, if offered.

    ``activate`` lists skill ids only, so a live block resumes by its skill id.
    """
    if not context.knowledge_searched or not context.activate_tool_available:
        return None
    if context.active_target is None:
        return None
    owning = context.bootstrap.skill_catalog.owning_skill_for_target_id(
        context.active_target.target_id
    )
    return owning.id if owning is not None else context.active_target.target_id


def build_rephrase_system_prompt(context: "PromptContext") -> str:
    """Build the minimal system prompt for a rephrase-only LLM call.

    Persona and channel rules keep the rewording on-brand; skill state, tools,
    and acknowledgement are omitted because no tool calls are allowed in
    rephrase mode.
    """
    agent = context.bootstrap.agent
    sections = [
        _persona_rules_section(agent),
        render_template(REPHRASE_TASK_TEMPLATE),
        _channel_rules_section(agent, context.turn.is_voice),
        datetime_notice(context.now),
    ]
    return join_sections(sections)


def _persona_rules_section(agent: AgentSpec) -> str:
    return render_template(
        AGENT_HEADER_TEMPLATE,
        persona=agent.persona.strip(),
        rules=agent.rules,
    )


def datetime_notice(now: Optional[datetime]) -> str:
    """Date and minute for this call.

    The main prompt carries it as a message after the history, because the
    minute changes while a conversation is open. The rephrase prompt keeps it
    in its system message.
    """
    current_datetime = (now or datetime.now()).strftime(_DATETIME_FORMAT)
    return render_template(
        CURRENT_DATETIME_TEMPLATE,
        current_datetime=current_datetime,
    )


def _project_section(context: "PromptContext") -> List[str]:
    """Render ``### Project Memory`` when any project field is set.

    Skill-scoped entries are ignored here. ``memory_notice`` appends this
    section after the history. Unset and empty project maps produce no
    section.

    Args:
        context: Per-iteration prompt inputs, including ``memory_entries``.

    Returns:
        A one-element list with the rendered section, or an empty list when
        no project field has a value.
    """
    project_entries, _skill_entries = partition_prompt_memory_entries(
        context.memory_entries
    )
    project_lines = format_memory_prompt_lines(project_entries)
    if not project_lines:
        return []
    return [render_template(PROJECT_TEMPLATE, project_lines=project_lines)]


def _memory_section(
    context: "PromptContext", active: Optional[state.ActiveSkillView]
) -> str:
    """Render ``### Memory:`` with set values and correctable values, or "".

    Set values come from the active-skill view, which leaves out the
    correctable entries. Those are listed once, with their ``set_memory``
    argument names, so each value appears in exactly one list. Omitted while a
    knowledge answer replaces the active-skill section, and when neither list
    has a line.
    """
    if context.knowledge_searched:
        return ""
    set_lines = active.memory_lines if active is not None else ()
    correctable_lines = format_correctable_prompt_lines(
        _named_correctable_items(context)
    )
    if not set_lines and not correctable_lines:
        return ""
    return render_template(
        MEMORY_TEMPLATE,
        memory_lines=set_lines,
        correctable_lines=correctable_lines,
    )


def _channel_rules_section(agent: AgentSpec, is_voice: bool) -> str:
    return render_template(
        CHANNEL_RULES_TEMPLATE,
        is_voice=is_voice,
        voice_rules=agent.orchestrator.voice_rules.strip(),
        text_rules=agent.orchestrator.text_rules.strip(),
    )


def _acknowledgement_section(agent: AgentSpec) -> str:
    ack_rule = agent.fillers.instructions.strip()
    default_ack_examples = (
        render_template(ACK_DEFAULT_EXAMPLES_TEMPLATE) if not ack_rule else ""
    )
    return render_template(
        ACKNOWLEDGEMENT_TEMPLATE,
        ack_rule=ack_rule,
        ack_examples=agent.fillers.examples,
        default_ack_examples=default_ack_examples,
    )


_CONTINUE_COLLECT_FIELD = "wants_to_continue"


def _lifecycle_tool_rules_has_content(
    *,
    has_active_skill: bool,
    complete_available: bool,
    cancel_available: bool,
    set_memory_available: bool,
    resume_prompt_open: bool,
    wrap_up_prompt_open: bool,
    referenced_skills: Sequence[Any],
    activate_available: bool,
    other_skills: Sequence[Any],
) -> bool:
    if has_active_skill and (complete_available or cancel_available):
        return True
    if (
        has_active_skill
        and set_memory_available
        and (resume_prompt_open or wrap_up_prompt_open)
    ):
        return True
    if has_active_skill and referenced_skills and activate_available:
        return True
    if activate_available and other_skills:
        return True
    return False


def _lifecycle_tools_section(
    context: "PromptContext",
    has_active_skill: bool,
    knowledge_available: bool,
    cannot_help_available: bool,
    activate_available: bool,
    complete_available: bool,
    cancel_available: bool,
    set_memory_available: bool,
    active_collect_field: Optional[str] = None,
) -> str:
    catalog = context.bootstrap.skill_catalog
    active_target_id = state.active_target_id(context.tracker)
    active_skill = (
        catalog.owning_skill_for_target_id(active_target_id)
        if active_target_id
        else None
    )
    active_skill_id = active_skill.id if active_skill else None
    memory = context.memory_values
    referenced = state.referenced_targets(
        catalog,
        memory,
        active_skill_id=active_skill_id,
        allowed_target_ids=context.allowed_target_ids,
    )
    # With no active skill the routing catalogue already lists every skill.
    others = (
        state.other_targets(
            catalog,
            active_target_id,
            memory,
            exclude_target_ids={entry.skill_id for entry in referenced},
            allowed_target_ids=context.allowed_target_ids,
        )
        if active_target_id
        else ()
    )
    resume_prompt_open = active_skill_id == BUILTIN_CONTINUE_INTERRUPTED
    wrap_up_prompt_open = (
        active_skill_id == BUILTIN_COMPLETED
        and active_collect_field == _CONTINUE_COLLECT_FIELD
    )
    return render_template(
        LIFECYCLE_TOOLS_TEMPLATE,
        has_active_skill=has_active_skill,
        complete_available=complete_available,
        cancel_available=cancel_available,
        referenced_skills=referenced,
        other_skills=others,
        knowledge_available=knowledge_available,
        knowledge_answering_instructions=_knowledge_answering_instructions(
            context.bootstrap.agent, active_skill
        ),
        cannot_help_available=cannot_help_available,
        activate_available=activate_available,
        set_memory_available=set_memory_available,
        resume_prompt_open=resume_prompt_open,
        wrap_up_prompt_open=wrap_up_prompt_open,
        tool_rules_has_content=_lifecycle_tool_rules_has_content(
            has_active_skill=has_active_skill,
            complete_available=complete_available,
            cancel_available=cancel_available,
            set_memory_available=set_memory_available,
            resume_prompt_open=resume_prompt_open,
            wrap_up_prompt_open=wrap_up_prompt_open,
            referenced_skills=referenced,
            activate_available=activate_available,
            other_skills=others,
        ),
    )


def _turn_has_agent_output(tracker: Optional["DialogueStateTracker"]) -> bool:
    """Whether an agent message or tool result follows the latest user message."""
    if tracker is None:
        return False
    for event in reversed(tracker.events):
        if isinstance(event, UserUttered):
            return False
        if isinstance(event, BotUttered) or is_tool_run_event(event):
            return True
    return False


def _knowledge_answering_instructions(
    agent: AgentSpec, active_skill: Optional["Skill"]
) -> str:
    """Return answering text for the paragraph after the search bullet.

    An active skill's text replaces the agent's. Empty when both are blank,
    so the built-in instruction in the bullet is the only how-guidance.
    """
    if active_skill is not None and active_skill.knowledge_answering_instructions:
        skill_text = active_skill.knowledge_answering_instructions.strip()
        if skill_text:
            return skill_text
    return agent.knowledge_answering.instructions.strip()


def _routing_catalog_section(
    context: "PromptContext",
    agent: AgentSpec,
) -> str:
    catalog_view = state.routing_catalog_view(
        context.bootstrap.skill_catalog,
        agent,
        context.memory_values,
        allowed_target_ids=context.allowed_target_ids,
    )
    return render_template(
        ROUTING_CATALOG_TEMPLATE,
        routable_skills=catalog_view.routable_skills,
        before_end=catalog_view.before_end,
        routing_no_active=catalog_view.routing_no_active,
    )
