# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Constants for marginal calibration measurement and drift objectives."

from __future__ import annotations

from tkv.config import tkv_flags

# Canonical calibration basket — 6 domains, sampled equally via round-robin.
# The English-dominant DOMAIN_COUNTS basket is available as opt-in (pass
# ``domain_counts=`` explicitly); the default uses this balanced set.
V33_DEFAULT_DOMAINS: tuple[str, ...] = (
    "en_code_python",
    "en_wiki_prose",
    "en_math_reasoning",
    "en_agentic_toolcall",
    "zh_prose",
    "fr_prose",
)

# The width lattice a marginal can move a slot across: the codec's own range.
MIN_BITS: int = 2
MAX_BITS: int = 8

# Top-K vocab restriction for the drift KL numerator (TKV_SOLVER_TOPK); 0 is
# full vocabulary.
TOPK: int = tkv_flags().solver_topk
