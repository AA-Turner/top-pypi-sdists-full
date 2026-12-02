# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Register TKV as a vLLM attention backend."

from tkv.integrations.vllm.plugin import register_tkv

# Auto-register on import so ``import tkv.integrations.vllm`` is
# enough in scripts that don't go through the entry-point loader. The
# ``vllm.general_plugins`` entry point in pyproject.toml is the
# preferred path. Guarded so CPU-only CI (no vLLM installed) can still
# import downstream test modules that reference the backend without
# trying to monkey-patch ``vllm.v1.worker``. A STOCK (non-fork) vLLM
# raises AttributeError on the fork-only ``TURBO_ATTN`` backend-enum
# slot — same situation (this vLLM can't host the backend), same skip.
try:
    register_tkv()
except (ImportError, AttributeError) as _e:
    if "vllm" not in str(_e) and "TURBO_ATTN" not in str(_e):
        raise
    import logging as _logging

    _logging.getLogger(__name__).info(
        "vLLM not importable or lacks the TURBO_ATTN slot (stock build); "
        "skipping TKV auto-register (%s)",
        _e,
    )
