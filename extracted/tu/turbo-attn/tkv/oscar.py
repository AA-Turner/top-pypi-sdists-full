# SPDX-License-Identifier: Apache-2.0
"Data-driven rotations for OSCAR-basis calibration and serving."

from __future__ import annotations

import logging
import math
from dataclasses import dataclass

import torch

logger = logging.getLogger(__name__)

__all__ = [
    "attach_for_calibration",
    "bit_reversal_index",
    "installed_table",
    "load_rotation_file",
    "rotation_file_meta",
    "oscar_enabled",
    "set_oscar_table",
    "OscarTable",
]


def oscar_enabled() -> bool:
    """Whether an OSCAR rotation is installed in this process."""
    return _INSTALLED is not None


def bit_reversal_index(n: int) -> torch.Tensor:
    "Return indices for the bit-reversal permutation of a power-of-two size."
    if n & (n - 1):
        raise ValueError(f"bit_reversal_index requires a power of 2, got {n}")
    bits = int(math.log2(n))
    idx = torch.arange(n, dtype=torch.long)
    out = torch.zeros(n, dtype=torch.long)
    for b in range(bits):
        out |= ((idx >> b) & 1) << (bits - 1 - b)
    return out


def _hadamard(n: int, device: torch.device) -> torch.Tensor:
    "Return the normalized Sylvester Hadamard matrix."
    from tkv.core import _get_hadamard

    return _get_hadamard(n, device).to(dtype=torch.float32)


@dataclass
class OscarTable:
    "Per-layer, per-side OSCAR pre-rotation matrices."

    pre: dict[int, dict[str, torch.Tensor]]
    meta: dict

    def has(self, layer_idx: int, side: str) -> bool:
        return layer_idx in self.pre and side in self.pre[layer_idx]

    def pre_matrix(self, layer_idx: int, side: str, device, dtype=torch.float32):
        "Return this layer and side's pre-rotation matrix, or None."
        if not self.has(layer_idx, side):
            return None
        mat = _shard_of(self.pre[layer_idx][side])
        return mat.to(device=device, dtype=dtype).contiguous()

    def r_fwd(self, layer_idx: int, side: str, device, dtype=torch.float32):
        """Return the full forward rotation ``(U . P_br) @ H`` (H_kv, D, D)."""
        pre = self.pre_matrix(layer_idx, side, device, torch.float32)
        if pre is None:
            return None
        H = _hadamard(pre.shape[-1], torch.device(device))
        return torch.matmul(pre, H).to(dtype).contiguous()


#: The rotation installed in this process, or ``None`` (the Hadamard).
_INSTALLED: OscarTable | None = None

#: This process's KV-head shard as ``(offset, count)``, or ``None`` for the
#: whole model. Set by an engine that shards the KV heads across ranks.
_HEAD_SHARD: tuple[int, int] | None = None


def set_head_shard(offset: int | None, count: int | None = None) -> None:
    "Set the KV-head shard served by this process."
    global _HEAD_SHARD
    if offset is None:
        _HEAD_SHARD = None
        return
    if count is None or int(count) <= 0 or int(offset) < 0:
        raise ValueError(
            f"head shard must be a non-negative offset and a positive count, got {(offset, count)}"
        )
    _HEAD_SHARD = (int(offset), int(count))


def head_shard() -> tuple[int, int] | None:
    """This process's KV-head shard, or ``None`` for the whole model."""
    return _HEAD_SHARD


def kv_head_shard(tp_rank: int, tp_size: int, total_kv_heads: int) -> tuple[int, int] | None:
    "Return the KV-head shard held by a tensor-parallel rank."
    if tp_size <= 1:
        return None
    if total_kv_heads >= tp_size:
        count = total_kv_heads // tp_size
        return tp_rank * count, count
    return tp_rank // (tp_size // total_kv_heads), 1


def declare_tp_head_shard(tp_rank: int, tp_size: int) -> tuple[int, int] | None:
    "Declare the tensor-parallel rank's KV-head shard."
    table = _INSTALLED
    if table is None or not table.pre:
        return None
    total = int(next(iter(next(iter(table.pre.values())).values())).shape[0])
    shard = kv_head_shard(tp_rank, tp_size, total)
    if shard is not None:
        set_head_shard(*shard)
        logger.info(
            "TKV OSCAR rotation: rank %d of %d serves KV heads [%d, %d) of %d",
            tp_rank,
            tp_size,
            shard[0],
            shard[0] + shard[1],
            total,
        )
    return shard


def _shard_of(mat: torch.Tensor) -> torch.Tensor:
    "Return the rows of a matrix for this process's KV-head shard."
    if _HEAD_SHARD is None:
        return mat
    off, cnt = _HEAD_SHARD
    if mat.shape[0] == cnt:
        return mat
    if mat.shape[0] < off + cnt:
        raise ValueError(
            f"OSCAR rotation carries {mat.shape[0]} KV heads; this process serves "
            f"heads [{off}, {off + cnt}) and cannot take its shard from it"
        )
    return mat[off : off + cnt]


def _orthogonality_error(t: torch.Tensor) -> float:
    "Compute the maximum orthogonality error of a matrix stack."
    u = t.detach().to(device="cpu", dtype=torch.float64)
    eye = torch.eye(u.shape[-1], dtype=torch.float64, device=u.device)
    return float((torch.matmul(u, u.transpose(-1, -2)) - eye).abs().max())


