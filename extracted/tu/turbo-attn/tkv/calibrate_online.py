# SPDX-License-Identifier: Apache-2.0
"Per-layer codebook calibration from collected model values."

from __future__ import annotations

import json
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING

import torch

from tkv.core import _LLOYD_CONVERGENCE_TOL, _LLOYD_MAX_ITERS, padded_dim

#: Slice size for the fp64 bucket accumulation. Bounds the temporary to
#: 8 MiB per chunk rather than casting the whole value tensor.
_LLOYD_ACCUM_CHUNK = 1 << 20

#: The grid a scalar table's entries are fitted on. A table whose entries are
#: fp16 values is staged by the tensor-core decode bodies as one exact fp16
#: term (exact_table_one_term in _turbo_attn_decode_mma_wide.cuh) rather than
#: three. Recorded in a store entry's calibration meta (``centroid_grid``), so
#: a table fitted on the grid is told apart from an fp32 one.
CENTROID_GRID = "fp16"


def fp16_grid(centroids: torch.Tensor) -> torch.Tensor:
    """``centroids`` rounded to the nearest fp16 values, in their own dtype."""
    return centroids.to(torch.float16).to(centroids.dtype)


def grid_boundaries(centroids: list[float]) -> list[float]:
    """Nearest-centroid boundaries (midpoints, in fp32) of a sorted table."""
    c = torch.tensor(centroids, dtype=torch.float32)
    return ((c[:-1] + c[1:]) / 2).tolist()


def on_fp16_grid(centroids: list[float]) -> list[float]:
    """A fitted fp32 table moved to the fp16 grid, refusing one that the
    rounding would collapse (two entries onto one value)."""
    c = fp16_grid(torch.tensor(centroids, dtype=torch.float32))
    if not bool((c[1:] > c[:-1]).all()):
        raise ValueError(
            "rounding this table to fp16 merges entries: its spacing is below "
            "fp16 resolution at its scale"
        )
    return c.tolist()


if TYPE_CHECKING:
    from tkv.codec import TkvCodec

#: Max elements processed per ``collect`` call once a layer's reservoir is
#: full. Bounds the per-call reservoir-replacement work (and the count
#: increment) so a single large batch does not stall calibration.
_RESERVOIR_CHUNK = 1000


