"""Reads memory values and resolves response names for the active skill."""

from __future__ import annotations

from collections.abc import Callable
from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
)

import structlog

from rasa.mantle.content.responses import (
    ResponseButton,
    copy_custom_object,
)
from rasa.mantle.memory.field import (
    MemoryEntry,
)
from rasa.mantle.orchestration.memory_utils import (
    omit_confirmation_payload_buttons,
    resolve_response_buttons,
    substitute_custom_payload,
    substitute_memory_placeholders,
)
from rasa.mantle.orchestration.turn_result import (
    NaturalRephrase,
    ResolvedUtterance,
)
from rasa.mantle.state.tracker_handle import TrackerHandle

if TYPE_CHECKING:
    from rasa.mantle.content.responses import ResponseRegistry
    from rasa.mantle.orchestration.lifecycle.ask_before_filling import AskBeforeFilling
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


class MemoryView:
    """Read-only memory and response-name view for the active skill.

    Leaf collaborator (no sibling dependencies) used by step lookup,
    collect decisions, and precondition resolution to inspect schema-scoped
    memory values and response variants.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        ask_before_filling: AskBeforeFilling,
        response_registry: ResponseRegistry,
        is_confirmation_question: Callable[[str | None], bool],
    ) -> None:
        self._skill_catalog = skill_catalog
        self._ask_before_filling = ask_before_filling
        self._response_registry = response_registry
        self._is_confirmation_question = is_confirmation_question

    def current_memory_values(self, tracker_handle: TrackerHandle) -> Dict[str, Any]:
        """Return current memory values keyed by fully-qualified slot name.

        Resolved through :meth:`current_memory_entries` so condition evaluation,
        tool gating, and routing all operate on the canonical
        ``session.skill_id.entry`` form. Unconfirmed ``ask_before_filling``
        values are ``None`` here — see :meth:`current_memory_entries`.

        Public so the orchestrator builds prompt-time tool/target gating from the
        same schema-scoped view used here at dispatch time; otherwise the two
        paths can disagree on a ``session.*`` expression.

        Also holds the ``agent.yml`` settings conditions can read as
        ``agent.<path>`` (see
        :attr:`~rasa.mantle.memory.manager.MemoryManager.agent_setting_values`).
        """
        values = {
            name: entry.value
            for name, entry in self.current_memory_entries(tracker_handle).items()
        }
        values.update(tracker_handle.memory.agent_setting_values)
        return values

    def current_memory_entries(
        self, tracker_handle: TrackerHandle
    ) -> Dict[str, MemoryEntry]:
        """Return current memory entries keyed by fully-qualified slot name.

        Resolved through :class:`~rasa.mantle.memory.manager.MemoryManager`
        (namespaced, schema-scoped). Each value is a
        :class:`~rasa.mantle.memory.field.MemoryEntry` pairing the field
        declaration with its runtime value — used for prompt population
        (``description`` / ``pii``) as well as value reads.

        An ``ask_before_filling`` memory item in the active block whose value
        was not written after its question is reported as unset here, so this
        block's tool gates and the memory listing do not treat it as answered.
        Other blocks of the skill see the stored value. Raw reads still go
        through ``memory.get``.

        Public so the orchestrator builds the active-skill memory listing from
        the same schema-scoped view used at dispatch time.
        """
        memory = tracker_handle.memory
        skill_id, _ = self.memory_scope(tracker_handle)
        entries = memory.read_all(skill_id)
        unconfirmed = self._ask_before_filling.unconfirmed_names(tracker_handle)
        if not unconfirmed:
            return entries
        return {
            name: (
                entry.model_copy(update={"value": None})
                if name in unconfirmed and entry.value is not None
                else entry
            )
            for name, entry in entries.items()
        }

    def resolve_response_name(
        self,
        response_name: str,
        tracker_handle: TrackerHandle,
        *,
        substitute_placeholders: bool = True,
    ) -> ResolvedUtterance:
        """Resolve a named response to text, rephrase, buttons, and custom JSON.

        Looks up *response_name* in the :class:`ResponseRegistry`, selects the
        matching variant via :meth:`ResponseRegistry.select_variant`, optionally
        substitutes memory placeholders in text, button titles/payloads, and
        string values inside ``custom``, fills omitted button payloads from the
        resolved title, and returns whether the variant requests LLM rephrasing.

        Pass ``substitute_placeholders=False`` when the caller must rewrite the
        template before memory substitution (for example filling a
        channel-supplied ``{button_title}`` so a real memory entry of that name
        cannot claim the placeholder). ``custom`` is then returned without
        placeholder substitution.

        When ``select_variant`` returns ``None`` — missing name, empty
        variants, or fail-closed CRV selection (every variant conditioned and
        none match / every condition raises
        :class:`~rasa.mantle.skills.conditions.ConditionEvaluationError`) —
        delivery uses the same pre-existing missing-name fallback: utter
        *response_name* as the template text with no rephrase, no buttons, and
        no ``custom`` object.
        """
        definition = self._response_registry.select_variant(
            response_name, self.current_memory_values(tracker_handle)
        )
        buttons: tuple[ResponseButton, ...]
        button_source: str | None
        variant_metadata: dict[str, Any]
        custom: dict[str, Any] | None
        if definition is None:
            structlogger.debug(
                "mantle.skill_executor.response.missing_definition",
                response_name=response_name,
            )
            template = response_name
            rephrase = None
            buttons = ()
            button_source = None
            variant_metadata = {}
            custom = None
        else:
            template = definition.text
            rephrase = NaturalRephrase() if definition.rephrase else None
            buttons = resolve_response_buttons(definition.buttons, tracker_handle)
            if not self._is_confirmation_question(response_name):
                buttons = omit_confirmation_payload_buttons(
                    buttons, response_name=response_name
                )
            button_source = definition.button_source
            variant_metadata = definition.metadata
            if definition.custom is None:
                custom = None
            elif substitute_placeholders:
                custom = substitute_custom_payload(definition.custom, tracker_handle)
            else:
                custom = copy_custom_object(definition.custom)
        structlogger.debug(
            "mantle.skill_executor.response.resolved",
            response_name=response_name,
            found=definition is not None,
            rephrase=rephrase is not None,
            button_count=len(buttons),
            has_custom=custom is not None,
        )
        text = (
            substitute_memory_placeholders(template, tracker_handle)
            if substitute_placeholders
            else template
        )
        return ResolvedUtterance(
            text=text,
            rephrase=rephrase,
            buttons=buttons,
            button_source=button_source,
            variant_metadata=variant_metadata,
            custom=custom,
        )

    @staticmethod
    def memory_scope(tracker_handle: TrackerHandle) -> tuple[str, str]:
        """Return ``(skill_id, target_id)`` to scope memory operations this turn.

        Thin wrapper over :meth:`TrackerHandle.memory_scope` (the single source
        of the frame → scope resolution, ``("", "")`` in routing mode).
        """
        return tracker_handle.memory_scope()
