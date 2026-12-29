"""The most tokens, prompt and replies together, one Miles sample could hold: the setting that would have stopped it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from probe.generated.samples.samples import to_context_limit

#: The limit the Harbor agent handed its trial, stamped on the sample by the agent function
#: (`connectors/miles/harbor_agent`, the same string). Its own key: the live wrap rewrites `probe_sampling` afterwards.
CONTEXT_LIMIT_KEY = "probe_context_limit"


@dataclass(frozen=True)
class ContextLimits:
    """The run's own limits, one per split; None where this Miles version or run sets none (never a default)."""

    #: `--max-seq-len` (`utils/args/configs/rollout.py:371`; the fork's agentic_tool_call has its own).
    max_seq_len: int | None = None
    #: The fork's `--rollout-max-context-len` / `--eval-max-context-len` (`utils/arguments.py:363,973`).
    train: int | None = None
    evaluation: int | None = None

    @classmethod
    def from_args(cls, args: Any, *, max_seq_len: Any, is_miles_generate: bool) -> ContextLimits:
        """Miles' own generate functions stop at the rollout limit on an eval too (`generate_endpoint_utils.py:47`);
        only a job's own function can read the eval one."""
        train = to_context_limit(getattr(args, "rollout_max_context_len", None))
        evaluation = None if is_miles_generate else to_context_limit(getattr(args, "eval_max_context_len", None))
        return cls(max_seq_len=to_context_limit(max_seq_len), train=train, evaluation=evaluation or train)

    def get_limit(self, sample: Any, metadata: Mapping[str, Any], split: str) -> int | None:
        """The limit this sample ran under: its Harbor agent's, else the lower of the run's `--max-seq-len` and its
        dataset's (`agentic_tool_call.py:75`), else its split's."""
        stamped = to_context_limit(metadata.get(CONTEXT_LIMIT_KEY))
        if stamped is not None:
            return stamped
        dataset_limit = to_context_limit(getattr(sample, "max_seq_len", None))
        limits = [limit for limit in (self.max_seq_len, dataset_limit) if limit is not None]
        return min(limits) if limits else self.evaluation if split == "eval" else self.train
