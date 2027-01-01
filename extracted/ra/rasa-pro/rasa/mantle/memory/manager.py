"""Turn-scoped memory manager for the engine runtime.

:class:`MemoryManager` is the runtime counterpart to the static schema types
in :mod:`rasa.mantle.memory.schema`. It is bound to a
:class:`~rasa.mantle.state.tracker_handle.TrackerHandle` at construction and
provides typed, schema-scoped reads and writes over tracker slots.

**Slot name resolution precedence:** skill-scoped > project-level > verbatim
fallback. The verbatim fallback is a **read-path** convenience only —
:meth:`MemoryManager.set` rejects an undeclared entry (``MemoryWriteError``)
rather than writing it to a verbatim, un-namespaced slot.

:meth:`MemoryManager.get` additionally accepts **fully-qualified** slot names
(``{skill_id}.{entry}``, ``project.{entry}``) when the first segment is a known
namespace. Those reads are gated by the same readable set as
:meth:`MemoryManager.read_all` (own public+private, other skills' public,
project). Non-readable qualified names return ``None`` and do not use the
verbatim fallback.

:meth:`MemoryManager.set` accepts the same qualified forms for **writable**
fields: ``project.{entry}`` (authoritative project namespace, even when the
active skill has a homonym) and ``{active_skill_id}.{entry}`` (authoritative
skill namespace — it does not fall through to project). Cross-skill and
``system.*`` writes are rejected.

**Slot name format:**

- Skill entry:   ``{skill_id}.{entry_name}``  (e.g. ``transfer_money.amount``)
- Project entry: ``project.{entry_name}``     (e.g. ``project.authenticated``)
- System entry:  ``system.{entry_name}``      (e.g. ``system.language``)
- Unknown:       ``{entry_name}`` verbatim    (bare read path only; DEBUG log emitted)

**Type note:** Tracker slots are untyped in permissive mode (``AnySlot`` /
``AnySlotDict``), so the slot itself accepts any value. :meth:`MemoryManager.set`
enforces the declared ``type`` and ``enum_values`` of the
:class:`~rasa.mantle.memory.field.MemoryField` instead: it converts the value
losslessly or rejects it with :class:`MemoryValueError`. Reads and replay never
re-check stored values, so values written before a schema change stay readable.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Iterable, Iterator, Mapping

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.memory.coercion import fit_to_field_type
from rasa.mantle.memory.field import (
    MEMORY_FIELD_TYPE_CATEGORICAL,
    DiscoveredFact,
    MemoryEntry,
    MemoryField,
    MemoryItem,
)
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.memory.session_init import has_project_conversation_write
from rasa.mantle.skills.catalog import target_id_for_frame
from rasa.shared.core.events import create_memory_write_event
from rasa.shared.exceptions import RasaException
from rasa.shared.utils.yaml import dump_obj_as_yaml_to_string

if TYPE_CHECKING:
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

# Reserved memory namespaces. Skill entries resolve to slots named
# ``{skill_id}.{entry_name}``, so no skill may claim either name as its id —
# the project validator rejects such ids using these constants.
PROJECT_NAMESPACE = "project"
SYSTEM_NAMESPACE = "system"

_SYSTEM_PREFIX = f"{SYSTEM_NAMESPACE}."
_PROJECT_PREFIX = f"{PROJECT_NAMESPACE}."

_DISCOVERED_MAX_FACTS = 50
"""Cap on stored discovered facts; oldest are evicted first."""

# Engine-internal system entry: the pending correction's resume point (the frame
# and step that were active when the user revised a value). Written/read by
# ``TrackerHandle`` via :meth:`MemoryManager.set_system`/:meth:`get_system`.
CORRECTION_RESUME_ENTRY = "correction_resume_point"

# Engine-internal system entry: global list of undeclared, user-volunteered
# facts. Each list item is a JSON-serialised ``DiscoveredFact``. Capped at
# :data:`_DISCOVERED_MAX_FACTS` (oldest evicted first).
DISCOVERED_FACTS_ENTRY = "__discovered__"

# Engine-internal system entry: a builder tool waiting on user yes/no before
# dispatch (``requires_confirmation`` on ``GatedTool``). Payload shape is owned by
# ``TrackerHandle`` / the confirmation gate in the skill executor.
PENDING_TOOL_CONFIRMATION_ENTRY = "pending_tool_confirmation"

# Count of consecutive voice silence timeouts. Only the engine writes it;
# builders read it as ``system.silence_count`` in conditions.
SILENCE_TIMEOUT_COUNT_ENTRY = "silence_count"

# Count of consecutive turns that ended in an engine-handled error. Only the
# engine writes it; builders read it as ``memory.system.error_count`` in conditions.
ERROR_COUNT_ENTRY = "error_count"

# Why the most recent engine-handled error happened, one of
# ``InternalErrorReason``. The engine writes it before the internal error skill
# runs; builders read it as ``memory.system.error_reason`` in conditions. It keeps its
# value after a clean turn, unlike the count.
ERROR_REASON_ENTRY = "error_reason"

# Display label of the task the user was in the middle of, written when the
# engine offers to resume it. Builders read it as
# ``{memory.system.interrupted_skill_name}`` in the resume prompt.
INTERRUPTED_SKILL_NAME_ENTRY = "interrupted_skill_name"

# Decline type the ``cannot_help`` dispatch writes before the unsupported request
# handler runs; builders read it as ``memory.system.decline_type`` in conditions.
DECLINE_TYPE_ENTRY = "decline_type"

# Engine-internal system entry: per-frame set of skill ``on: activate`` utter
# triggers already emitted (``{frame_id: [response_name, ...]}``).
ACTIVATE_TRIGGERS_FIRED_ENTRY = "verbatim_activate_triggers_fired"

# Engine-internal system entry: per-frame ``when:`` trigger match state
# (``{frame_id: {response_name: matched_bool}}``) updated after each evaluation.
WHEN_TRIGGER_MATCH_STATE_ENTRY = "verbatim_when_trigger_match_state"

# Engine-internal system entry: channel metadata captured when a session starts.
# The qualified slot is ``system.session_started_metadata``.
SESSION_START_METADATA_ENTRY = "session_started_metadata"

# Registry of known system-scoped entry names. The ``system.*`` namespace is
# engine-reserved (never a user-facing memory item — see ``reverse_lookup``).
_SYSTEM_ENTRIES: frozenset[str] = frozenset(
    {
        CORRECTION_RESUME_ENTRY,
        DISCOVERED_FACTS_ENTRY,
        PENDING_TOOL_CONFIRMATION_ENTRY,
        SILENCE_TIMEOUT_COUNT_ENTRY,
        ERROR_COUNT_ENTRY,
        ERROR_REASON_ENTRY,
        INTERRUPTED_SKILL_NAME_ENTRY,
        DECLINE_TYPE_ENTRY,
        ACTIVATE_TRIGGERS_FIRED_ENTRY,
        WHEN_TRIGGER_MATCH_STATE_ENTRY,
        SESSION_START_METADATA_ENTRY,
    }
)

# The only system entries builders may read, as ``system.{entry}``. Each is
# engine-written and read-only. Every other system entry stays private, so a
# new internal entry is never exposed by accident. ``initial_value`` is what a
# read returns before the engine has written the entry, so a condition such as
# ``memory.system.error_count > 0`` works on a conversation with no error yet.
# An entry with no ``initial_value`` reads as ``None`` until it is written.
EXPOSED_SYSTEM_ENTRIES: Mapping[str, MemoryField] = MappingProxyType(
    {
        ERROR_COUNT_ENTRY: MemoryField(type="int", initial_value=0),
        SILENCE_TIMEOUT_COUNT_ENTRY: MemoryField(type="int", initial_value=0),
        ERROR_REASON_ENTRY: MemoryField(type="text"),
        INTERRUPTED_SKILL_NAME_ENTRY: MemoryField(type="text"),
        DECLINE_TYPE_ENTRY: MemoryField(type="text"),
    }
)


def render_exposed_system_memory_yaml() -> str:
    """Return the YAML text of the exposed system entries.

    The code registry stays the source of truth. Projects do not carry this
    file. Each entry records its type and, when set, the initial value a read
    returns before the engine writes it. The text has no scope key.
    """
    entries: dict[str, dict[str, Any]] = {}
    for name, field in EXPOSED_SYSTEM_ENTRIES.items():
        entry: dict[str, Any] = {"type": field.type}
        if field.initial_value is not None:
            entry["initial_value"] = field.initial_value
        entries[name] = entry
    return dump_obj_as_yaml_to_string(entries, should_preserve_key_order=True)


def iter_readable_memory_fields(
    skill_catalog: "SkillCatalog",
    project_memory: ProjectMemorySchema,
    observing_skill_id: str,
) -> Iterator[tuple[str, MemoryField]]:
    """Yield ``(slot_name, field)`` pairs readable while *observing_skill_id* is active.

    Shared by :meth:`MemoryManager.read_all`, qualified
    :meth:`MemoryManager.get` lookups, and authoring-time prose validation
    so visibility rules cannot drift. Readable set:

    - the observing skill's own public **and** private fields
    - every **other** skill's **public** fields only
    - project fields
    - the exposed, read-only system entries
    """
    observing = skill_catalog.skill_by_id(observing_skill_id)
    if observing is not None:
        for name, field in observing.memory.definition.all_fields().items():
            yield f"{observing_skill_id}.{name}", field

    for other_id, other_skill in skill_catalog.skills.items():
        if other_id == observing_skill_id:
            continue
        for name, field in other_skill.memory.definition.public.items():
            yield f"{other_id}.{name}", field

    for name, field in project_memory.fields.items():
        yield f"{_PROJECT_PREFIX}{name}", field

    for name, field in sorted(EXPOSED_SYSTEM_ENTRIES.items()):
        yield f"{_SYSTEM_PREFIX}{name}", field


def readable_memory_slot_names(
    skill_catalog: "SkillCatalog",
    project_memory: ProjectMemorySchema,
    observing_skill_id: str,
) -> frozenset[str]:
    """Return qualified slot names readable while *observing_skill_id* is active."""
    return frozenset(
        slot_name
        for slot_name, _field in iter_readable_memory_fields(
            skill_catalog, project_memory, observing_skill_id
        )
    )


def iter_all_memory_fields(
    skill_catalog: "SkillCatalog",
    project_memory: ProjectMemorySchema,
) -> Iterator[tuple[str, MemoryField]]:
    """Yield ``(slot_name, field)`` for every declared field across all skills.

    Unlike :func:`iter_readable_memory_fields`, this ignores the runtime
    visibility rules entirely — every skill's public **and** private fields plus
    all project fields, with no observing skill. It exists for the
    developer-facing inspector payload, which shows the full written state of
    the conversation.
    """
    for skill_id, skill in skill_catalog.skills.items():
        for name, field in skill.memory.definition.all_fields().items():
            yield f"{skill_id}.{name}", field

    for name, field in project_memory.fields.items():
        yield f"{_PROJECT_PREFIX}{name}", field


def is_qualified_memory_slot_name(
    skill_catalog: "SkillCatalog", entry_name: str
) -> bool:
    """Return whether *entry_name* is a fully-qualified memory slot name.

    Qualified names use the same first-segment rule as
    :meth:`MemoryManager.reverse_lookup`: ``project.*``, ``system.*``, or
    ``{known_skill_id}.*``. Multi-segment bare entry names (e.g.
    ``address.city``) are not treated as qualified unless the first
    segment is one of those namespaces.

    Train-time checks and :meth:`MemoryManager.get` both use this so a name
    accepted at train time is the same name the runtime can read.
    """
    namespace, separator, _remainder = entry_name.partition(".")
    if not separator:
        return False
    if namespace in (PROJECT_NAMESPACE, SYSTEM_NAMESPACE):
        return True
    return skill_catalog.skill_by_id(namespace) is not None


def memory_name_is_readable(
    skill_catalog: "SkillCatalog",
    project_memory: ProjectMemorySchema,
    skill_id: str,
    entry_name: str,
) -> bool:
    """Return whether *entry_name* is a declared read for *skill_id*.

    A bare name must be on that skill or in project memory. A qualified name
    must be in the readable set for that skill. Only the exposed system entries are
    readable; any other ``system.*`` name is not.
    An unknown bare name is not readable, even when a tracker slot of the same
    name exists.

    Train-time ``from_memory`` checks and the MCP send path both use this, so
    a name rejected at train time is not read from a verbatim tracker slot.
    """
    if is_qualified_memory_slot_name(skill_catalog, entry_name):
        return entry_name in readable_memory_slot_names(
            skill_catalog, project_memory, skill_id
        )

    skill = skill_catalog.skill_by_id(skill_id)
    if skill is not None and entry_name in skill.memory.definition.all_fields():
        return True
    return entry_name in project_memory.fields


class MemoryAccessError(RasaException):
    """Base class for memory errors.

    Subclassed by the specific memory failures (e.g. :class:`MemoryWriteError`)
    so callers can handle any memory-related error at once with
    ``except MemoryAccessError``. Named to avoid shadowing the built-in
    :class:`MemoryError`. Authoring-time undeclared-memory problems are reported
    as :class:`~rasa.mantle.validation_finding.ValidationFinding` objects by
    :func:`~rasa.mantle.memory.validation.validate_memory_declarations`, not
    raised as exceptions.
    """


class MemoryWriteError(MemoryAccessError):
    """Raised by :meth:`MemoryManager.set` when a write is rejected.

    Causes:
    - The entry is not declared in the owning skill's or the project's
      ``memory.yml`` (writes must target a declared field).
    - The writing skill is not listed in a project field's ``writable_by``.
    - A project write has no active skill and the field is not ``seed: true``.
    - A ``project.*`` field is already set and not ``mutable: true``
      (:class:`ProjectMemoryAlreadySetError`). Session-start seed also raises
      that error when the field already has a value.
    - The value does not fit the field's declared ``type`` or
      ``enum_values`` (:class:`MemoryValueError`).

    Callers (e.g. the executor's ``set_field`` tool handler) should catch this
    and surface the reason to the LLM so it can adjust its next action.
    """


class MemoryValueError(MemoryWriteError):
    """Raised when a written value does not fit the field's declared schema.

    The value cannot be converted to the field's ``type``, or a
    ``categorical`` value is not one of its ``enum_values``. Nothing is
    written. Subclasses :class:`MemoryWriteError` so every caller that
    already reports a rejected write reports this one too.
    """


class ProjectMemoryAlreadySetError(MemoryWriteError):
    """Raised when a write-once ``project.*`` field already has a value.

    ``mutable: true`` fields do not raise this on a later skill write.
    Session-start seed raises it whenever the field is already set, including
    when the field is mutable.
    """


class MemoryManager:
    """Manages namespaced memory reads and writes for one engine turn.

    Bound to a :class:`~rasa.mantle.state.tracker_handle.TrackerHandle` at
    construction — no tracker argument is needed on any method.

    Slot name resolution for skill/project entries
    -----------------------------------------------
    1. Matches the active skill's ``SkillMemorySchema`` → ``{skill_id}.{entry_name}``
    2. Matches the ``ProjectMemorySchema`` → ``project.{entry_name}``
    3. Rejects any resolved name that starts with ``system.`` (reserved namespace)
    4. Verbatim fallback — ``{entry_name}`` as-is, with a DEBUG log

    :meth:`get` also accepts fully-qualified names whose first segment is
    ``project``, ``system``, or a known skill id. Those reads use the shared
    readable set (see :func:`iter_readable_memory_fields`) and never fall back
    to verbatim slot access.
    """

    def __init__(
        self,
        skill_catalog: "SkillCatalog",
        project_memory: ProjectMemorySchema,
        handle: "TrackerHandle",
        agent_setting_values: Mapping[str, Any] | None = None,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._project_memory = project_memory
        self._handle = handle
        self._agent_setting_values: Mapping[str, Any] = MappingProxyType(
            dict(agent_setting_values or {})
        )

    @property
    def agent_setting_values(self) -> Mapping[str, Any]:
        """Return the ``agent.yml`` settings conditions can read.

        Keyed by
        :func:`~rasa.mantle.config.agent_settings.agent_setting_key`. These
        are settings, not memory: they are never written to the tracker and
        never appear in :meth:`read_all`.
        """
        return self._agent_setting_values

    def condition_values(self, skill_id: str) -> dict[str, Any]:
        """Return the values a condition can read while *skill_id* is active.

        That is the value of every entry in :meth:`read_all` plus
        :attr:`agent_setting_values`.
        """
        values = {name: entry.value for name, entry in self.read_all(skill_id).items()}
        values.update(self._agent_setting_values)
        return values

    # ------------------------------------------------------------------
    # Scope resolution
    # ------------------------------------------------------------------

    def resolve_scope(
        self, frame: SkillStackFrame | OrderedBlockStackFrame
    ) -> tuple[str, str]:
        """Return the skill id and compiled target id for *frame*.

        The target id comes from
        :func:`~rasa.mantle.skills.catalog.target_id_for_frame`. A skill
        frame uses its skill id. An ordered-block frame uses
        ``{skill_id}__{block_id}``.

        Args:
            frame: Skill or ordered-block frame whose memory scope is needed.

        Returns:
            ``(skill_id, target_id)`` for memory reads and writes on *frame*.
        """
        return frame.skill_id, target_id_for_frame(frame)

    # ------------------------------------------------------------------
    # Skill / project entries
    # ------------------------------------------------------------------

    def resolve(self, skill_id: str, entry_name: str) -> str:
        """Return the tracker slot name for the given context and entry.

        Args:
            skill_id: ID of the owning skill.
            entry_name: Bare field name as declared in ``memory.yml``.

        Returns:
            The fully-qualified tracker slot name.

        Raises:
            ValueError: When the resolved name would collide with the reserved
                ``system.*`` namespace.
        """
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is not None:
            skill_fields = skill.memory.definition.all_fields()
            if entry_name in skill_fields:
                slot_name = f"{skill_id}.{entry_name}"
                _guard_system_namespace(slot_name, entry_name)
                return slot_name

        if entry_name in self._project_memory.fields:
            slot_name = f"{_PROJECT_PREFIX}{entry_name}"
            _guard_system_namespace(slot_name, entry_name)
            return slot_name

        _guard_system_namespace(entry_name, entry_name)
        structlogger.debug(
            "mantle.memory_manager.resolve.fallback",
            entry_name=entry_name,
            skill_id=skill_id,
        )
        return entry_name

    def entry_is_readable(self, skill_id: str, entry_name: str) -> bool:
        """Return whether *entry_name* is a declared read for *skill_id*.

        See :func:`memory_name_is_readable`. Unlike :meth:`get`, this does not
        treat an unknown bare name as a verbatim tracker slot.
        """
        return memory_name_is_readable(
            self._skill_catalog, self._project_memory, skill_id, entry_name
        )

    def get(self, skill_id: str, entry_name: str) -> MemoryEntry | None:
        """Return the field definition and current runtime value, or ``None``.

        When the slot is unset, returns a
        :class:`~rasa.mantle.memory.field.MemoryEntry` with
        ``value=None``.

        *entry_name* may be a bare field name (resolved against the active
        skill, then project, then verbatim) or a fully-qualified slot name
        whose first segment is ``project``, ``system``, or a known skill id.
        Qualified names are readable only when they appear in the same set as
        :meth:`read_all`; otherwise this method returns ``None`` without
        falling back to a verbatim tracker read.

        Args:
            skill_id: ID of the observing (active) skill.
            entry_name: Bare field name as declared in ``memory.yml``, or a
                fully-qualified slot name (``{skill_id}.{entry}`` /
                ``project.{entry}``).

        Returns:
            A :class:`~rasa.mantle.memory.field.MemoryEntry` pairing
            the field definition and current value, or ``None`` when a
            qualified name is not readable.
        """
        if self._is_qualified_slot_name(entry_name):
            return self._get_readable_qualified(skill_id, entry_name)

        slot_name = self.resolve(skill_id, entry_name)
        field = self._resolve_field(skill_id, entry_name)

        value = self._handle.get_slot(slot_name)
        return MemoryEntry(
            field=field if field is not None else MemoryField(),
            value=value,
        )

    def set(self, skill_id: str, entry_name: str, value: Any) -> None:
        """Write a memory field value to the tracker.

        Args:
            skill_id: ID of the owning skill.
            entry_name: Bare field name as declared in ``memory.yml``, or a
                fully-qualified slot name (``project.{entry}`` always writes
                project memory; ``{skill_id}.{entry}`` for the active skill
                writes that skill field only).
            value: Value to write. It is converted to the field's declared
                ``type`` first (``"4"`` becomes ``4`` for an ``int`` field, and
                a ``categorical`` value matches ``enum_values`` ignoring case).
                ``None`` clears the field.

        Raises:
            :exc:`MemoryWriteError`: When the entry is not declared in any
                ``memory.yml``, the writing skill is not listed in the project
                field's ``writable_by``, a ``project.*`` field is already set
                and not ``mutable`` (:class:`ProjectMemoryAlreadySetError`),
                the entry name collides with the reserved ``system.*``
                namespace, or the name is a cross-skill fully-qualified write.
                Access is checked before the value: when access is allowed but
                the value does not fit the declared ``type`` or
                ``enum_values``, :class:`MemoryValueError` is raised.
                Writes fail loudly — unlike reads (:meth:`get`), which return
                ``None`` when a name is not readable — so callers can surface
                the reason to the LLM and adjust the next action.
        """
        if self._is_qualified_slot_name(entry_name):
            self._set_qualified(skill_id, entry_name, value)
            return

        try:
            resolved_name = self.resolve(skill_id, entry_name)
        except ValueError as exc:
            # resolve() rejects names that collide with the reserved system.*
            # namespace. Surface it as a write failure so callers only ever
            # handle MemoryWriteError on the write path.
            raise MemoryWriteError(str(exc)) from exc

        field = self._resolve_field(skill_id, entry_name)
        if field is None:
            raise MemoryWriteError(
                f"Write to undeclared memory entry {entry_name!r} rejected. "
                "Declare it under the owning skill's or the project's memory.yml "
                "before a tool or step writes it."
            )

        if resolved_name.startswith(_PROJECT_PREFIX):
            self._set_project_entry(entry_name, value, writing_skill_id=skill_id)
            return

        self._write_fitted(resolved_name, entry_name, field, value)

    def set_named_project_slot_for_button(
        self,
        slot_name: str,
        value: Any,
        *,
        skill_id: str | None = None,
    ) -> None:
        """Write *value* to ``project.{entry}`` for a static button payload.

        The inbound ``set:memory.project.*`` button intercept calls this so
        the payload namespace is authoritative. :meth:`set` uses the same
        project-write path for ``project.{entry}`` tool writes.
        """
        if not slot_name.startswith(_PROJECT_PREFIX):
            raise MemoryWriteError(
                f"Button project write requires a project-scoped memory"
                f"entry name; got {slot_name!r}."
            )
        if skill_id is None:
            raise MemoryWriteError(
                "Button project write requires an active skill context."
            )
        self._set_project_entry(
            slot_name[len(_PROJECT_PREFIX) :],
            value,
            writing_skill_id=skill_id,
        )

    def _set_qualified(self, skill_id: str, slot_name: str, value: Any) -> None:
        """Route a fully-qualified write by namespace, or reject it.

        :meth:`set` calls this instead of :meth:`resolve` when
        :meth:`_is_qualified_slot_name` is true, so the prefix is the
        namespace and is not treated as a literal field name.

        ``project.{entry}`` is written via :meth:`_set_project_entry`.
        ``{skill_id}.{entry}`` (the active skill) is written via
        :meth:`_set_skill_entry`. Those helpers check that *entry* is
        declared. ``system.*`` and another skill's prefix raise here
        without a field lookup.

        Args:
            skill_id: Active skill performing the write.
            slot_name: Fully-qualified name (``project.{entry}``,
                ``system.{entry}``, or ``{known_skill_id}.{entry}``).
            value: Value to write when the name is writable.

        Raises:
            MemoryWriteError: When the namespace is ``system``, another
                skill, the remainder is undeclared in the delegated helper,
                or the active skill is not allowed by ``writable_by`` on a
                project field. :class:`ProjectMemoryAlreadySetError` when a
                project field is already set and not ``mutable``.
        """
        namespace, _separator, remainder = slot_name.partition(".")
        if namespace == PROJECT_NAMESPACE:
            self._set_project_entry(remainder, value, writing_skill_id=skill_id)
            return
        if namespace == SYSTEM_NAMESPACE:
            raise MemoryWriteError(
                f"Write to reserved system memory entry {slot_name!r} rejected."
            )
        if namespace == skill_id:
            self._set_skill_entry(skill_id, remainder, value)
            return
        raise MemoryWriteError(f"Cross-skill write to {slot_name!r} rejected.")

    def _set_skill_entry(self, skill_id: str, entry_name: str, value: Any) -> None:
        """Write *entry_name* on *skill_id*, bypassing skill-then-project resolve."""
        slot_name = f"{skill_id}.{entry_name}"
        _guard_system_namespace(slot_name, entry_name)
        skill = self._skill_catalog.skill_by_id(skill_id)
        field = (
            skill.memory.definition.all_fields().get(entry_name)
            if skill is not None
            else None
        )
        if field is None:
            raise MemoryWriteError(
                f"Write to undeclared memory entry {slot_name!r} rejected. "
                "Declare it under the owning skill's memory.yml "
                "before a tool or step writes it."
            )
        self._write_fitted(slot_name, entry_name, field, value)

    def seed_project_field(self, entry_name: str, value: Any) -> None:
        """Write a ``seed: true`` project field from session-start metadata.

        The only write path that may set a field an ``unavailable`` condition
        reads. An empty skill id elsewhere also means "no active skill", so
        seeding needs its own entry point.

        Raises:
            :exc:`MemoryWriteError`: When the field is undeclared or not
                ``seed: true``; :class:`ProjectMemoryAlreadySetError` when it
                already has a value.
        """
        self._set_project_entry(entry_name, value, writing_skill_id="", seeding=True)

    def _set_project_entry(
        self,
        entry_name: str,
        value: Any,
        *,
        writing_skill_id: str,
        seeding: bool = False,
    ) -> None:
        """Write *entry_name* in the project namespace, not skill-first resolve."""
        slot_name = f"{_PROJECT_PREFIX}{entry_name}"
        _guard_system_namespace(slot_name, entry_name)
        if not seeding:
            self._reject_write_to_unavailable_condition_field(entry_name)
        field = self._project_memory.fields.get(entry_name)
        if field is None:
            raise MemoryWriteError(
                f"Write to undeclared memory entry {slot_name!r} rejected. "
                "Declare it under the owning skill's or the project's memory.yml "
                "before a tool or step writes it."
            )
        if not writing_skill_id:
            if not field.seed:
                raise MemoryWriteError(
                    f"Write to project memory field {entry_name!r} rejected: "
                    "no active skill."
                )
            if self._handle.get_slot(slot_name) is not None:
                raise ProjectMemoryAlreadySetError(
                    f"Project memory field {entry_name!r} is already set and "
                    "cannot be overwritten by session-start metadata seed."
                )
        self._reject_unauthorized_project_write(field, entry_name, writing_skill_id)
        self._reject_if_project_already_set(slot_name, entry_name, field, value)
        self._write_fitted(slot_name, entry_name, field, value)

    def _write_fitted(
        self, slot_name: str, entry_name: str, field: MemoryField, value: Any
    ) -> None:
        """Record *value* in *slot_name* once it fits *field*'s declared type.

        Every write of a declared field goes through here, so a new write path
        cannot skip the check.

        Raises:
            MemoryValueError: When *value* does not fit the field.
        """
        fitted = _value_fitting_field(entry_name, field, value)
        self._handle.apply_events([create_memory_write_event(slot_name, fitted)])

    def clear_entries(self, skill_id: str, entry_names: Iterable[str]) -> None:
        """Reset declared memory entries to their schema ``initial_value``.

        Each entry is reset via :meth:`set` to its declared default, converted to
        the field's type. When no ``initial_value`` is declared, or it does not fit
        the field, the reset target is ``None``. Write failures are logged and
        skipped so callers can reset a batch without aborting on one invalid field.

        Args:
            skill_id: ID of the owning skill.
            entry_names: Bare field names as declared in ``memory.yml``.
        """
        for entry_name in entry_names:
            field = self._resolve_field(skill_id, entry_name)
            reset_value = _reset_value(skill_id, entry_name, field)
            try:
                self.set(skill_id, entry_name, reset_value)
            except MemoryWriteError as error:
                structlogger.warning(
                    "mantle.memory_manager.clear_entry_failed",
                    skill_id=skill_id,
                    entry=entry_name,
                    reason=str(error),
                )

    def reset_entries_to_initial(
        self,
        skill_id: str,
        entry_names: Iterable[str],
    ) -> None:
        """Reset skill entries for a new run.

        This is an engine lifecycle operation rather than an authored write.
        Entries already at their schema default are skipped so callers avoid
        redundant memory-write events on the tracker. A declared default is
        converted to the field's type, and one that does not fit resets the entry
        to ``None``, so a value never carries over into the next run. Use
        :meth:`clear_entries` to reset unconditionally.

        Args:
            skill_id: ID of the owning skill.
            entry_names: Bare field names as declared in ``memory.yml``.
        """
        for entry_name in entry_names:
            field = self._resolve_field(skill_id, entry_name)
            if field is None:
                continue
            slot_name = self.resolve(skill_id, entry_name)
            reset_value = _reset_value(skill_id, entry_name, field)
            if self._handle.get_slot(slot_name) == reset_value:
                continue
            self._handle.apply_events(
                [create_memory_write_event(slot_name, reset_value)]
            )

    def read_all(self, skill_id: str) -> dict[str, MemoryEntry]:
        """Return field definitions and current values for all accessible entries.

        Keyed by fully-qualified slot name (e.g. ``transfer_money.amount``,
        ``project.authenticated``).

        Used for prompt population and setter tool schema generation. To
        evaluate a condition, use :meth:`condition_values` instead: it adds the
        ``agent.<path>`` settings, which this method leaves out, so a condition
        built on these values alone reads every ``agent.<path>`` as ``None``.

        Readable set while *skill_id* is active:

        - that skill's own public **and** private fields
        - every **other** skill's **public** fields only
        - project fields
        - the exposed system entries (see :data:`EXPOSED_SYSTEM_ENTRIES`)

        The skill and project namespaces are enumerated separately so name
        collisions between them are handled correctly — a project field named
        ``amount`` always appears under ``project.amount`` even when the active
        skill also declares an ``amount`` field.

        Args:
            skill_id: ID of the observing (active) skill.

        Returns:
            A mapping of slot name →
            :class:`~rasa.mantle.memory.field.MemoryEntry`
            for all readable entries.
        """
        result: dict[str, MemoryEntry] = {}

        for slot_name, field in iter_readable_memory_fields(
            self._skill_catalog, self._project_memory, skill_id
        ):
            # Exposed system entries are readable by design. Skill ids are validated
            # not to collide with the namespace, so the guard covers the rest.
            if not slot_name.startswith(_SYSTEM_PREFIX):
                _guard_system_namespace(slot_name, slot_name.rsplit(".", 1)[-1])
            result[slot_name] = self._entry_for_slot(slot_name, field)

        return result

    def read_all_for_inspector(self) -> dict[str, MemoryEntry]:
        """Return field definitions and current values for *every* declared entry.

        The unrestricted counterpart to :meth:`read_all`: every skill's public
        and private fields plus all project fields, ignoring visibility. Used
        only by the developer inspector payload, which shows the conversation's
        full written state regardless of which skill is active. Keyed by
        fully-qualified slot name, like :meth:`read_all`.
        """
        return {
            slot_name: self._entry_for_slot(slot_name, field)
            for slot_name, field in iter_all_memory_fields(
                self._skill_catalog, self._project_memory
            )
        }

    def reverse_lookup(self, slot_name: str) -> MemoryItem | None:
        """Return the memory item a fully-qualified *slot_name* maps back to.

        The inverse of :meth:`resolve`: turns a tracker slot name (as carried on
        a memory-write event or in write-provenance) back into the owning scope,
        bare entry name, and field declaration, so callers reason in memory items
        rather than parsing slot strings.

        Resolution mirrors the slot-name format, by prefix:

        - ``system.{entry}`` → ``None``. The ``system.*`` namespace is
          engine-reserved and never user-correctable.
        - ``project.{entry}`` → project scope (``skill_id=None``); field from
          the project schema, or a bare :class:`MemoryField` when undeclared.
        - ``{skill_id}.{entry}`` → skill scope when ``skill_id`` is a known
          skill; field from the skill schema, or a bare :class:`MemoryField`
          when the entry is not declared on that skill.
        - anything else (no separator, or an unknown skill prefix) → verbatim
          fallback: the whole name is the entry and the field is unknown.

        Only the **first** separator is split, so multi-segment entry names
        (e.g. ``project.address.city``) survive intact.

        Args:
            slot_name: Fully-qualified tracker slot name.

        Returns:
            A :class:`~rasa.mantle.memory.field.MemoryItem`, or ``None``
            for the reserved ``system.*`` namespace.
        """
        if slot_name.startswith(_SYSTEM_PREFIX):
            return None

        if slot_name.startswith(_PROJECT_PREFIX):
            entry_name = slot_name[len(_PROJECT_PREFIX) :]
            field = self._project_memory.fields.get(entry_name) or MemoryField()
            return MemoryItem(skill_id=None, entry_name=entry_name, field=field)

        skill_id, separator, entry_name = slot_name.partition(".")
        if separator:
            skill = self._skill_catalog.skill_by_id(skill_id)
            if skill is not None:
                field = skill.memory.definition.all_fields().get(entry_name) or (
                    MemoryField()
                )
                return MemoryItem(
                    skill_id=skill_id,
                    entry_name=entry_name,
                    field=field,
                )

        return MemoryItem(skill_id=None, entry_name=slot_name, field=MemoryField())

    # ------------------------------------------------------------------
    # System entries
    # ------------------------------------------------------------------

    def get_system(self, entry_name: str) -> Any:
        """Return the current value of a system-scoped memory entry.

        Always reads from the ``system.{entry_name}`` tracker slot, not
        skill- or project-scoped memory.

        Args:
            entry_name: Name of the system entry (must be in the registry).

        Returns:
            The current slot value, or ``None`` if unset.

        Raises:
            KeyError: When *entry_name* is not a known system entry.
        """
        _require_known_system_entry(entry_name)
        slot_name = f"{_SYSTEM_PREFIX}{entry_name}"
        return self._handle.get_slot(slot_name)

    def set_system(self, entry_name: str, value: Any) -> None:
        """Write a system-scoped memory entry.

        Always writes to the ``system.{entry_name}`` tracker slot, not
        skill- or project-scoped memory.

        Args:
            entry_name: Name of the system entry (must be in the registry).
            value: Value to write.

        Raises:
            KeyError: When *entry_name* is not a known system entry.
        """
        _require_known_system_entry(entry_name)
        slot_name = f"{_SYSTEM_PREFIX}{entry_name}"
        self._handle.apply_events([create_memory_write_event(slot_name, value)])

    # ------------------------------------------------------------------
    # Discovered memory (undeclared facts)
    # ------------------------------------------------------------------

    def add_discovered_fact(self, fact: DiscoveredFact) -> None:
        """Append or replace *fact* in the global discovered-facts system sidecar.

        When a fact with the same ``key`` already exists, the stored entry is
        refreshed and moved to the end so rediscovery keeps it from cap
        eviction on the next append. New keys are appended; evicts the oldest
        entries once the list exceeds :data:`_DISCOVERED_MAX_FACTS`.
        """
        raw = _read_discovered_facts_list(self)
        serialized = fact.model_dump(mode="json")
        action = "replaced"
        evicted_count = 0
        for index, item in enumerate(raw):
            if isinstance(item, dict) and item.get("key") == fact.key:
                raw.pop(index)
                raw.append(serialized)
                break
        else:
            action = "appended"
            raw.append(serialized)
            if len(raw) > _DISCOVERED_MAX_FACTS:
                evicted_count = len(raw) - _DISCOVERED_MAX_FACTS
                raw = raw[-_DISCOVERED_MAX_FACTS:]
        self.set_system(DISCOVERED_FACTS_ENTRY, raw)
        structlogger.debug(
            "mantle.memory_manager.discovered_fact.stored",
            fact_key=fact.key,
            action=action,
            stored_count=len(raw),
            evicted_count=evicted_count,
            mapping_count=len(fact.potential_mappings),
            pii=fact.pii,
            captured_by_skill=fact.captured_by_skill,
        )

    def get_discovered_facts(self) -> list[DiscoveredFact]:
        """Return every stored :class:`DiscoveredFact`, oldest first.

        Global read with no per-skill partition. Malformed entries (e.g. from
        an older build) are skipped with a warning rather than failing the
        whole read.
        """
        raw = _read_discovered_facts_list(self)
        facts: list[DiscoveredFact] = []
        for item in raw:
            try:
                facts.append(DiscoveredFact.model_validate(item))
            except Exception:
                structlogger.warning(
                    "mantle.memory_manager.get_discovered_facts.invalid_entry",
                    entry_type=type(item).__name__,
                )
        return facts

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _reject_if_project_already_set(
        self, resolved_name: str, entry_name: str, field: MemoryField, value: Any
    ) -> None:
        """Raise when a write-once ``project.*`` slot is already set or cleared."""
        if not resolved_name.startswith(_PROJECT_PREFIX) or field.mutable:
            return
        if has_project_conversation_write(self._handle, resolved_name):
            raise ProjectMemoryAlreadySetError(
                f"Project memory field {entry_name!r} is already set and "
                "cannot be overwritten."
            )
        if value is None:
            raise MemoryWriteError(
                f"Project memory field {entry_name!r} is write-once and "
                "cannot be cleared."
            )

    def _reject_write_to_unavailable_condition_field(self, entry_name: str) -> None:
        """Raise when *entry_name* is read by a skill's ``unavailable`` condition.

        A later write could turn the condition false and bring a skill back
        mid-session, after requests for it were already dropped. Write-once,
        non-seed fields are exempt: they can only turn a skill off.
        """
        if entry_name in self._skill_catalog.locked_condition_fields:
            raise MemoryWriteError(
                f"Project memory field {entry_name!r} is read by a skill's "
                "unavailable condition and is set only from session-start "
                "metadata; it cannot be written during a session."
            )

    def _reject_unauthorized_project_write(
        self,
        field: MemoryField,
        entry_name: str,
        writing_skill_id: str,
    ) -> None:
        """Raise when *writing_skill_id* is not allowed to write a project field."""
        if not writing_skill_id:
            return
        if not field.writable_by:
            return
        if writing_skill_id in field.writable_by:
            return
        raise MemoryWriteError(
            f"Write to project memory field {entry_name!r} rejected for skill "
            f"{writing_skill_id!r}."
        )

    def _resolve_field(self, skill_id: str, field_name: str) -> MemoryField | None:
        """Return the field definition for *field_name*, or ``None``.

        Looks up the :class:`~rasa.mantle.memory.field.MemoryField` in the
        skill schema first, then the project schema.
        """
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is not None:
            skill_fields = skill.memory.definition.all_fields()
            if field_name in skill_fields:
                return skill_fields[field_name]

        return self._project_memory.fields.get(field_name)

    @property
    def project_memory(self) -> ProjectMemorySchema:
        """Project-wide memory schema (``project.*`` slots)."""
        return self._project_memory

    def button_writable_memory_keys(self, skill_id: str | None) -> frozenset[str]:
        """Return memory keys a button from *skill_id* may write.

        Same set named-response buttons use: every declared field on that
        skill, plus project fields the skill may write (omits project entries
        whose ``writable_by`` excludes *skill_id*). An unknown skill id yields
        no keys. When *skill_id* is ``None``, only project fields with empty
        ``writable_by`` are returned.

        Args:
            skill_id: Skill that owns the tool sending the button, or ``None``
                when the tool has no skill scope.

        Returns:
            Fully-qualified memory keys (``{skill_id}.{entry}`` and
            ``project.{entry}``).
        """
        from rasa.mantle.content.static_buttons import (
            button_writable_memory_keys_for_skill,
        )

        return button_writable_memory_keys_for_skill(
            self._skill_catalog,
            self._project_memory,
            skill_id,
        )

    def _is_qualified_slot_name(self, entry_name: str) -> bool:
        """Return whether *entry_name* is a fully-qualified memory slot name.

        See :func:`is_qualified_memory_slot_name`.
        """
        return is_qualified_memory_slot_name(self._skill_catalog, entry_name)

    def _get_readable_qualified(
        self, observing_skill_id: str, slot_name: str
    ) -> MemoryEntry | None:
        """Return a readable fully-qualified slot, or ``None`` when inaccessible.

        Looks up *slot_name* in the same readable set as :meth:`read_all`
        (:func:`iter_readable_memory_fields`). Does not fall back to verbatim
        tracker reads.
        """
        field = self._readable_field(observing_skill_id, slot_name)
        if field is None:
            return None
        return self._entry_for_slot(slot_name, field)

    def _readable_field(
        self, observing_skill_id: str, slot_name: str
    ) -> MemoryField | None:
        """Return the field for *slot_name* if it is readable while observing."""
        for readable_slot, field in iter_readable_memory_fields(
            self._skill_catalog, self._project_memory, observing_skill_id
        ):
            if readable_slot == slot_name:
                return field
        return None

    def _entry_for_slot(self, slot_name: str, field: MemoryField) -> MemoryEntry:
        """Pair *field* with the current tracker value for *slot_name*.

        An unset exposed system entry reads as its ``initial_value``. For every
        other entry, unset stays ``None``: skill and project fields tell "never
        set" apart from "set to the initial value".
        """
        value = self._handle.get_slot(slot_name)
        if value is None and slot_name.startswith(_SYSTEM_PREFIX):
            value = field.initial_value
        return MemoryEntry(field=field, value=value)


# ---------------------------------------------------------------------------
# Module-level helpers
# ---------------------------------------------------------------------------


def _read_discovered_facts_list(manager: "MemoryManager") -> list[Any]:
    """Return the discovered-facts list, or ``[]`` when unset or corrupt."""
    raw = manager.get_system(DISCOVERED_FACTS_ENTRY)
    if raw is None:
        return []
    if not isinstance(raw, list):
        structlogger.warning(
            "mantle.memory_manager.discovered_facts.invalid_type",
            slot_type=type(raw).__name__,
        )
        return []
    return list(raw)


def _guard_system_namespace(slot_name: str, entry_name: str) -> None:
    """Raise :exc:`ValueError` when *slot_name* collides with the system namespace.

    Args:
        slot_name: Resolved fully-qualified slot name.
        entry_name: Original bare entry name (used in the error message).

    Raises:
        ValueError: When *slot_name* starts with ``system.``.
    """
    if slot_name.startswith(_SYSTEM_PREFIX):
        raise ValueError(
            f"Memory entry {entry_name!r} resolves to {slot_name!r} which "
            "collides with the reserved 'system.*' namespace. "
            "Rename the entry or the skill to avoid this collision."
        )


def _reset_value(skill_id: str, entry_name: str, field: MemoryField | None) -> Any:
    """Return what a reset stores: the field's default fitted to it, else ``None``.

    Models trained before train-time checks can carry a default that does not
    fit. Clearing the entry then, rather than skipping it, keeps the previous
    run's value (possibly PII) from carrying over.
    """
    if field is None:
        return None
    fitted, reason = fit_to_field_type(field.initial_value, field)
    if reason is None:
        return fitted
    structlogger.warning(
        "mantle.memory_manager.reset_default_invalid",
        skill_id=skill_id,
        entry=entry_name,
        reason=reason,
    )
    return None


def _value_fitting_field(entry_name: str, field: MemoryField, value: Any) -> Any:
    """Return *value* converted to *field*'s declared type.

    Args:
        entry_name: Entry being written (used in the error message).
        field: Declaration of the entry.
        value: Value about to be written.

    Returns:
        The value to store, converted by
        :func:`~rasa.mantle.memory.coercion.fit_to_field_type`.

    Raises:
        MemoryValueError: When the value does not fit the declared ``type``
            or ``enum_values``. The message names the allowed values of a
            ``categorical`` field so the caller can retry with one of them.
    """
    fitted, reason = fit_to_field_type(value, field)
    if reason is None:
        return fitted
    message = f"Write to memory entry {entry_name!r} rejected: the value {reason}."
    if field.type == MEMORY_FIELD_TYPE_CATEGORICAL and field.enum_values:
        allowed = ", ".join(str(allowed) for allowed in field.enum_values)
        message += f" Allowed values: {allowed}."
    raise MemoryValueError(message)


def _require_known_system_entry(entry_name: str) -> None:
    """Raise :exc:`KeyError` when *entry_name* is not a registered system entry.

    Args:
        entry_name: System entry name to validate.

    Raises:
        KeyError: When *entry_name* is not in :data:`_SYSTEM_ENTRIES`.
    """
    if entry_name not in _SYSTEM_ENTRIES:
        raise KeyError(
            f"Unknown system memory entry {entry_name!r}. "
            f"Known entries: {sorted(_SYSTEM_ENTRIES) or '(none registered yet)'}"
        )
