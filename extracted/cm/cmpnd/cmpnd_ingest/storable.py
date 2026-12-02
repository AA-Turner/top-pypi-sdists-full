"""The code points serve cannot store, and the one rule that strips them.

U+0000 (NUL) and lone UTF-16 surrogates are valid JSON, and valid in a Python str,
but the server cannot store either: a JSON column rejects both, and a NUL is rejected
by a plain text column too (it is valid UTF-8, but PostgreSQL text cannot hold it).
On a UTF-8 database these are the only such code points, so this is the complete set.
The SDK and every producer that installs this package without it strip them with this
rule rather than ship a payload the server must reject.
"""

from __future__ import annotations

import re

UNSTORABLE_CODEPOINTS = re.compile("[\x00\ud800-\udfff]")


def strip_unstorable(s: str) -> str:
    """Drop un-storable code points (U+0000, lone surrogates) from ``s``.

    Fast path: the C-level search returns ``None`` for the ~always-clean case,
    so no replacement string is built.
    """
    return UNSTORABLE_CODEPOINTS.sub("", s) if UNSTORABLE_CODEPOINTS.search(s) else s
