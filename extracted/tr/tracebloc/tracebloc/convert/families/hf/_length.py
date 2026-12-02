"""The chosen sequence length, as the converter's report records it."""

from __future__ import annotations

from tracebloc.convert.interfaces import Provenance, SourcedValue, ValueSource
from tracebloc.utils.sequence_length import LengthSource, SequenceLength


def sourced_sequence_length(length: SequenceLength) -> SourcedValue:
    """The chosen sequence length as the converter's report records it."""
    where = {
        LengthSource.DATASET: ValueSource.DATASET,
        LengthSource.DEFAULT: ValueSource.DEFAULT,
    }.get(length.source, ValueSource.MODEL)
    detail = f"{length.source}: {length.detail}" if length.detail else str(length.source)
    return SourcedValue(length.value, Provenance(where, detail))