@dataclass
class OnlineCalibrator:
    "Collect and optimize per-layer codebook centroids."

    num_layers: int
    num_kv_heads: int
    head_dim: int
    bit_width: int = 4
    max_samples: int = 50000  # values per layer to keep (reservoir sampling)

    # Reservoir of actual post-rotation values per layer
    _k_samples: list = field(init=False, repr=False)
    _v_samples: list = field(init=False, repr=False)
    _k_counts: list = field(init=False, repr=False)
    _v_counts: list = field(init=False, repr=False)

    def __post_init__(self):
        """Allocate per-layer reservoir buffers and counters."""
        self._k_samples = [[] for _ in range(self.num_layers)]
        self._v_samples = [[] for _ in range(self.num_layers)]
        self._k_counts = [0] * self.num_layers
        self._v_counts = [0] * self.num_layers

    def collect(
        self,
        layer_idx: int,
        key: torch.Tensor,
        value: torch.Tensor,
        R_fwd_k: torch.Tensor,
        R_fwd_v: torch.Tensor,
        k_per_channel_scale: torch.Tensor | None = None,
        v_per_channel_scale: torch.Tensor | None = None,
    ) -> None:
        "Collect post-rotation key and value samples for a layer."
        pd = padded_dim(self.head_dim)

        for kv, r_fwd, scale, samples, counts in [
            (key, R_fwd_k, k_per_channel_scale, self._k_samples, self._k_counts),
            (value, R_fwd_v, v_per_channel_scale, self._v_samples, self._v_counts),
        ]:
            x = kv.to(torch.float32)
            if pd != self.head_dim:
                x = torch.nn.functional.pad(x, (0, pd - self.head_dim))
            if scale is not None:
                # Same order as the compress path: scale, THEN the norm reduce.
                x = x * (1.0 / scale.to(device=x.device, dtype=torch.float32))

            norms = x.norm(dim=-1, keepdim=True).clamp_min(1e-10)
            unit = x / norms
            r_fwd = r_fwd.to(device=unit.device, dtype=torch.float32)
            if r_fwd.dim() == 2:
                rotated = torch.matmul(unit, r_fwd)
            else:
                rotated = torch.einsum("nhd,hde->nhe", unit, r_fwd)

            # Flatten all values (N * H * pd) and subsample
            flat = rotated.reshape(-1).cpu()
            n = flat.shape[0]

            if counts[layer_idx] < self.max_samples:
                take = min(n, self.max_samples - counts[layer_idx])
                samples[layer_idx].append(flat[:take])
                counts[layer_idx] += take
            else:
                # Reservoir sampling: replace random elements
                chunk = min(n, _RESERVOIR_CHUNK)
                for i in range(chunk):
                    j = torch.randint(0, counts[layer_idx] + i + 1, (1,)).item()
                    if j < self.max_samples:
                        # Replace in the last chunk
                        last = samples[layer_idx][-1]
                        idx = j % last.shape[0]
                        last[idx] = flat[i]
                counts[layer_idx] += chunk

    def collect_for_codec(
        self,
        layer_idx: int,
        key: torch.Tensor,
        value: torch.Tensor,
        codec: TkvCodec,
    ) -> None:
        "Collect samples using the codec's scales and rotations."
        r_k = getattr(codec, "oscar_R_k_fwd", None)
        r_v = getattr(codec, "oscar_R_v_fwd", None)
        self.collect(
            layer_idx,
            key,
            value,
            codec.k_R_fwd if r_k is None else r_k,
            codec.v_R_fwd if r_v is None else r_v,
            k_per_channel_scale=codec.k_per_channel_scale,
            v_per_channel_scale=codec.v_per_channel_scale,
        )

    def has_enough(self, layer_idx: int, min_samples: int = 5000) -> bool:
        """True if both K and V reservoirs for ``layer_idx`` hold ``min_samples`` values."""
        return self._k_counts[layer_idx] >= min_samples and self._v_counts[layer_idx] >= min_samples

    def optimize(
        self,
        layer_idx: int,
        device: torch.device = torch.device("cpu"),
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        "Optimize per-layer key and value centroids from collected data."
        n_centroids = 1 << self.bit_width

        k_vals = torch.cat(self._k_samples[layer_idx])
        v_vals = torch.cat(self._v_samples[layer_idx])

        k_cent, k_bound = _lloyd_from_data(k_vals, n_centroids)
        v_cent, v_bound = _lloyd_from_data(v_vals, n_centroids)

        return (
            torch.tensor(k_cent, dtype=torch.float32, device=device),
            torch.tensor(k_bound, dtype=torch.float32, device=device),
            torch.tensor(v_cent, dtype=torch.float32, device=device),
            torch.tensor(v_bound, dtype=torch.float32, device=device),
        )

    def save(self, path: str | Path) -> None:
        """Save optimized centroids for all layers."""
        data = {
            "num_layers": self.num_layers,
            "num_kv_heads": self.num_kv_heads,
            "head_dim": self.head_dim,
            "bit_width": self.bit_width,
            "layers": {},
        }
        n_centroids = 1 << self.bit_width
        for l in range(self.num_layers):
            if not self.has_enough(l, min_samples=100):
                continue
            k_vals = torch.cat(self._k_samples[l])
            v_vals = torch.cat(self._v_samples[l])
            k_cent, k_bound = _lloyd_from_data(k_vals, n_centroids)
            v_cent, v_bound = _lloyd_from_data(v_vals, n_centroids)
            data["layers"][str(l)] = {
                "k_centroids": k_cent,
                "k_boundaries": k_bound,
                "v_centroids": v_cent,
                "v_boundaries": v_bound,
            }
        Path(path).write_text(json.dumps(data, indent=2))

    @classmethod
    def load_and_apply(
        cls,
        path: str | Path,
        codecs: dict[int, TkvCodec],
        device: torch.device,
    ) -> bool:
        "Load calibration data and apply centroids to matching codecs."
        try:
            text = Path(path).read_text()
        except OSError as e:
            raise RuntimeError(f"OnlineCalibrator: cannot read calibration file {path}: {e}") from e
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"OnlineCalibrator: calibration file {path} is not valid JSON: {e}"
            ) from e
        applied = 0
        for layer_str, layer_data in data.get("layers", {}).items():
            try:
                layer_idx = int(layer_str)
            except (TypeError, ValueError) as e:
                raise RuntimeError(
                    f"OnlineCalibrator: calibration file {path} has a non-integer "
                    f"layer key {layer_str!r}: {e}"
                ) from e
            if layer_idx not in codecs:
                continue
            codec = codecs[layer_idx]
            try:
                if "k_centroids" in layer_data:
                    codec.k_centroids = torch.tensor(
                        layer_data["k_centroids"], dtype=torch.float32, device=device
                    )
                    codec.k_boundaries = torch.tensor(
                        layer_data["k_boundaries"], dtype=torch.float32, device=device
                    )
                    applied += 1
                if "v_centroids" in layer_data:
                    codec.v_centroids = torch.tensor(
                        layer_data["v_centroids"], dtype=torch.float32, device=device
                    )
                    codec.v_boundaries = torch.tensor(
                        layer_data["v_boundaries"], dtype=torch.float32, device=device
                    )
            except (TypeError, ValueError, RuntimeError) as e:
                raise RuntimeError(
                    f"OnlineCalibrator: calibration file {path}: failed to build "
                    f"centroid tensors for layer {layer_idx} (bad dtype/shape/device): {e}"
                ) from e
        return applied > 0


