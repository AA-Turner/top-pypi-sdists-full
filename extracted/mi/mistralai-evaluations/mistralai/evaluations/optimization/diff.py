"""A trial's code diff, and the final one.

An optimizer that edits code (a candidate is a commit) passes ``ctx.evaluate(..., diff=...)``: one
unified patch from the parent trial to this one, as ``git diff <parent> <trial>`` prints it. Once it
knows its result, it can pass ``ctx.set_final_diff(...)``: the patch from the baseline to that result,
``git diff <baseline> <winner>``. The SDK never reads a repository; it only checks the text, drops
``GIT binary patch`` payloads and caps the size at a file boundary (``mistralai.evaluations._diff``)
before the patch is stored on the trial.
"""

from __future__ import annotations

from mistralai.evaluations._diff import MAX_DIFF_BYTES, PreparedDiff, prepare_diff

__all__ = ["FINAL_DIFF_PREFIX", "MAX_TRIAL_DIFF_BYTES", "TrialDiff", "prepare_final_diff", "prepare_trial_diff"]

# Largest patch stored on a trial, in UTF-8 bytes. Over it, whole files are dropped from the end.
MAX_TRIAL_DIFF_BYTES = MAX_DIFF_BYTES

TrialDiff = PreparedDiff

# The final diff is stored on the result's trial next to its own diff, as ``final_diff`` and, when
# cut, ``final_diff_truncated`` / ``final_diff_omitted_files``.
FINAL_DIFF_PREFIX = "final_"


def prepare_trial_diff(diff: object, *, gen: str, max_bytes: int = MAX_TRIAL_DIFF_BYTES) -> TrialDiff | None:
    """Check, clean and cap a trial's patch; see ``prepare_diff``. Warns at the optimizer line that
    called ``ctx.evaluate(diff=...)``."""
    return prepare_diff(diff, subject=f"The diff of trial {gen!r}", max_bytes=max_bytes, stacklevel=4)


def prepare_final_diff(diff: object, *, max_bytes: int = MAX_TRIAL_DIFF_BYTES) -> TrialDiff | None:
    """Check, clean and cap the baseline-to-result patch; see ``prepare_diff``. A blank patch gives
    ``None`` (no change). Warns at the optimizer line that called ``ctx.set_final_diff(...)``."""
    if diff is None:
        msg = "diff must be a str (a unified patch), got NoneType"
        raise TypeError(msg)
    return prepare_diff(diff, subject="The final diff", max_bytes=max_bytes, stacklevel=3)
