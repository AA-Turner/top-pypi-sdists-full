"""Whether a paper says where it was found."""

from __future__ import annotations

from ...compat import StrEnum


class PaperLineageState(StrEnum):
    """The two states a paper can DECLARE. The third state is the column's NULL.

    NULL is UNKNOWN -- nobody asked. Every row written before 0180, and every row
    from a client too old to send the field. It is not a member here precisely
    because it is not something a caller can assert: absence of an answer cannot
    be spelled as an answer.

    Collapsing NULL into `NONE` would make every legacy row indistinguishable
    from a deliberate root, and the graph could never be cleaned up afterwards.
    """

    #: The agent looked and there was no parent (a bare search, or a human handing
    #: over a link): a POSITIVE claim of absence, so it is stored and must not
    #: render like NULL.
    NONE = "none"
    #: At least one edge exists. Maintained by the write path, never sent by a
    #: caller (asserting `declared` without an edge claims a chain that is not there).
    DECLARED = "declared"
