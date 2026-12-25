# SPDX-License-Identifier: Apache-2.0
"Stage codec centroid tables for kernel use."

from __future__ import annotations

import torch

from tkv.core import codec_table_identity, codec_table_revision
from tkv.kernels.persistent_pool import persistent_pool


def require_stageable_codec_tables(sources, device, vq_mode: bool) -> None:
    "Reject codec tables requiring a host-to-device copy during graph capture."
    # ``is_current_stream_capturing`` needs a device to answer at all, and a
    # host without one cannot be capturing.
    if not torch.cuda.is_available() or not torch.cuda.is_current_stream_capturing():
        return
    stale = [name for name, t in sources if t is not None and (not t.is_cuda or t.device != device)]
    if not stale:
        return
    raise RuntimeError(
        f"TKV resolved its {'group-2 VQ ' if vq_mode else ''}codec "
        f"table(s) {stale} during CUDAGraph capture, and they are not on "
        f"{device}: staging them needs a host->device copy the capture cannot "
        "record. Migrate the codec tables onto the KV-cache device before "
        "capture — the engine's per-layer codec install is the place, and on a "
        "vq2 bundle it must migrate vq_k_centroids / vq_v_centroids alongside "
        "the scalar calibration buffers. Ensure each layer has executed at "
        "least one eager step before capture."
    )


def codec_table_stamp(source, what: str) -> tuple | None:
    "Return the identity and revision stamp for a codec table."
    if source is None:
        return None
    return (codec_table_identity(source), codec_table_revision(source, what))


def stage_codec_table(source, device, *, flatten: bool) -> torch.Tensor:
    "Convert a codec table to contiguous fp32 on the target device, optionally flattening it."
    with torch.inference_mode(False), persistent_pool():
        staged = source.to(device=device).contiguous().float()
        return staged.reshape(-1) if flatten else staged


def codec_table_sources(ops, vq_mode_k: bool, vq_mode_v: bool) -> tuple:
    "Return the names and tables read by each layer side."
    return (
        (
            "vq_k_centroids" if vq_mode_k else "k_centroids",
            ops.vq_k_centroids if vq_mode_k else ops.k_centroids,
        ),
        (
            "vq_v_centroids" if vq_mode_v else "v_centroids",
            ops.vq_v_centroids if vq_mode_v else ops.v_centroids,
        ),
    )


def restage_codec_tables(ops, device, *, vq_mode_k: bool, vq_mode_v: bool, stamp):
    "Return the updated stamp and staged tables when the current stamp changes."
    sources = codec_table_sources(ops, vq_mode_k, vq_mode_v)
    fresh = (device, tuple(codec_table_stamp(t, name) for name, t in sources))
    if fresh == stamp:
        return None
    require_stageable_codec_tables(sources, device, vq_mode_k or vq_mode_v)
    (_, k_src), (_, v_src) = sources
    return (
        fresh,
        stage_codec_table(k_src, device, flatten=vq_mode_k),
        stage_codec_table(v_src, device, flatten=vq_mode_v),
    )