def _validated_pre(pre_raw: dict) -> dict[int, dict[str, torch.Tensor]]:
    "Validate the shape and orthogonality of pre-rotation matrices."
    pre: dict[int, dict[str, torch.Tensor]] = {}
    for lk, sides in pre_raw.items():
        li = int(lk)
        pre[li] = {}
        for side, mat in sides.items():
            t = torch.as_tensor(mat).detach().float()
            if t.dim() != 3 or t.shape[-1] != t.shape[-2]:
                raise ValueError(
                    f"OSCAR rotation layer {li} side {side}: expected (H_kv, D, D), "
                    f"got {tuple(t.shape)}"
                )
            err = _orthogonality_error(t)
            if err > 1e-3:
                raise ValueError(
                    f"OSCAR rotation layer {li} side {side} is not orthogonal "
                    f"(max |U U^T - I| = {err:.3e})"
                )
            pre[li][side] = t.contiguous()
    return pre


def set_oscar_table(
    pre: dict[int, dict[str, torch.Tensor]] | None,
    *,
    meta: dict | None = None,
) -> None:
    "Install an in-memory rotation, or clear the installed rotation with None."
    global _INSTALLED
    if pre is None:
        _INSTALLED = None
        return
    _INSTALLED = OscarTable(pre=_validated_pre(pre), meta=dict(meta or {}))


def installed_table() -> OscarTable | None:
    """The installed rotation, or ``None`` when serving/fitting the Hadamard."""
    return _INSTALLED


def load_rotation_file(path: str) -> dict[int, dict[str, torch.Tensor]]:
    "Load and validate pre-rotation matrices from a rotation file."
    blob = torch.load(path, map_location="cpu", weights_only=False)
    return _validated_pre(blob["pre"])


def rotation_file_meta(path: str) -> dict:
    "Return metadata and file hash for a rotation file."
    import hashlib

    blob = torch.load(path, map_location="cpu", weights_only=False)
    meta = {k: v for k, v in (blob.get("meta") or {}).items() if k != "spectra"}
    if "source" in meta:
        meta["method"] = meta.pop("source")
    with open(path, "rb") as fh:
        meta["file_sha256"] = hashlib.sha256(fh.read()).hexdigest()
    meta["source"] = str(path)
    return meta


def attach_to_ops(ops, layer_idx: int) -> bool:
    "Install a layer's OSCAR matrices on a codec; return whether any were installed."
    table = _INSTALLED
    if table is None:
        return False
    from tkv.config import fuse_qrot_explicit, tkv_flags

    if fuse_qrot_explicit() and tkv_flags().fuse_qrot:
        raise RuntimeError(
            "An OSCAR rotation requires TKV_FUSE_QROT=0 (or unset -- it "
            "auto-disables per layer whenever OSCAR is attached to that "
            "layer, see tkv.runtime._attend_config._layer_fuse_q_rot_default): "
            "the fused Q-rotation kernel bakes the Hadamard into its "
            "prologue, so it cannot apply a data-driven rotation and Q "
            "would land in a different basis than K. TKV_FUSE_QROT is "
            "explicitly set to a truthy value here, overriding the "
            "auto-derived default -- unset it or set it to 0 to use OSCAR."
        )
    installed = False
    for side in ("k", "v"):
        pre = table.pre_matrix(layer_idx, side, "cpu")
        if pre is None:
            continue
        setattr(ops, f"oscar_pre_{side}", pre)
        setattr(ops, f"oscar_R_{side}_fwd", table.r_fwd(layer_idx, side, "cpu"))
        installed = True
    return installed


def attach_for_calibration(ops, cal, *, layer_key: object) -> bool:
    "Install the rotation matching a parsed calibration's codebooks; return whether installed."
    if not oscar_enabled():
        return False
    idx = getattr(cal, "rotation_layer_idx", None)
    if idx is None:
        raise RuntimeError(
            f"TKV layer {layer_key!r}: an OSCAR rotation is configured but this "
            f"layer's parsed calibration carries no rotation_layer_idx, so there "
            f"is no index to look its rotation up by. A draft head gets one from "
            f"its draft_head_layers spec's alias_to_layer; every other layer gets "
            f"its own index. Re-parse via tkv.runtime.parse_layer_calibration."
        )
    if attach_to_ops(ops, int(idx)):
        return True
    table = _INSTALLED
    covered = sorted(table.pre) if table is not None else []
    fit = getattr(cal, "fit_rotation_sha256", None)
    src = (table.meta.get("source") if table is not None else None) or "<none>"
    raise RuntimeError(
        f"TKV layer {layer_key!r} took calibrated codebooks"
        + (f" fit against OSCAR rotation {fit[:12]}" if fit else "")
        + f", but rotation {src!r} covers no layer {int(idx)} "
        f"(it covers {covered}). Serving this layer would quantize and "
        f"dequantize in the bare Hadamard basis while reading a codebook fit "
        f"in the OSCAR one -- silently wrong, not loudly broken. Fit a rotation "
        f"that covers this layer, or serve the store's Hadamard basis."
    )
