# SPDX-License-Identifier: Apache-2.0
"Boot-time calibration bootstrap for vLLM and SGLang integrations."

from __future__ import annotations

import logging
import os
from argparse import Namespace

from tkv.calibration import calibrate_centroids as _calibrate_centroids_module
from tkv.config import parse_asymmetric_bits, tkv_flags

logger = logging.getLogger(__name__)


def _flag_value(argv: list[str], flag: str) -> str | None:
    for i, a in enumerate(argv):
        if a == flag and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith(flag + "="):
            return a[len(flag) + 1 :]
    return None


def served_model_from_argv(argv: list[str]) -> str | None:
    "Return the model named in engine launch arguments, if any."
    for flag in ("--model-path", "--model"):
        value = _flag_value(argv, flag)
        if value:
            return value
    if "serve" in argv:
        tail = argv[argv.index("serve") + 1 :]
        return tail[0] if tail and not tail[0].startswith("-") else None
    return None


def serves_tkv_from_argv(argv: list[str]) -> bool:
    "Return whether launch arguments select TKV serving."
    dtype = _flag_value(argv, "--kv-cache-dtype") or ""
    backend = (_flag_value(argv, "--attention-backend") or "").lower().replace("_", "-")
    return dtype == "tkv" or (backend == "turbo-attn" and dtype not in ("tkv-bypass", "tkv-bf16"))


def maybe_bootstrap_calibration() -> None:
    "Generate a missing calibration file during boot when a model is configured."
    _flags = tkv_flags()
    file = _flags.calibration_file
    model = _flags.auto_calibrate_model
    if not file or os.path.exists(file) or not model:
        return
    raw_bits = tkv_flags().bits or "4"
    asym = parse_asymmetric_bits(raw_bits)
    bit_width = max(asym) if asym else int(float(raw_bits))
    num_tokens = max(1, _flags.autocal_num_tokens)
    num_runs = max(_flags.autocal_num_runs, -(-_flags.calib_min_unique_tokens // num_tokens))
    if num_runs != _flags.autocal_num_runs:
        logger.info(
            "TKV: raising TKV_AUTOCAL_NUM_RUNS %d -> %d so the bootstrap pools %d tokens, "
            "the TKV_CALIB_MIN_UNIQUE_TOKENS floor for K=8 tail coverage.",
            _flags.autocal_num_runs,
            num_runs,
            num_tokens * num_runs,
        )
    cent_args = Namespace(
        model=model,
        bit_width=bit_width,
        k_bit_width=None,
        v_bit_width=None,
        multi_bits=True,
        num_tokens=num_tokens,
        num_runs=num_runs,
        corpora=_flags.autocal_corpora,
        device="cuda",
        device_map=None,
        offload_folder=None,
        max_memory_per_gpu=None,
        cpu_max_memory=_flags.autocal_cpu_max_memory,
        output=file,
    )
    logger.info(
        "TKV: %s missing — bootstrapping via tkv.calibration.calibrate_centroids "
        "(model=%s, bit_width=%d)",
        file,
        model,
        bit_width,
    )
    try:
        _calibrate_centroids_module.calibrate_centroids(cent_args)
    except SystemExit as e:
        raise RuntimeError(
            f"TKV: calibration bootstrap for {model} refused to run: {e}. "
            "Fix the TKV_AUTOCAL_* settings or provide TKV_CALIBRATION_FILE."
        ) from e
    except Exception as e:
        logger.error(
            "TKV: calibration bootstrap failed (%s); calibration will not apply this run.",
            e,
        )
