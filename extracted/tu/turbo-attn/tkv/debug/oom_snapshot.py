# SPDX-License-Identifier: Apache-2.0
"Records CUDA memory snapshots on OOM or SIGUSR2."

from __future__ import annotations

import logging
import os
import signal
import sys
import time

logger = logging.getLogger(__name__)


def enable() -> None:
    "Enable CUDA memory history and snapshot handlers."
    import torch

    # max_entries caps the allocation-trace ring buffer: each entry carries a
    # Python stack, so the RAM the recording holds scales with it and the
    # oldest entries drop once it is full. Override via
    # VLLM_MEMORY_SNAPSHOT_MAX_ENTRIES for a longer or a cheaper recording.
    try:
        max_entries = int(os.environ.get("VLLM_MEMORY_SNAPSHOT_MAX_ENTRIES", "") or 200_000)
    except ValueError:
        max_entries = 200_000
    torch.cuda.memory._record_memory_history(
        max_entries=max_entries, context="all", stacks="python"
    )
    logger.info(
        "TKV: CUDA memory history recording ENABLED (pid=%d). "
        "OOM → /tmp/vllm_oom_<pid>_<ts>.pkl; SIGUSR2 → live snapshot",
        os.getpid(),
    )

    _OomError = torch.cuda.OutOfMemoryError
    _orig_oom_init = _OomError.__init__

    def _oom_init_with_dump(self, *args, **kwargs):
        path = f"/tmp/vllm_oom_{os.getpid()}_{int(time.time())}.pkl"
        try:
            torch.cuda.memory._dump_snapshot(path)
            # Print to stderr so it appears in docker logs even if the
            # logger is not configured yet in the worker.
            print(
                f"TKV: OOM snapshot dumped to {path} (view at https://pytorch.org/memory_viz)",
                file=sys.stderr,
                flush=True,
            )
        except Exception as e:
            print(f"TKV: failed to dump OOM snapshot: {e}", file=sys.stderr, flush=True)
        return _orig_oom_init(self, *args, **kwargs)

    _OomError.__init__ = _oom_init_with_dump

    def _sigusr2_snapshot(signum, frame):
        path = f"/tmp/vllm_mem_{os.getpid()}_{int(time.time())}.pkl"
        try:
            torch.cuda.memory._dump_snapshot(path)
            print(f"TKV: live memory snapshot → {path}", file=sys.stderr, flush=True)
        except Exception as e:
            print(f"TKV: failed to dump live snapshot: {e}", file=sys.stderr, flush=True)

    try:
        signal.signal(signal.SIGUSR2, _sigusr2_snapshot)
    except (ValueError, OSError):
        # SIGUSR2 unavailable in some contexts (non-main thread).
        pass
