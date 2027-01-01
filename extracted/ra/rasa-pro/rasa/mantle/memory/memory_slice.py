"""A scoped, write-through view of conversation memory.

Shared by every surface that lets author code read and write memory for the
active skill, so the access contract lives in one place.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from rasa.mantle.memory.manager import MemoryAccessError, MemoryWriteError
from rasa.mantle.tools.memory_keys import tool_memory_key_scoping_message

if TYPE_CHECKING:
    from rasa.mantle.memory.manager import MemoryManager


def _normalize_scoped_tool_memory_key(entry: str, *, for_write: bool) -> str:
    """Return a stripped scoped key or raise when *entry* is not tool-scoped."""
    normalized = entry.strip()
    message = tool_memory_key_scoping_message(normalized)
    if message is None:
        return normalized
    if for_write:
        raise MemoryWriteError(message)
    raise MemoryAccessError(message)


class MemorySlice:
    """A scoped, write-through slice of conversation memory for one tool call.

      Bound to one skill, this is the tool-facing slice of memory for reading
      and writing conversation state. The skill is the active stack frame's
      skill unless the engine passed an explicit invocation scope (memory
      validation tools during correction of a skill-scoped field).

      ``get`` and ``set`` accept **scoped** slot names only (``{skill_id}.{entry}``,
      ``project.{entry}``, or ``system.{entry}`` when readable), with the same
      visibility as conditions / ``read_all``. Bare entry names and DSL prefixes
    such as ``memory.`` or ``session.`` are rejected at runtime (train checks
    string literals only). Cross-skill writes are rejected.

      ``set`` writes through :class:`~rasa.mantle.memory.manager.MemoryManager`
      at call time — the value is validated against the skill's access contract
      and lands on the tracker immediately: ``None`` is a ``MemoryCleared``, and
      any other value (including ``False`` or ``0``) is a ``MemorySet``. ``get``
      returns the current value, unwrapped from its
      :class:`~rasa.mantle.memory.field.MemoryEntry`, or an optional caller
      default when the entry is denied, missing, or has no value.

      Tool functions should not construct this class directly; the runtime injects
      it via :attr:`ToolContext.memory`.
    """

    def __init__(self, memory: "MemoryManager", skill_id: str) -> None:
        self._memory = memory
        self._skill_id = skill_id

    def __deepcopy__(self, memo: dict[int, Any]) -> "MemorySlice":
        """Return this slice itself, so a copied payload keeps the live handle.

        Hook payloads are deep-copied before each hook runs. Copying the
        memory manager would copy the tracker behind it, and writes must land
        on the engine's own tracker.
        """
        return self

    def get(self, entry: str, default: Any = None) -> Any:
        """Return the current value of *entry*, or *default* when unset or denied.

        *entry* must be scoped (``project.{entry}`` or ``{skill_id}.{entry}``).
        A read denied
        by the skill's access contract (or outside the readable set) is treated
        as unset. A readable slot whose current value is ``None`` is also
        treated as unset — :meth:`MemoryManager.get` returns a
        :class:`~rasa.mantle.memory.field.MemoryEntry` with ``value=None`` in
        that case, not ``None`` itself.         Omit *default* to receive ``None``.
        Stored ``None`` cannot be distinguished from never-written and
        therefore also yields *default*, unlike ``dict.get``. An unscoped
        *entry* raises :class:`~rasa.mantle.memory.manager.MemoryAccessError`
        (it no longer falls through to *default*).

        Args:
            entry: Scoped memory name (``scope.entry``).
            default: Value returned when the entry is unset, ``None``, or
                unreadable.

        Returns:
            The stored value when it is not ``None``. Otherwise *default*
            (``None`` if the caller omitted it).

        Raises:
            MemoryAccessError: When *entry* is not scoped as ``scope.entry``.
        """
        entry = _normalize_scoped_tool_memory_key(entry, for_write=False)
        result = self._memory.get(self._skill_id, entry)
        if result is None or result.value is None:
            return default
        return result.value

    def get_declared(self, entry: str, default: Any = None) -> Any:
        """Return *entry* when it is a declared read, otherwise *default*.

        *entry* must be scoped like :meth:`get`. Unscoped or DSL-prefixed keys raise
        :class:`~rasa.mantle.memory.manager.MemoryAccessError`. Reads denied by the
        skill contract return *default*.

        Raises:
            MemoryAccessError: When *entry* is not scoped as ``scope.entry``.
        """
        entry = _normalize_scoped_tool_memory_key(entry, for_write=False)
        if not self._memory.entry_is_readable(self._skill_id, entry):
            return default
        return self.get(entry, default)

    def set(self, entry: str, value: Any) -> None:
        """Write *entry* → *value* through the memory system at call time.

        *entry* must be ``project.{entry}`` or ``{bound skill id}.{entry}``.
        Cross-skill qualified names are rejected.

        Raises:
            MemoryWriteError: When *entry* is not scoped, not declared, denied by
                the access contract, or otherwise rejected (see
                :class:`~rasa.mantle.memory.manager.MemoryManager`).
            rasa.mantle.memory.manager.MemoryValueError: When *value* does not
                fit the field's declared ``type`` or ``enum_values``. A lossless
                conversion is applied first, such as ``"4"`` for an ``int``
                field.
        """
        entry = _normalize_scoped_tool_memory_key(entry, for_write=True)
        self._memory.set(self._skill_id, entry, value)
