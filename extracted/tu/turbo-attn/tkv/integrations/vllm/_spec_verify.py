# SPDX-License-Identifier: Apache-2.0
"Helpers for determining speculative verification width."

from __future__ import annotations

from typing import Any


def spec_verify_width(vllm_config: Any) -> int:
    "Return the maximum verification width for a vLLM configuration."
    spec = getattr(vllm_config, "speculative_config", None) if vllm_config is not None else None
    if spec is None:
        return 1
    return 1 + int(getattr(spec, "num_speculative_tokens", 0) or 0)
