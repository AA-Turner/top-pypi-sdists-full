# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Read resolved SGLang server arguments."

from __future__ import annotations

from typing import Any


def resolved_args(server_args: Any) -> Any:
    "Return the resolved server arguments, or the original arguments when resolution is unavailable."
    if server_args is None:
        return None
    try:
        from sglang.srt.arg_groups.overrides import resolved_view
    except ImportError:
        return server_args
    return resolved_view(server_args)


def runner_args(runner: Any) -> Any:
    """:func:`resolved_args` of ``runner.server_args`` (``None`` without one)."""
    return resolved_args(getattr(runner, "server_args", None))


def cuda_graph_max_bs(server_args: Any) -> int:
    "Return the decode CUDA-graph batch ceiling, or 0 if unavailable."
    try:
        from sglang.srt.runtime_context import get_exec

        bs = get_exec().graph.cuda_graph_config.decode.max_bs
        if bs:
            return int(bs)
    except Exception:
        pass
    for name in ("cuda_graph_max_bs_decode", "cuda_graph_max_bs"):
        bs = getattr(server_args, name, None)
        if bs:
            return int(bs)
    return 0
