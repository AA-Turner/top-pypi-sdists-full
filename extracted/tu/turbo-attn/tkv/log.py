# SPDX-License-Identifier: Apache-2.0
"""Apply ``TKV_LOG_LEVEL`` to tkv's loggers; the policy is in ``docs/logging.md``."""

from __future__ import annotations

import logging

from tkv.config import tkv_flags

__all__ = ["apply_log_level"]

#: The root of every tkv logger, and the name it takes under vLLM, whose logger
#: factory scopes names as ``vllm.<name>`` (``tkv.integrations.vllm._vllm_compat``).
LOGGER_ROOTS = ("tkv", "vllm.tkv")

_FORMAT = "%(levelname)s %(name)s: %(message)s"


def apply_log_level() -> None:
    "Set the configured log level on tkv loggers, if set."
    level = tkv_flags().log_level
    if not level:
        return
    for name in LOGGER_ROOTS:
        logging.getLogger(name).setLevel(level)
    root = logging.getLogger("tkv")
    if not root.handlers and not logging.getLogger().handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(_FORMAT))
        root.addHandler(handler)
