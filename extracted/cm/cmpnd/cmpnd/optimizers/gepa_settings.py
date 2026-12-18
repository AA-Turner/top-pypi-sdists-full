"""The ``dspy.GEPA`` settings a locally tracked run records in its ``config``.

A hosted run's record states every search setting it ran with, defaults included,
under the names ``dspy.GEPA`` takes them by. A local run records the same settings,
read from the optimizer the user built, so two runs that differ only in a setting
read differently on the platform, whichever kind of run each is.
"""

from __future__ import annotations

import inspect
import math
import os
from typing import Any

# The budget and logging settings a run records when it sets them.
_STATED_SETTINGS = ("auto", "max_full_evals", "max_metric_calls", "seed", "log_dir")

# The search settings a hosted run records, defaults included, plus failure_score, which
# dspy.GEPA scores a failed rollout with. Each is a dspy.GEPA attribute of the same name.
_SEARCH_SETTINGS = (
    "candidate_selection_strategy",
    "component_selector",
    "use_merge",
    "max_merge_invocations",
    "skip_perfect_score",
    "perfect_score",
    "failure_score",
    "add_format_failure_as_feedback",
)

# gepa_kwargs entries that instrument the run rather than set its search.
_NOT_SETTINGS = frozenset({"callbacks"})

# GEPA's own sampler, the one reflection_minibatch_size sizes, and the size it takes
# when none is given (gepa.api.optimize).
_EPOCH_SHUFFLED = "epoch_shuffled"
_GEPA_MINIBATCH_SIZE = 3

_MISSING = object()


def recorded_settings(gepa: Any) -> dict[str, Any]:
    """The settings of ``gepa``, a ``dspy.GEPA``, as its run record carries them.

    - The budget, ``seed`` and ``log_dir``, when set.
    - The search settings a hosted run records, as the optimizer holds them.
    - Each ``gepa_kwargs`` entry under its own name. GEPA takes these as given.
    - ``reflection_minibatch_size`` as GEPA used it: the optimizer's own size, or 3
      when it holds none, for GEPA's own sampler, and the size a ``batch_sampler``
      object reports for itself, or None, for a sampler of the user's.
    - ``reflection_model`` and ``reflection_sampling`` from the reflection LM, the
      keys a hosted run records it under.

    A path is recorded as its text. A value JSON cannot carry plainly is recorded
    by name: an object by its class name, a class or function by its own name, and
    a non-finite float as its text.
    """
    config: dict[str, Any] = {}
    for key in _STATED_SETTINGS:
        value = getattr(gepa, key, None)
        if value is not None:
            config[key] = _recordable(value)
    for key in _SEARCH_SETTINGS:
        value = getattr(gepa, key, _MISSING)
        if value is not _MISSING:
            config[key] = _recordable(value)

    gepa_kwargs = getattr(gepa, "gepa_kwargs", None) or {}
    for key, value in gepa_kwargs.items():
        if key not in _NOT_SETTINGS:
            config[key] = _recordable(value)
    config["reflection_minibatch_size"] = _minibatch_size_used(gepa, gepa_kwargs.get("batch_sampler", _EPOCH_SHUFFLED))

    config.update(_reflection_settings(getattr(gepa, "reflection_lm", None)))
    return config


def _minibatch_size_used(gepa: Any, sampler: Any) -> int | None:
    """The minibatch size GEPA reflects on, as ``gepa.api.optimize`` picks it."""
    if sampler == _EPOCH_SHUFFLED:
        size = getattr(gepa, "reflection_minibatch_size", None)
        return size or _GEPA_MINIBATCH_SIZE
    size = getattr(sampler, "minibatch_size", None)
    return size if isinstance(size, int) and not isinstance(size, bool) else None


def _reflection_settings(reflection_lm: Any) -> dict[str, Any]:
    """The reflection LM's model and sampling, under the keys a hosted run records."""
    if reflection_lm is None:
        return {}
    from .. import optimization
    from ..lm_configuration import lm_binding

    try:
        entry = lm_binding(reflection_lm, "reflection_lm", sampling_keys=optimization.SAMPLING_KEYS)
    except Exception:
        # A reflection LM the hosted binding cannot describe still has a model name.
        model = getattr(reflection_lm, "model", None)
        return {"reflection_model": model} if isinstance(model, str) and model else {}
    settings: dict[str, Any] = {"reflection_model": entry["model"]}
    if "sampling" in entry:
        settings["reflection_sampling"] = _recordable(entry["sampling"])
    return settings


def _recordable(value: Any) -> Any:
    """``value`` as JSON carries it, with what JSON cannot carry recorded by name."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, os.PathLike):
        # A path stays a path: the tracker finds checkpoints under log_dir.
        return os.fspath(value)
    if isinstance(value, (list, tuple)):
        return [_recordable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _recordable(item) for key, item in value.items()}
    if inspect.isclass(value) or inspect.isroutine(value):
        return getattr(value, "__name__", type(value).__name__)
    return type(value).__name__
