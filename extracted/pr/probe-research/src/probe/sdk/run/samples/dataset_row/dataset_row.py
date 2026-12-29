"""What a sample says of the dataset row it ran: its `dataset_name`, the send-time gate for that and the context limit
(twin: app/capture/clients/versions), and the one warning when the row has no ID of its own."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .....foundation.safe_warn import safe_warn as _diagnostics
from .....generated.samples import SFT_EVAL_KEY_PREFIX, SampleSplit
from .....generated.samples.samples import cut_dataset_name

#: The server feature that stores both gated fields; any other server drops them with a 2xx.
DATASET_NAME_FEATURE = "samples_dataset_name"
DATASET_NAME = "dataset_name"
SAMPLING, CONTEXT_LIMIT = "sampling", "max_context_tokens"
#: A task key made from the prompt, because the dataset row named no ID: the same prefix in every integration.
PROMPT_KEY_PREFIX = "prompt:"
#: "missing task id" once this process warned about it.
_WARNED: set[str] = set()


def fit_dataset_name(part: dict) -> None:
    """``part``'s dataset name as the contract keeps it (`cut_dataset_name`); off the part when nothing is left."""
    if DATASET_NAME in part:
        name = cut_dataset_name(part.pop(DATASET_NAME))
        if name is not None:
            part[DATASET_NAME] = name


def gate_dataset_name(body: dict, is_declared: Callable[[], bool]) -> dict:
    """``body`` as it is when no part holds a dataset name or a context limit, or the server declares
    `samples_dataset_name` (``is_declared``, asked only then; a failed ask raises, so the batch waits). Else both come
    off a copy and each sample still goes."""
    samples = body.get("samples")
    if not isinstance(samples, list) or not any(map(_has_gated_field, samples)) or is_declared():
        return body
    return {**body, "samples": [_drop_gated_fields(part) if _has_gated_field(part) else part for part in samples]}


def warn_missing_task_id(part: Mapping[str, Any]) -> None:
    """Once per process: a sample's task is named by its prompt, so an edited prompt starts a new task. Never for an
    SFT example: it is always keyed by its prompt, whatever `task_id` its row has (`trl/recorders/sft.py`)."""
    task_key = part.get("task_key")
    if "missing task id" in _WARNED or not isinstance(task_key, str) or not task_key.startswith(PROMPT_KEY_PREFIX):
        return
    if part.get("split") == SampleSplit.SFT or str(part.get("key")).startswith(SFT_EVAL_KEY_PREFIX):
        return
    _WARNED.add("missing task id")
    _diagnostics.warn(
        "probe: these tasks have no ID, so Probe names each one by its prompt: editing a prompt starts a new task, and "
        "its history is not carried over. Set `task_id` on each dataset row, from the dataset's own ID column."
    )


def _has_gated_field(part: Any) -> bool:
    return isinstance(part, Mapping) and (DATASET_NAME in part or _has_context_limit(part))


def _has_context_limit(part: Mapping[str, Any]) -> bool:
    sampling = part.get(SAMPLING)
    return isinstance(sampling, Mapping) and CONTEXT_LIMIT in sampling


def _drop_gated_fields(part: Mapping[str, Any]) -> dict:
    kept = {name: value for name, value in part.items() if name != DATASET_NAME}
    if _has_context_limit(part):
        kept[SAMPLING] = {name: value for name, value in part[SAMPLING].items() if name != CONTEXT_LIMIT}
        if not kept[SAMPLING]:
            del kept[SAMPLING]
    return kept
