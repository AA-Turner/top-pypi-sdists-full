# SPDX-License-Identifier: Apache-2.0
"Selects the device used to fit Lloyd pools."

from __future__ import annotations

import torch

from tkv.calibrate_online import _SORT_CHUNK_SAMPLES

#: Device bytes one pooled sample costs, derived from the dtypes
#: :func:`_pool_for_fit` actually allocates rather than written down: the fp32
#: values, the fp32 sort output, and the sort's fp64 prefix sum. Deriving it
#: means a dtype change here cannot leave a stale constant behind.
_FIT_BYTES_PER_SAMPLE = (
    2 * torch.empty(0, dtype=torch.float32).element_size()
    + torch.empty(0, dtype=torch.float64).element_size()
)

#: What the presort costs ON TOP of the per-sample residency, and does not
#: scale with the pool: ``lloyd_presort`` sorts a bounded chunk at a time, so
#: the int64 permutation and cub's radix double-buffer are sized by the CHUNK,
#: not by the pool. Measured at 32.5 B per sample handed to one ``torch.sort``
#: (4090, torch 2.12), and the merge's rank buffers are smaller than that, so
#: the sort bounds the term.
_SORT_TRANSIENT_BYTES = 33 * _SORT_CHUNK_SAMPLES


def _widest_pool_samples(*per_layer_streams: dict[int, list[torch.Tensor]]) -> int:
    "Returns the sample count of the largest pool."
    widest = 0
    for streams in per_layer_streams:
        for runs in streams.values():
            if runs:
                widest = max(widest, sum(int(t.numel()) for t in runs))
    return widest


def resolve_fit_device(
    requested: torch.device,
    *per_layer_streams: dict[int, list[torch.Tensor]],
) -> torch.device:
    "Selects a device with sufficient memory for Lloyd fitting, falling back to CPU when needed."
    if requested.type != "cuda" or not torch.cuda.is_available():
        return requested
    samples = _widest_pool_samples(*per_layer_streams)
    if samples == 0:
        return requested
    need = samples * _FIT_BYTES_PER_SAMPLE + _SORT_TRANSIENT_BYTES
    free, _total = torch.cuda.mem_get_info(requested)
    if need <= free:
        return requested
    print(
        f"[tkv calib] Lloyd fit on CPU: the widest pool needs "
        f"{need / 2**20:.0f} MiB on {requested} and {free / 2**20:.0f} MiB is "
        f"free. An in-process fit runs against a serving engine that already "
        f"holds the card; set TKV_LLOYD_DEVICE to override."
    )
    return torch.device("cpu")


class _FitDevice:
    "Holds the fit device and downgrades to CPU after an allocation failure."

    __slots__ = ("device",)

    def __init__(self, device: torch.device) -> None:
        self.device = device

    def downgrade(self, need_samples: int) -> None:
        if self.device.type == "cpu":
            return
        print(
            f"[tkv calib] Lloyd fit fell back to CPU mid-fit: a pool of "
            f"{need_samples * _FIT_BYTES_PER_SAMPLE / 2**20:.0f} MiB would not "
            f"allocate on {self.device}. Every remaining layer fits on CPU."
        )
        self.device = torch.device("cpu")
