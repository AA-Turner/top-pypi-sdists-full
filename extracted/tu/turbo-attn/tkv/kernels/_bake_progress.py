# SPDX-License-Identifier: Apache-2.0
"""Expose pool progress in the explicit bake CLI, without noisy serving logs."""

from __future__ import annotations

import contextlib
import logging
import sys
from collections.abc import Iterator
from typing import TextIO


@contextlib.contextmanager
def visible_bake_progress(stream: TextIO | None = None) -> Iterator[None]:
    logger = logging.getLogger("tkv.kernels._parallel_bake")
    level, propagate = logger.level, logger.propagate
    handler = logging.StreamHandler(stream if stream is not None else sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    try:
        yield
    finally:
        logger.removeHandler(handler)
        handler.close()
        logger.setLevel(level)
        logger.propagate = propagate
