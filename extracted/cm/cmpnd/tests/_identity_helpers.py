"""Convenience wrappers for tests that exercise signature variation.

The production hash API takes a live ``dspy.Module``. Many tests
historically called a signature-only shim; these helpers route the
same intent through a real module so the assertions exercise the
production path.
"""

from typing import Any

import dspy

from cmpnd.identity import compute_program_hash


def program_hash_for_sig(signature: Any) -> int:
    """Hash a bare signature by wrapping it as ``dspy.Predict(signature)``.

    Returns the same hash a single-Predict program would emit; tests that
    only vary the signature shape (rename, type change, field reorder)
    use this as a one-liner. ``None`` short-circuits to 0 to preserve the
    pre-IR test contract.
    """
    if signature is None:
        return 0
    return compute_program_hash(dspy.Predict(signature)) or 0


def program_hash_for_predicts(children: list[tuple[str, Any]]) -> int:
    """Hash a list of ``(name, signature)`` children as a composite of Predicts.

    Builds an ad-hoc ``dspy.Module`` with each child as a named ``Predict``
    attribute and hashes it; matches the shape of a user-defined composite
    program.
    """
    module = dspy.Module()
    for name, sig in children:
        setattr(module, name, dspy.Predict(sig))
    return compute_program_hash(module) or 0