#: Samples per sort chunk. Sorting is what makes the presort expensive in
#: DEVICE memory and the cost is not the output: ``torch.sort`` allocates an
#: int64 permutation nobody here reads plus cub's radix double-buffer, measured
#: at 32.5 B per sample against a 4 B result. That transient is proportional to
#: what is handed to one sort call, so it is bounded by sorting a fixed-size
#: chunk at a time and merging -- and bounding it is what decides whether an
#: in-process fit runs on the card or on the CPU. Below this size the split
#: would only add merge passes, so a small pool takes the plain sort.
_SORT_CHUNK_SAMPLES = 1 << 24

#: Elements per fp64 prefix-sum block. ``cumsum`` widening fp32 to fp64
#: materializes the widened copy first, so accumulating the whole array at once
#: costs a second full-size fp64 array on top of the answer. Blocking makes
#: that temporary block-sized; the running offset keeps the result identical to
#: the unblocked accumulation because fp64 addition of a block's exact prefix
#: to an exact offset is the same sequence of operations either way.
_PREFIX_BLOCK = 1 << 22


def _sorted_in_chunks(vals: torch.Tensor) -> torch.Tensor:
    "Sort values in chunks when needed to bound temporary memory."
    n = vals.numel()
    if n <= _SORT_CHUNK_SAMPLES:
        return vals.sort().values
    bounds = list(range(0, n, _SORT_CHUNK_SAMPLES)) + [n]
    parts = [vals[a:b].sort().values for a, b in pairwise(bounds)]
    out = torch.empty_like(vals)
    for c, part in enumerate(parts):
        rank = torch.arange(part.numel(), device=part.device, dtype=torch.int64)
        for j, other in enumerate(parts):
            if j != c:
                rank += torch.searchsorted(other, part, right=j < c)
        out[rank] = part
    return out


def _prefix_sum_into(presorted: torch.Tensor, presum: torch.Tensor) -> None:
    "Fill the prefix-sum array from sorted values."
    offset = torch.zeros((), dtype=torch.float64, device=presorted.device)
    for a in range(0, presorted.numel(), _PREFIX_BLOCK):
        block = presorted[a : a + _PREFIX_BLOCK].to(torch.float64)
        block.cumsum_(0).add_(offset)
        presum[a + 1 : a + 1 + block.numel()] = block
        offset = block[-1]


