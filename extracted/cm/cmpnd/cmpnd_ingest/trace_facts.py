"""The facts a trace reports: its start, its label changes and its completion.

Each fact is an immutable value with its own identity, so serve keeps a resend of one
fact as a replay. ``bodies`` writes them into the trace routes' bodies.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID, uuid4

#: How a span or a trace ended.
Outcome = Literal["ok", "error"]

# One label's value: a string, or a list of strings kept as a tuple.
LabelValue = str | tuple[str, ...]

#: The most keys a trace's labels hold, and the most one fact's labels section
#: names, set and removed together. Past it serve keeps the first that many and
#: drops the rest.
MAX_LABEL_KEYS = 128
#: The longest string value, or list element, in UTF-8 bytes.
MAX_LABEL_VALUE_BYTES = 256
#: The most elements a list value holds.
MAX_LABEL_LIST_LENGTH = 32


def utf8_length(text: str) -> int | None:
    """The UTF-8 length of ``text``, or None when it holds a lone surrogate."""
    try:
        return len(text.encode("utf-8"))
    except UnicodeEncodeError:
        return None


def label_value_problem(key: str, value: LabelValue) -> str | None:
    """Why a normalized label ``value`` breaks a cap serve applies, or None.

    The one statement of the value caps every producer applies before it sends a
    label, so a producer can tell which labels serve would drop.
    """
    strings = (value,) if isinstance(value, str) else value
    if not isinstance(value, str) and not 1 <= len(value) <= MAX_LABEL_LIST_LENGTH:
        return f"label {key!r} must hold 1 to {MAX_LABEL_LIST_LENGTH} values, got {len(value)}"
    for text in strings:
        length = utf8_length(text)
        if length is None:
            return f"label {key!r} holds a value that is not valid UTF-8"
        if length > MAX_LABEL_VALUE_BYTES:
            return f"label {key!r} holds a value of {length} bytes, past the {MAX_LABEL_VALUE_BYTES}-byte cap"
    return None


@dataclass(frozen=True)
class LabelsChange:
    """Whole label keys set or removed. A list value replaces the key's whole list."""

    set_items: tuple[tuple[str, LabelValue], ...] = ()
    remove: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if set(self.remove).intersection(key for key, _ in self.set_items):
            raise ValueError("a label cannot be both set and removed")

    @classmethod
    def between(cls, previous: Mapping[str, LabelValue], current: Mapping[str, LabelValue]) -> LabelsChange | None:
        assigned = tuple(sorted((key, value) for key, value in current.items() if previous.get(key) != value))
        removed = tuple(sorted(previous.keys() - current.keys()))
        return cls(assigned, removed) if assigned or removed else None

    @classmethod
    def sections_between(
        cls, previous: Mapping[str, LabelValue], current: Mapping[str, LabelValue]
    ) -> tuple[LabelsChange, ...]:
        """The change from ``previous`` to ``current``, as sections serve keeps whole.

        Each section names at most :data:`MAX_LABEL_KEYS` keys, set and removed
        together, so serve's per-fact cap drops none of them. A trace's first labels
        always fit one section, as a trace holds no more keys than that. Only a later
        change that removes some keys and sets others can name more, up to twice the
        cap. The removals come first, in byte order, then the assignments in byte
        order: a fold that applies the sections in order never holds more keys than
        the larger of the two maps, so its per-trace cap leaves out no assignment
        either. Empty when nothing changed.
        """
        change = cls.between(previous, current)
        if change is None:
            return ()
        cap = MAX_LABEL_KEYS
        if len(change.set_items) + len(change.remove) <= cap:
            return (change,)
        named: list[tuple[str, LabelValue | None]] = [(key, None) for key in change.remove]
        named.extend(change.set_items)
        out: list[LabelsChange] = []
        for start in range(0, len(named), cap):
            chunk = named[start : start + cap]
            out.append(
                cls(
                    tuple((key, value) for key, value in chunk if value is not None),
                    tuple(key for key, value in chunk if value is None),
                )
            )
        return tuple(out)


@dataclass(frozen=True)
class MetadataFact:
    """One independently identified change to a trace's labels."""

    labels: LabelsChange
    fact_id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class CompletionFact:
    """How a trace ended: when, with what outcome, and how long it ran."""

    producer_sequence: int
    end_time: str
    status: Outcome
    error_message: str
    duration_ns: int
    fact_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not 0 < self.producer_sequence <= 2**63 - 1:
            raise ValueError("producer_sequence must be a positive signed 64-bit integer")


@dataclass(frozen=True)
class StartedFact:
    """What a trace states once, when it starts: its identity, signature and run links."""

    start_time: str | None
    signature_name: str | None
    signature_summary: str | None
    signature_input_fields: tuple[str, ...]
    signature_output_fields: tuple[str, ...]
    signature_input_field_types: tuple[str, ...]
    signature_output_field_types: tuple[str, ...]
    component_signatures_json: str
    deployment_id: str | None
    eval_run_id: str | None
    optimization_run_id: str | None
    compiled_from_run_id: str | None
    root_span_type: str | None
    # Declared program id; trails the other fields because it has a default, and
    # is left out of the creation payload when None, as deployment_id is.
    program_id: str | None = None
    deployment_run_id: str | None = None
    fact_id: UUID = field(default_factory=uuid4)
