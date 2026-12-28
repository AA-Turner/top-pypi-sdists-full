# SPDX-License-Identifier: Apache-2.0
"Core TurboQuant quantization and rotation primitives."

from __future__ import annotations

import math
import threading

import torch

from tkv.errors import TkvConfigError

# ── Constants ────────────────────────────────────────────────────────────────

DEFAULT_SEED = 42
K_SEED_OFFSET = 0
V_SEED_OFFSET = 500

# Lloyd-Max refinement iteration cap. The loop's real exit is the
# ``_LLOYD_CONVERGENCE_TOL`` centroid-shift test in ``_lloyd_max_codebook``;
# the cap only bounds a run that never reaches it, and a run the cap truncates
# returns an under-converged codebook with no error. The small-sigma
# (1/sqrt(d)) Gaussian converges slowly near the optimum, so the cap sits well
# above the iteration count that test needs. It is paid once, in the offline
# bake (``scripts/gen_codebooks.py``; serving loads the resulting LUT), so a
# high cap costs serving nothing.
_LLOYD_MAX_ITERS = 2000
# Centroid-shift threshold for the Lloyd early-exit.
_LLOYD_CONVERGENCE_TOL = 1e-8

# Per-vector norms stored as bf16 in the vLLM slot layout. Must match
# tkv.integrations.vllm._layout_bytes::TKV_NORM_BYTES.
NORM_BYTES = 2


# ── Dimension helpers ────────────────────────────────────────────────────────


#: Head dims that are not a power of two and that the codec stores at their own
#: width. The rotation is block-diagonal (:func:`hadamard_blocks`: 80 is a
#: 64-lane and a 16-lane Hadamard block), so every stored lane carries signal
#: and the codes, norms and attention work are the head's own. Kernels that
#: tile a row across 32 warp lanes run it at :func:`lane_dim` and leave the
#: lanes past the stored width out of every read. Any other non-power-of-two
#: head is zero-padded to the next power of two (``docs/support_matrix.md``,
#: "Padded head dims: cost").
EXACT_HEAD_DIMS: tuple[int, ...] = (80,)


def _next_pow2(n: int) -> int:
    return 1 if n <= 0 else 1 << (n - 1).bit_length()


def padded_dim(head_dim: int) -> int:
    "Return the codec's stored width for a head dimension."
    if head_dim in EXACT_HEAD_DIMS:
        return int(head_dim)
    return _next_pow2(head_dim)


def lane_dim(head_dim: int) -> int:
    "Return the width used to tile a stored row in warp-lane kernels."
    return _next_pow2(padded_dim(head_dim))


def is_exact_head(head_dim: int) -> bool:
    """Whether the codec stores this head at a non-power-of-two width."""
    return padded_dim(head_dim) != lane_dim(head_dim)


def hadamard_blocks(dim: int) -> tuple[int, ...]:
    "Return the power-of-two block sizes of the Hadamard rotation."
    if dim <= 0:
        raise ValueError(f"hadamard_blocks: dim must be positive, got {dim}")
    return tuple(1 << b for b in range(int(dim).bit_length() - 1, -1, -1) if (dim >> b) & 1)


