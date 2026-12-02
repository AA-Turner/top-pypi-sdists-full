# SPDX-License-Identifier: Apache-2.0
"Warn about ignored settings in the vLLM backend."

from __future__ import annotations

from typing import Any

from tkv.config import tkv_flags
from tkv.integrations.vllm._vllm_compat import get_logger

try:
    from vllm.config import get_current_vllm_config_or_none
except ImportError:  # vLLM absent (CPU unit tests); the engine config is unknown

    def get_current_vllm_config_or_none():
        return None


logger = get_logger(__name__)

_warned: set[str] = set()


def _warn_once(key: str, msg: str, *args: Any) -> None:
    if key not in _warned:
        _warned.add(key)
        logger.warning(msg, *args)


def warn_ignored_flags() -> None:
    """Warn for TKV flags the vLLM backend accepts but does not read."""
    if tkv_flags().page_size:
        _warn_once(
            "page_size",
            "TKV_PAGE_SIZE=%d is ignored on vLLM: the page size comes from the engine's "
            "--block-size. The flag applies to SGLang only.",
            tkv_flags().page_size,
        )
