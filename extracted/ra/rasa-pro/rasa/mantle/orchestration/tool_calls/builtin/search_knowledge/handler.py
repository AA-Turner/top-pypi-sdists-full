"""Built-in ``search_knowledge`` tool handler and continuation check."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import structlog

from rasa.core.information_retrieval import InformationRetrieval, SearchResultList
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
)
from rasa.mantle.hooks.exceptions import HookExecutionError
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.orchestration.hooks import (
    apply_knowledge_query_hooks,
    apply_knowledge_results_hooks,
)
from rasa.mantle.orchestration.hooks.knowledge_results import passages_from_results
from rasa.mantle.orchestration.tool_calls.builtin.search_knowledge.sources import (
    search_knowledge_sources,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill_utils import lifecycle_skill_id_for_frame
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.tracing.engine_token_usage import (
    CALL_TYPE_KNOWLEDGE_EMBEDDING,
    bind_engine_call_type,
)

structlogger = structlog.get_logger()

NO_KNOWLEDGE_FOUND_NOTE = "No relevant knowledge found for the query."
EMPTY_QUERY_NOTE = "Provide a non-empty search query."


class SearchKnowledgeHandler:
    """Handle ``search_knowledge`` tool calls and post-answer continuation checks.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators (and
    callbacks only when a later handler must call back into executor-owned
    behaviour). No back-reference to ``SkillExecutor``.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        hooks: HookRegistry,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._hooks = hooks

    async def dispatch(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> str:
        """Retrieve for a ``search_knowledge`` call.

        Queries the packaged references index and every knowledge store
        connected at agent load. Returns the merged hits as a JSON tool
        message. One source failing degrades to an empty contribution rather
        than raising: knowledge search runs on the message path, which must
        never crash the turn.

        Knowledge hooks run after the empty-query guard and around the
        search: ``modify_knowledge_query`` may rewrite the query (fail-closed
        on crash) and runs once; ``modify_knowledge_results`` may filter or
        reorder the merged passages (fail-open on crash) and runs once.
        Neither point accepts intentional control signals.

        Args:
            tool_args: Tool arguments from the model. ``query`` is the search
                text; other keys are ignored.
            tracker_handle: Active turn's tracker handle (index, stores, stack).

        Returns:
            JSON tool result string: either ``{"results": [...]}``, a note
            payload for empty/malformed queries, or an engine-refusal error
            when no knowledge source is configured.
        """
        # TODO(ENG-2981): two sources of truth for "is knowledge available" —
        # the schema gate reads knowledge_base_configured on the bootstrap
        # while dispatch reads the index and stores copied onto model_context.
        # They agree today (both derive from the same AgentBootstrap). The
        # boolean is "index or connected stores". The retriever registry in
        # ENG-2981 should reconcile them so "offered" and "dispatchable"
        # cannot drift.
        index: Optional[InformationRetrieval] = (
            tracker_handle.model_context.references_index
        )
        stores = tuple(tracker_handle.model_context.knowledge_stores)
        if index is None and not stores:
            # Defensive: the tool is only offered when a source is present, so
            # a call without one means a knowledge base is not configured.
            return format_engine_refusal_as_json("No knowledge base is configured.")

        query = str(tool_args.get("query", "")).strip()
        if not query:
            return _search_result_note(EMPTY_QUERY_NOTE)

        try:
            query = await apply_knowledge_query_hooks(self._hooks, query)
        except HookExecutionError:
            # Fail-closed: do not search with the unprotected query.
            return _search_result_note(NO_KNOWLEDGE_FOUND_NOTE)

        query = query.strip()
        if not query:
            return _search_result_note(EMPTY_QUERY_NOTE)

        with bind_engine_call_type(CALL_TYPE_KNOWLEDGE_EMBEDDING):
            results = await search_knowledge_sources(
                query=query, index=index, stores=stores
            )

        results = await apply_knowledge_results_hooks(
            self._hooks,
            query=query,
            results=results,
        )

        structlogger.debug(
            "mantle.search_knowledge.retrieved",
            result_count=len(results.results),
        )
        return _format_search_results(results)

    def skill_continues_after_knowledge_answer(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Whether a skill is active and should carry on after a knowledge answer.

        Stack/lifecycle policy co-located here because only the knowledge path
        uses it today; a later lifecycle split can move it if other callers appear.

        ``True`` only for a ``REGULAR`` or ``CALL`` non-default active frame
        without a pending tool confirmation. ``False`` in routing mode (no active
        frame), for an already-``INTERRUPT`` frame, or for a lifecycle default
        (including the resume prompt itself).

        Args:
            tracker_handle: Active turn's tracker handle (stack and pending
                confirmation).

        Returns:
            ``True`` when the active skill should continue after the knowledge
            answer; otherwise ``False``.
        """
        frame = tracker_handle.active_frame
        return (
            frame is not None
            and frame.frame_type
            in (MantleStackFrameType.REGULAR, MantleStackFrameType.CALL)
            and lifecycle_skill_id_for_frame(self._skill_catalog, frame) is None
            and tracker_handle.pending_tool_confirmation_for_active_frame() is None
        )


def _search_result_note(note: str) -> str:
    """Serialise an empty knowledge result with an explanatory *note*.

    A ``note`` (not an ``error`` payload) so the turn is not flagged as failed
    and the model can decide how to respond. The message distinguishes a genuine
    empty retrieval from a malformed call (e.g. an empty query).
    """
    return json.dumps({"results": [], "note": note})


def _format_search_results(results: SearchResultList) -> str:
    """Serialise retrieved knowledge for the LLM as a JSON tool result.

    Each chunk carries its text plus the ``scope`` (``"global"`` or the owning
    skill id) and per-file ``source`` from the reference index. An empty result
    set returns the "no knowledge found" note.
    """
    if not results.results:
        return _search_result_note(NO_KNOWLEDGE_FOUND_NOTE)
    # Same public passage fields as knowledge-results hooks (without score).
    return json.dumps(
        {
            "results": passages_from_results(results, include_score=False),
        }
    )