def packed_dim(bit_width: int, head_dim: int) -> int:
    "Return the packed representation size in bytes per vector."
    pd = padded_dim(head_dim)
    if pd != lane_dim(head_dim):
        return -(-(pd * bit_width) // 32) * 4
    if bit_width == 2:
        return pd // 4
    if bit_width == 3:
        return (pd * 3 + 7) // 8
    if bit_width == 4:
        return pd // 2
    # 5-8 bits: proper bitstream packing
    return (pd * bit_width + 7) // 8


# ── Group-2 VQ (vq2) index layout ────────────────────────────────────────────
#
# THE vq2 ON-CACHE CONTRACT, shared by every producer and consumer of a vq2
# slot (the fused compress-store kernel, the split-K decode dequant, the
# CuTeDSL prefill inline-dequant, and the Python reference decoder).
#
# vq2 quantises ADJACENT CHANNEL PAIRS against a 2-D codebook of
# ``4 ** bit_width`` centroids, so one pair index needs ``2 * bit_width``
# bits. Those bits are stored as TWO ADJACENT ``bit_width``-wide fields of
# the SAME canonical bitstream the scalar codec writes: pair ``g``'s index is
# ``lo | (hi << bit_width)`` where ``lo`` is the field at element ``2*g`` and
# ``hi`` the field at element ``2*g + 1``.
#
# Two consequences the whole codec depends on:
#
#   * A vq2 slot is EXACTLY ``packed_dim(bit_width, head_dim)`` bytes — the
#     same budget as scalar at the same width (``D_PAD/2`` pairs at
#     ``2*bit_width`` bits == ``D_PAD * bit_width`` bits). No layout, cache
#     sizing, alignment, or per-lane byte-offset arithmetic changes with the
#     codebook size; ``(tx * VEC * bit_width) / 8`` addresses a vq2 lane slice
#     exactly as it addresses a scalar one.
#   * At ``bit_width == 4`` the pair field is one whole byte
#     (``lo | (hi << 4)``), which is what a byte-per-pair reader already
#     computes — so the 4-bit rung's bytes are unchanged by this framing.
#
# The narrower rungs are the reason the framing matters: a byte-per-pair
# store spends ``D_PAD/2`` bytes per vector whatever the width, which is 2x
# the 2-bit slot's budget and 1.33x the 3-bit slot's, so it would run off the
# end of the packed section into the metadata that follows it.


#: vq2 bit widths every reader on the serving path implements. 4 is the widest
#: a ONE-BYTE pair index reaches (``2 * 4`` bits, 256 centroids); 2 and 3 are
#: the narrower rungs, whose 4- and 6-bit pair fields share the same
#: sub-byte bitstream the scalar codec uses at those widths.
VQ2_SERVABLE_BIT_WIDTHS = (2, 3, 4)


def codec_kind_for_bit_width(bit_width: int) -> str:
    "Return the codec family used for a bit width."
    return "vq2" if bit_width in VQ2_SERVABLE_BIT_WIDTHS else "lloyd"


def vq2_num_centroids(bit_width: int) -> int:
    "Return the number of vq2 codebook entries for a bit width."
    return 1 << (2 * bit_width)


def check_vq2_bit_width(vq_mode: bool, bit_width: int, side: str) -> None:
    "Validate that a vq2 bit width is supported."
    if vq_mode and bit_width not in VQ2_SERVABLE_BIT_WIDTHS:
        raise TkvConfigError(
            f"vq_mode_{side} requires {side}_bit_width in "
            f"{list(VQ2_SERVABLE_BIT_WIDTHS)} (got {bit_width}); a vq2 pair index "
            f"is a 2*bit_width-bit field and must fit two bytes"
        )


def vq2_codebook_for_kernel(centroids, bit_width: int, side: str):
    "Validate and return a vq2 codebook in flat kernel layout."
    check_vq2_bit_width(True, bit_width, side)
    want = 2 * vq2_num_centroids(bit_width)
    if centroids.numel() != want:
        raise TkvConfigError(
            f"vq_mode_{side} at {side}_bit_width={bit_width} needs a group-2 "
            f"codebook of {want} floats ({vq2_num_centroids(bit_width)} entries "
            f"x 2 components); got {centroids.numel()} "
            f"(shape {tuple(centroids.shape)})"
        )
    return centroids.reshape(-1).contiguous()


def check_codebook_family(centroids, bit_width: int, side: str, vq_mode: bool) -> None:
    "Reject a codebook belonging to the other codec family."
    if vq_mode:
        return
    n = centroids.numel()
    if n == 2 * vq2_num_centroids(bit_width):
        raise TkvConfigError(
            f"{side}_centroids has {n} floats, which is the group-2 vq2 "
            f"codebook size for {side}_bit_width={bit_width} "
            f"({vq2_num_centroids(bit_width)} entries x 2), but vq_mode_{side} "
            f"is False -- the scalar kernel would read it as a "
            f"{1 << bit_width}-entry Lloyd table. Pass vq_mode_{side}=True."
        )


def codec_table_revision(table, what: str = "codec table") -> int:
    "Return a codec table's content revision for cache validation."
    try:
        return table._version
    except RuntimeError as e:  # inference tensor: no version counter
        raise RuntimeError(
            f"{what} carries no version counter (it was allocated under "
            "torch.inference_mode()), so a later in-place refresh of it would "
            "be undetectable and every table derived from it would silently "
            "stay on the previous codebook. Hand the codec's own buffer -- "
            "TkvCodec owns a counter for every codebook it holds -- or stage "
            "the copy under torch.inference_mode(False)."
        ) from e


def codec_table_identity(table) -> tuple:
    "Return a codec table's identity for cache validation."
    return (table.data_ptr(), table.numel(), table.dtype, table.device)


# ── Codebook (Lloyd-Max optimal for Gaussian) ───────────────────────────────
#
# Centroids are Lloyd-Max optimal for N(0, 1/sqrt(dim)) and depend only on
# (bit_width, dim); the built-in codebook needs no per-model calibration. They
# are therefore compile-time constants, shared by K and V. A calibration store
# can supply fitted codebooks that are served instead of these.

# Pre-computed codebooks to avoid scipy dependency at runtime.
# Generated via scripts/gen_codebooks.py for common configurations.
_PRECOMPUTED: dict[tuple[int, int], tuple[list[float], list[float]]] = {}

try:
    from tkv._codebooks import CODEBOOKS as _BAKED_CODEBOOKS

    _PRECOMPUTED.update(_BAKED_CODEBOOKS)
except ImportError:
    pass


def _lloyd_max_codebook(bit_width: int, pd: int) -> tuple[list[float], list[float]]:
    "Compute Lloyd-Max centroids and decision boundaries."
    from scipy import stats

    n = 1 << bit_width
    sigma = 1.0 / math.sqrt(pd)

    if bit_width == 1:
        c = math.sqrt(2.0 / (math.pi * pd))
        return [-c, c], [0.0]
    if bit_width == 2:
        s = math.sqrt(pd)
        centroids = [-1.51 / s, -0.453 / s, 0.453 / s, 1.51 / s]
        return centroids, [(centroids[i] + centroids[i + 1]) / 2 for i in range(3)]

    boundaries = list(stats.norm.ppf([i / n for i in range(1, n)], scale=sigma))
    centroids = [0.0] * n

    def cond_exp(a: float, b: float) -> float:
        a_s = a / sigma if math.isfinite(a) else a
        b_s = b / sigma if math.isfinite(b) else b
        if not math.isfinite(a_s):
            prob = stats.norm.cdf(b_s)
        elif not math.isfinite(b_s):
            prob = stats.norm.sf(a_s)
        else:
            prob = stats.norm.cdf(b_s) - stats.norm.cdf(a_s)
        if prob < 1e-15:
            return ((a if math.isfinite(a) else 0) + (b if math.isfinite(b) else 0)) / 2
        return sigma * (stats.norm.pdf(a_s) - stats.norm.pdf(b_s)) / prob

    for _ in range(_LLOYD_MAX_ITERS):
        prev = centroids[:]
        centroids[0] = cond_exp(-math.inf, boundaries[0])
        for i in range(1, n - 1):
            centroids[i] = cond_exp(boundaries[i - 1], boundaries[i])
        centroids[-1] = cond_exp(boundaries[-1], math.inf)
        boundaries = [(centroids[i] + centroids[i + 1]) / 2 for i in range(n - 1)]
        if max(abs(c - p) for c, p in zip(centroids, prev, strict=True)) < _LLOYD_CONVERGENCE_TOL:
            break

    centroids.sort()
    return centroids, boundaries


def compute_codebook(
    bit_width: int,
    head_dim: int,
) -> tuple[list[float], list[float]]:
    "Return centroids and decision boundaries for a head dimension."
    key = (bit_width, padded_dim(head_dim))
    if key not in _PRECOMPUTED:
        _PRECOMPUTED[key] = _lloyd_max_codebook(bit_width, key[1])
    # Copies, not the cached lists: a caller mutating its result in place
    # must never corrupt every later caller in the process.
    c, b = _PRECOMPUTED[key]
    return list(c), list(b)


# ── WHT signs ────────────────────────────────────────────────────────────────


def generate_wht_signs(head_dim: int) -> tuple[torch.Tensor, torch.Tensor]:
    "Return identity sign vectors for the Hadamard rotation."
    pd = padded_dim(head_dim)
    s1 = torch.ones(pd, dtype=torch.float32, device="cpu")
    s2 = torch.ones(pd, dtype=torch.float32, device="cpu")
    return s1, s2


# ── Hadamard matrix ─────────────────────────────────────────────────────────

_hadamard_cache: dict[tuple[int, str], torch.Tensor] = {}
_hadamard_lock = threading.Lock()


def _get_hadamard(n: int, device: torch.device) -> torch.Tensor:
    """The normalized rotation at stored width ``n``: one Sylvester Hadamard
    block per entry of :func:`hadamard_blocks` on the diagonal."""
    key = (n, str(device))
    with _hadamard_lock:
        hit = _hadamard_cache.get(key)
    if hit is not None:
        return hit
    blocks = []
    for b in hadamard_blocks(n):
        H = torch.tensor([[1.0]], device=device)
        while H.shape[0] < b:
            H = torch.cat([torch.cat([H, H], dim=1), torch.cat([H, -H], dim=1)], dim=0)
        blocks.append(H / math.sqrt(b))
    mat = torch.block_diag(*blocks) if len(blocks) > 1 else blocks[0]
    with _hadamard_lock:
        return _hadamard_cache.setdefault(key, mat)


# ── Rotation matrices ────────────────────────────────────────────────────────


def _signs_are_identity(s: torch.Tensor) -> bool:
    """Return True when every entry of ``s`` equals 1 (used to skip diag multiplies)."""
    if s.numel() == 0:
        return True
    return bool(torch.all(s == 1).item())


def build_rotation_matrix(
    signs1: torch.Tensor,
    signs2: torch.Tensor,
) -> torch.Tensor:
    "Build the forward Hadamard rotation matrix."
    d = signs1.shape[0]
    H = _get_hadamard(d, signs1.device)
    if _signs_are_identity(signs1) and _signs_are_identity(signs2):
        return H.contiguous()
    return ((signs2.unsqueeze(1) * H) * signs1.unsqueeze(0)).contiguous()


def build_inv_rotation_matrix(
    signs1: torch.Tensor,
    signs2: torch.Tensor,
) -> torch.Tensor:
    """Build inverse rotation ``R_inv = R_fwd^T``.

    ``R_inv[i, j] = signs1[i] * H[i, j] * signs2[j]``. When both sign
    vectors are all-ones, returns ``H`` directly (Hadamard is symmetric).
    """
    d = signs1.shape[0]
    H = _get_hadamard(d, signs1.device)
    if _signs_are_identity(signs1) and _signs_are_identity(signs2):
        return H.contiguous()
    return ((signs1.unsqueeze(1) * H) * signs2.unsqueeze(0)).contiguous()


# ── Fast Walsh-Hadamard Transform ────────────────────────────────────────────


def fwht(x: torch.Tensor) -> torch.Tensor:
    """Normalized Fast Walsh-Hadamard Transform over the last dim, block-
    diagonal (:func:`hadamard_blocks`) when it is not a power of two."""
    n = x.shape[-1]
    blocks = hadamard_blocks(n)
    if len(blocks) > 1:
        return torch.cat([fwht(p) for p in torch.split(x, list(blocks), dim=-1)], dim=-1)
    out = x.clone()
    h = 1
    while h < n:
        v = out.reshape(*out.shape[:-1], -1, 2 * h)
        left = v[..., :h].clone()
        right = v[..., h:].clone()
        v[..., :h] = left + right
        v[..., h:] = left - right
        h <<= 1
    return out * (1.0 / math.sqrt(n))


# ── Quantize / Dequantize (pure PyTorch) ────────────────────────────────────


def _validate_out(out: torch.Tensor, values: torch.Tensor) -> None:
    """Raise if a caller-provided ``out`` buffer mismatches ``values``."""
    if out.shape != values.shape:
        raise TkvConfigError(f"out shape {tuple(out.shape)} != expected {tuple(values.shape)}")
    if out.dtype != values.dtype:
        raise TkvConfigError(f"out dtype {out.dtype} != expected {values.dtype}")


def quantize(
    x: torch.Tensor,
    R_fwd: torch.Tensor,
    centroids: torch.Tensor,
    boundaries: torch.Tensor,
    head_dim: int,
    per_channel_scale_inv: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    "Quantize vectors using rotation and decision boundaries."
    pd = R_fwd.shape[0]
    x_f32 = x.to(torch.float32)
    if pd != head_dim:
        x_f32 = torch.nn.functional.pad(x_f32, (0, pd - head_dim))
    if per_channel_scale_inv is not None:
        x_f32 = x_f32 * per_channel_scale_inv.to(x_f32.device)
    norms = x_f32.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    rotated = torch.matmul(x_f32 / norms, R_fwd)
    indices = torch.searchsorted(boundaries, rotated).clamp(0, centroids.shape[0] - 1)
    return indices, norms.squeeze(-1)


def dequantize(
    indices: torch.Tensor,
    norms: torch.Tensor,
    R_inv: torch.Tensor,
    centroids: torch.Tensor,
    head_dim: int | None = None,
    norm_correct: bool = False,
    per_channel_scale: torch.Tensor | None = None,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Dequantize indices using centroid lookup, inverse rotation, and norms."
    values = centroids[indices]
    if norm_correct:
        values = values / values.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    if out is not None and (head_dim is None or values.shape[-1] == head_dim):
        # No final slicing; matmul writes directly into out.
        _validate_out(out, values)
        torch.matmul(values, R_inv, out=out)
        out.mul_(norms.unsqueeze(-1))
        if per_channel_scale is not None:
            out.mul_(per_channel_scale.to(out.device))
        return out
    values = torch.matmul(values, R_inv)
    values = values * norms.unsqueeze(-1)
    if per_channel_scale is not None:
        values = values * per_channel_scale.to(values.device)
    if head_dim is not None and values.shape[-1] != head_dim:
        values = values[..., :head_dim]
    if out is not None:
        _validate_out(out, values)
        out.copy_(values)
        return out
    return values


def dequantize_raw(
    indices: torch.Tensor,
    norms: torch.Tensor,
    centroids: torch.Tensor,
    head_dim: int | None = None,
    norm_correct: bool = False,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Dequantize indices and norms without applying inverse rotation."
    values = centroids[indices]
    if norm_correct:
        values = values / values.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    if out is not None:
        _validate_out(out, values)
        out.copy_(values)
        out.mul_(norms.unsqueeze(-1))
        return out
    values = values * norms.unsqueeze(-1)
    return values


# ── Bit packing (vectorized) ────────────────────────────────────────────────


def pack_indices(
    indices: torch.Tensor,
    bit_width: int,
    head_dim: int,
) -> torch.Tensor:
    """Pack codebook indices into bytes.

    Args:
        indices: (..., D_PAD) int32 indices.
        bit_width: 2-8.
        head_dim: original head dimension.

    Returns: (..., packed_dim) uint8 packed bytes.
    """
    pd = padded_dim(head_dim)
    shape = indices.shape[:-1]
    flat = indices.reshape(-1, pd).to(torch.int32)
    pd_out = packed_dim(bit_width, head_dim)

    if bit_width == 4:
        lo = flat[:, 0::2] & 0xF
        hi = flat[:, 1::2] & 0xF
        out = (lo | (hi << 4)).to(torch.uint8)
    elif bit_width == 2:
        d0 = flat[:, 0::4] & 0x3
        d1 = flat[:, 1::4] & 0x3
        d2 = flat[:, 2::4] & 0x3
        d3 = flat[:, 3::4] & 0x3
        out = (d0 | (d1 << 2) | (d2 << 4) | (d3 << 6)).to(torch.uint8)
    else:
        # General bitstream packing for 3 and 5-8 bits.
        N = flat.shape[0]
        out = torch.zeros(N, pd_out, dtype=torch.uint8, device=indices.device)
        mask = (1 << bit_width) - 1
        vals = flat & mask
        base_offsets = torch.arange(pd, device=indices.device) * bit_width
        for b in range(bit_width):
            bits = (vals >> b) & 1
            bit_offsets = base_offsets + b
            byte_idx = bit_offsets // 8
            bit_idx = bit_offsets % 8
            out.scatter_add_(
                1, byte_idx.unsqueeze(0).expand(N, -1), (bits << bit_idx).to(torch.uint8)
            )
    if out.shape[-1] != pd_out:
        # An exact head's row ends in whole u32 words (packed_dim).
        out = torch.nn.functional.pad(out, (0, pd_out - out.shape[-1]))

    return out.reshape(*shape, pd_out)


def unpack_indices(
    packed: torch.Tensor,
    bit_width: int,
    head_dim: int,
) -> torch.Tensor:
    "Unpack bytes into codebook indices."
    pd = padded_dim(head_dim)
    pd_in = packed_dim(bit_width, head_dim)
    shape = packed.shape[:-1]
    flat = packed.reshape(-1, pd_in).to(torch.int32)
    N = flat.shape[0]
    out = torch.zeros(N, pd, dtype=torch.int32, device=packed.device)

    if bit_width == 4:
        out[:, 0::2] = flat[:, : pd // 2] & 0xF
        out[:, 1::2] = (flat[:, : pd // 2] >> 4) & 0xF
    elif bit_width == 2:
        out[:, 0::4] = flat[:, : pd // 4] & 0x3
        out[:, 1::4] = (flat[:, : pd // 4] >> 2) & 0x3
        out[:, 2::4] = (flat[:, : pd // 4] >> 4) & 0x3
        out[:, 3::4] = (flat[:, : pd // 4] >> 6) & 0x3
    else:
        # General bitstream unpacking for 3 and 5-8 bits.
        base_offsets = torch.arange(pd, device=packed.device) * bit_width
        for b in range(bit_width):
            bit_offsets = base_offsets + b
            byte_idx = bit_offsets // 8
            bit_idx = bit_offsets % 8
            bits = (flat.gather(1, byte_idx.unsqueeze(0).expand(N, -1)) >> bit_idx) & 1
            out |= bits << b

    return out.reshape(*shape, pd)