def lloyd_presort(values: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    "Build sorted values and their reusable prefix sum."
    vals = values.to(torch.float32).contiguous()
    presorted = _sorted_in_chunks(vals)
    presum = torch.zeros(presorted.numel() + 1, dtype=torch.float64, device=presorted.device)
    _prefix_sum_into(presorted, presum)
    return presorted, presum


def _lloyd_from_data(
    values: torch.Tensor,
    n_centroids: int,
    weights: torch.Tensor | None = None,
    max_iters: int = _LLOYD_MAX_ITERS,
    presorted: torch.Tensor | None = None,
    presum: torch.Tensor | None = None,
    init_centroids: torch.Tensor | list[float] | None = None,
    grid: str | None = CENTROID_GRID,
) -> tuple[list[float], list[float]]:
    """Fit centroids to data using Lloyd's algorithm, optionally weighted or initialized.

    With ``grid="fp16"`` the converged table is projected onto fp16 values and
    Lloyd continues on that grid, each M-step's means rounded to fp16, until
    the table is a fixed point of that step (or ``max_iters`` steps).
    ``grid=None`` returns the fp32 fit."""
    if grid not in (None, "fp16"):
        raise ValueError(f"grid must be None or 'fp16', got {grid!r}")
    vals = values.to(torch.float32).contiguous()
    n = vals.shape[0]
    device = vals.device
    if (presorted is None) != (presum is None):
        raise ValueError("presorted and presum must be supplied together")
    if presorted is not None and (
        presorted.numel() != n or presum.numel() != n + 1 or presorted.device != device
    ):
        raise ValueError(
            f"presort mismatch: values n={n} on {device}, presorted "
            f"n={presorted.numel()} on {presorted.device}, presum n={presum.numel()}"
        )

    # Pin fp32 explicitly on the accumulators: another test in the same
    # process can flip torch's global default dtype to bf16, which would make
    # scatter_add_ raise on the fp32 source.
    w = None if weights is None else weights.to(torch.float32).contiguous()
    if w is not None:
        assert w.shape == vals.shape, (w.shape, vals.shape)

    if init_centroids is not None:
        # Warm start: the seed is supplied, so neither quantile pick runs.
        centroids = torch.as_tensor(init_centroids, dtype=torch.float32, device=device).clone()
        if centroids.shape != (n_centroids,):
            raise ValueError(
                f"init_centroids has {tuple(centroids.shape)} entries, expected ({n_centroids},)"
            )
        centroids, _ = centroids.sort()
    elif w is None:
        # Quantile seeding from evenly spaced order statistics.
        sorted_vals = presorted
        if sorted_vals is None:
            sorted_vals, _ = vals.sort()
        indices = torch.linspace(0, n - 1, n_centroids + 2, device=device)[1:-1].long()
        centroids = sorted_vals[indices].clone()
    else:
        # Weighted-quantile seeding: CDF of weights, pick interior quantiles.
        sorted_vals, order = vals.sort()
        sorted_w = w[order]
        cdf = sorted_w.cumsum(0)
        cdf = cdf / cdf[-1].clamp_min(1e-20)
        q = torch.linspace(0, 1, n_centroids + 2, device=device)[1:-1]
        indices = torch.searchsorted(cdf, q).clamp(0, n - 1)
        centroids = sorted_vals[indices].clone()

    # The prefix-sum M-step needs plain per-run sums, which the weighted fit
    # does not have, so weighted fits keep the scatter_add accumulation.
    prefix_em = presorted is not None and w is None
    if prefix_em:
        first_edge = torch.zeros(1, dtype=torch.int64, device=device)
        last_edge = torch.full((1,), n, dtype=torch.int64, device=device)

    def lloyd_step(centroids: torch.Tensor) -> torch.Tensor:
        boundaries = (centroids[:-1] + centroids[1:]) / 2

        if prefix_em:
            # searchsorted(boundaries, x) <= j iff x <= boundaries[j], so bucket
            # j is exactly the sorted run presorted[edges[j]:edges[j + 1]).
            inner = torch.searchsorted(presorted, boundaries, right=True)
            edges = torch.cat([first_edge, inner, last_edge])
            denom = (edges[1:] - edges[:-1]).to(torch.float64)
            sums = presum[edges[1:]] - presum[edges[:-1]]
        else:
            sums = torch.zeros(n_centroids, device=device, dtype=torch.float64)
            denom = torch.zeros(n_centroids, device=device, dtype=torch.float64)
            for start in range(0, n, _LLOYD_ACCUM_CHUNK):
                stop = min(start + _LLOYD_ACCUM_CHUNK, n)
                # Bucketized per block. The accumulation below is chunked to
                # bound its fp64 temporaries; an int64 index for the whole pool
                # computed once above the loop is the same cost the chunking
                # exists to avoid.
                b = torch.searchsorted(boundaries, vals[start:stop]).clamp(0, n_centroids - 1)
                v = vals[start:stop].to(torch.float64)
                if w is None:
                    sums.scatter_add_(0, b, v)
                    denom.scatter_add_(0, b, torch.ones_like(v))
                else:
                    wc = w[start:stop].to(torch.float64)
                    sums.scatter_add_(0, b, v * wc)
                    denom.scatter_add_(0, b, wc)

        # An empty bucket divides by a stand-in 1.0 and is then discarded in
        # favour of its current centroid, which freezes it in place.
        nonempty = denom > 0
        means = (sums / torch.where(nonempty, denom, torch.ones_like(denom))).to(centroids.dtype)
        return torch.where(nonempty, means, centroids)

    for _ in range(max_iters):
        new_centroids = lloyd_step(centroids)
        max_shift = (centroids - new_centroids).abs().max().item()
        centroids = new_centroids
        if max_shift < _LLOYD_CONVERGENCE_TOL:
            break

    if grid == "fp16":
        centroids = fp16_grid(centroids.sort().values)
        for _ in range(max_iters):
            new_centroids = fp16_grid(lloyd_step(centroids))
            if torch.equal(new_centroids, centroids):
                break
            centroids = new_centroids
        on_fp16_grid(centroids.sort().values.tolist())

    centroids, _ = centroids.sort()
    boundaries = (centroids[:-1] + centroids[1:]) / 2
    return centroids.tolist(), boundaries.tolist()


def _lloyd_from_data_weighted(
    values: torch.Tensor,
    weights: torch.Tensor,
    n_centroids: int,
    max_iters: int = _LLOYD_MAX_ITERS,
    init_centroids: torch.Tensor | list[float] | None = None,
) -> tuple[list[float], list[float]]:
    """Lloyd's with per-sample weights. See :func:`_lloyd_from_data`."""
    return _lloyd_from_data(
        values,
        n_centroids,
        weights=weights,
        max_iters=max_iters,
        init_centroids=init_centroids,
    )
