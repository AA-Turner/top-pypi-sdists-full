"""What a finished optimization is asserted to have produced.

One definition, because the claim is made from two lanes — the Lambda-shaped loop
and the wasm one — and the two failures it can report are easy to conflate. They
were, and the conflation cost real time: an envelope that carried no score at all
was reported as a metric scoring zero, which pointed every reader at a closed SDK
packaging bug instead of at the worker that had stopped publishing the field
(CMP-832).
"""

from __future__ import annotations

from typing import Any

__all__ = ["assert_optimization_scored"]


def assert_optimization_scored(result: Any, baseline: float) -> None:
    """Assert a completed optimization reported a real score to its caller.

    Two distinct faults share this assertion, and each names itself:

    ``score is None``
        The terminal optimize envelope carried no ``best_score``. Nothing scored
        zero — the field is *absent*, which is a worker that finished a run without
        publishing what it found. The SDK reads ``best_score`` off the terminal
        poll (``cmpnd/optimization.py``), so the trail starts at whichever worker
        answered it, not at the metric.

    ``score == 0``
        The run really was scored, and scored nothing, while the same metric
        earned points locally — the CMP-321 shape: a packaged ``metric.py`` whose
        module-level constants did not survive packaging.

    Only meaningful once the local baseline earned points: a genuinely weak
    student that scores 0 in both places is neither fault, which is why
    ``baseline`` is a parameter rather than an assumption.
    """
    if baseline <= 0:
        return
    score = getattr(result, "score", None)
    assert score is not None, (
        f"local baseline={baseline:.3f} but the completed optimization reported no score at "
        f"all: `best_score` was absent from the terminal optimize envelope. This is not a "
        f"metric scoring zero — the run finished and the worker published nothing about what "
        f"it found, so its result deployment is the seed program under another name."
    )
    assert score > 0, (
        f"local baseline={baseline:.3f} but platform result.score={score} — the run was "
        f"scored server-side and earned nothing, which is the CMP-321 shape: a packaged "
        f"metric.py that lost its module-level constants scores 0 on the platform while "
        f"still scoring locally."
    )
