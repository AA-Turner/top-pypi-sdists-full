# SPDX-License-Identifier: Apache-2.0
"High-level API for compressing and decompressing Turbo Attention data."

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import torch

from tkv import errors
from tkv.core import (
    DEFAULT_SEED,
    build_inv_rotation_matrix,
    build_rotation_matrix,
    compute_codebook,
    generate_wht_signs,
    packed_dim,
    padded_dim,
)

from ._base import _BaseCodecMethods
from ._layout import (
    _SHARED_KV_CODEC_CACHE_SIZE,
    DEFAULT_UINT8_NORM_MAX,
    SharedKVSlotLayout,
)
from ._mla import _MLACodecMixin
from ._norm import _NormQuantMixin
from ._scales import derive_shrink_exponent, shrink_per_channel_scales

__all__ = [
    "CODEBOOK_TABLES",
    "DEFAULT_SEED",
    "DEFAULT_UINT8_NORM_MAX",
    "SharedKVSlotLayout",
    "TkvCodec",
    "build_inv_rotation_matrix",
    "build_rotation_matrix",
    "compute_codebook",
    "derive_shrink_exponent",
    "generate_wht_signs",
    "packed_dim",
    "padded_dim",
    "shrink_per_channel_scales",
]


# The tables the kernels dequantize against, and therefore the ones whose
# derived tables are cached by revision. ``tkv.runtime.codec_tables.
# codec_table_sources`` and ``cuda_compress_store._vq2_grid_lut_cached`` read
# exactly these; ``TkvCodec.__setattr__`` guarantees that they, as every tensor
# of the codec, carry a version counter no matter who allocated them or under
# which mode.
CODEBOOK_TABLES: frozenset[str] = frozenset(
    {"k_centroids", "v_centroids", "vq_k_centroids", "vq_v_centroids"}
)


@dataclass
class TkvCodec(_MLACodecMixin, _NormQuantMixin, _BaseCodecMethods):
    "Codec for compressing and decompressing Turbo Attention KV data."

    head_dim: int
    bit_width: int = 4
    k_bit_width: int | None = None
    v_bit_width: int | None = None
    seed: int = DEFAULT_SEED
    device: str = "cpu"
    norm_dtype: str = "bfloat16"  # "bfloat16" (2B) or "uint8" (1B)
    norm_min: float = 0.0  # calibrated norm range for uint8 quantization
    norm_max: float = DEFAULT_UINT8_NORM_MAX  # fallback range; calibrate per model
    # MLA split-codec: last `rope_head_dim` channels carry RoPE and are
    # stored as bf16 passthrough; the leading `head_dim - rope_head_dim`
    # channels (NoPE block) go through the usual quantize-on-rotated-
    # unit-sphere path. When 0 (default) every code path is bit-identical
    # to the non-MLA codec. Only set > 0 for MLA layers (DeepSeek V2/V3),
    # where kv_lora_rank + qk_rope_head_dim is the latent slot and the
    # rope tail has a different distribution from the NoPE block.
    rope_head_dim: int = 0
    # Norm correction on K dequant: renormalize the gathered centroid vector
    # to unit L2 before rotation + norm scale. Corrects quantization-induced
    # length drift on the unit sphere. On by default (the vLLM backend sets
    # TKV_K_NC=1). Set False to serve the gathered centroids unrenormalized,
    # e.g. for codec ablations.
    k_norm_correction: bool = True
    # Group-2 VQ codec (4**bw-entry 2-D codebook over adjacent channel pairs,
    # matched-budget replacement for the per-channel scalar Lloyd quantizer at
    # any width in tkv.core.VQ2_SERVABLE_BIT_WIDTHS, chosen per side).
    # False/None is the default and is inert everywhere -- set only by
    # apply_calibration_to_ops() when the bundle's k_quantizer/v_quantizer ==
    # "vq2". See tkv.kernels.cuda_compress_store / VQ_MODE_K,VQ_MODE_V in
    # _cuda_decode_unified_splitk.cu for the kernel side.
    # ``vq_mode`` is the "either side uses the group-2 VQ codebook" family
    # switch (picks the VQ decode/prefill kernel family; compress-store is
    # one kernel specialised per side, so it needs no family switch). The
    # per-side ``vq_mode_k`` / ``vq_mode_v`` say WHICH side actually
    # dequantizes via the 4**bw-entry VQ table vs the scalar Lloyd table --
    # an ASYMMETRIC config (K=vq2, V=lloyd) sets vq_mode=vq_mode_k=True,
    # vq_mode_v=False. Invariant: vq_mode == (vq_mode_k or vq_mode_v).
    # apply_calibration_to_ops() sets all three from the bundle's per-side
    # k_quantizer / v_quantizer.
    vq_mode: bool = False
    vq_mode_k: bool = False
    vq_mode_v: bool = False
    vq_k_centroids: torch.Tensor | None = None  # (4**k_bit_width, 2) fp32 when vq_mode_k
    vq_v_centroids: torch.Tensor | None = None  # (4**v_bit_width, 2) fp32 when vq_mode_v

    # Populated in __post_init__
    k_centroids: torch.Tensor = field(init=False, repr=False)
    k_boundaries: torch.Tensor = field(init=False, repr=False)
    v_centroids: torch.Tensor = field(init=False, repr=False)
    v_boundaries: torch.Tensor = field(init=False, repr=False)
    k_R_fwd: torch.Tensor = field(init=False, repr=False)
    k_R_inv: torch.Tensor = field(init=False, repr=False)
    v_R_fwd: torch.Tensor = field(init=False, repr=False)
    v_R_inv: torch.Tensor = field(init=False, repr=False)
    # Per-channel pre-scales. Compressed data stores x/s_c; decompress folds
    # s_c back in via scaled R matrices or an explicit per-channel multiply.
    # Identity (ones) until set_per_channel_scales() is called.
    k_per_channel_scale: torch.Tensor = field(init=False, repr=False)
    v_per_channel_scale: torch.Tensor = field(init=False, repr=False)

    def __setattr__(self, name: str, value) -> None:
        # Derived tables are cached against the codebooks, and launches bound
        # over a layer against every tensor its codec holds
        # (tkv.core.codec_table_revision): the vq2 grid LUT, the wrappers'
        # staged copies and a bound layer key on the version counter, which an
        # in-place refresh bumps. A tensor born under torch.inference_mode()
        # has no counter, and the engines build and migrate their codecs
        # under exactly that mode, so the codec owns the invariant HERE, at
        # the one point every allocation site passes through -- the
        # constructor, ``to()``, and every calibration path that assigns a
        # fresh table -- rather than each of them remembering to leave
        # inference mode. A functional op on an inference tensor outside
        # inference mode yields a normal one; a clone of a few KiB at build
        # or reload time is the whole cost.
        if isinstance(value, torch.Tensor) and value.is_inference():
            with torch.inference_mode(False):
                value = value.clone()
        object.__setattr__(self, name, value)

    def __post_init__(self) -> None:
        """Validate config and build codebooks, rotation matrices, and per-channel scales."""
        if not 2 <= self.bit_width <= 8:
            raise errors.TkvConfigError(
                f"TkvCodec: bit_width must be an integer from 2 to 8, got {self.bit_width!r}; "
                "pass bit_width=4 for the default 4-bit codec."
            )
        # Resolve per-K/V bit widths (default to shared bit_width)
        k_bw = self.k_bit_width if self.k_bit_width is not None else self.bit_width
        v_bw = self.v_bit_width if self.v_bit_width is not None else self.bit_width
        if not 2 <= k_bw <= 8:
            raise errors.TkvConfigError(
                f"TkvCodec: k_bit_width must be an integer from 2 to 8, got {k_bw!r}; "
                "leave it unset to use bit_width."
            )
        if not 2 <= v_bw <= 8:
            raise errors.TkvConfigError(
                f"TkvCodec: v_bit_width must be an integer from 2 to 8, got {v_bw!r}; "
                "leave it unset to use bit_width."
            )
        self._k_bw = k_bw
        self._v_bw = v_bw

        # MLA split-codec: NoPE block (leading) is quantized; RoPE tail
        # (last `rope_head_dim` channels) is bf16 passthrough. When
        # `rope_head_dim == 0`, nope_dim == head_dim.
        if self.rope_head_dim < 0:
            raise errors.TkvConfigError(
                f"TkvCodec: rope_head_dim must be >= 0, got {self.rope_head_dim}; "
                "use 0 for standard (non-MLA) attention."
            )
        if self.rope_head_dim >= self.head_dim:
            raise errors.TkvConfigError(
                f"TkvCodec: rope_head_dim ({self.rope_head_dim}) must be smaller than "
                f"head_dim ({self.head_dim}); head_dim is the whole slot, the RoPE tail "
                "is its last rope_head_dim channels."
            )
        self._nope_dim = self.head_dim - self.rope_head_dim

        dev = torch.device(self.device)
        # Codebook / rotation / padded_dim operate on the NoPE block only
        # when split. At rope_head_dim=0 this equals padded_dim(head_dim).
        pd = padded_dim(self._nope_dim)

        # Codebooks: keep K and V as independent tensors even when bit widths
        # match, so in-place calibration updates (e.g. TkvAttnOp.update_calibration)
        # cannot clobber K with V.
        k_c, k_b = compute_codebook(k_bw, pd)
        self.k_centroids = torch.tensor(k_c, dtype=torch.float32, device=dev)
        self.k_boundaries = torch.tensor(k_b, dtype=torch.float32, device=dev)
        if v_bw == k_bw:
            self.v_centroids = self.k_centroids.clone()
            self.v_boundaries = self.k_boundaries.clone()
        else:
            v_c, v_b = compute_codebook(v_bw, pd)
            self.v_centroids = torch.tensor(v_c, dtype=torch.float32, device=dev)
            self.v_boundaries = torch.tensor(v_b, dtype=torch.float32, device=dev)

        # WHT rotation signs are identity vectors (see generate_wht_signs).
        k_s1, k_s2 = generate_wht_signs(self._nope_dim)
        v_s1, v_s2 = generate_wht_signs(self._nope_dim)
        k_s1, k_s2 = k_s1.to(dev), k_s2.to(dev)
        v_s1, v_s2 = v_s1.to(dev), v_s2.to(dev)

        # Rotation matrices: R_fwd for compress + Q rotation, R_inv for decompress
        self.k_R_fwd = build_rotation_matrix(k_s1, k_s2)
        self.k_R_inv = build_inv_rotation_matrix(k_s1, k_s2)
        self.v_R_fwd = build_rotation_matrix(v_s1, v_s2)
        self.v_R_inv = build_inv_rotation_matrix(v_s1, v_s2)

        # Per-channel pre-scales default to identity. Calibration overrides
        # via set_per_channel_scales().
        self.k_per_channel_scale = torch.ones(pd, dtype=torch.float32, device=dev)
        self.v_per_channel_scale = torch.ones(pd, dtype=torch.float32, device=dev)

        self._pd = pd
        # Packed bytes cover the NoPE block only; the RoPE tail (if any)
        # is stored as a separate bf16 passthrough buffer by the MLA
        # shared-KV path.
        self.k_packed_dim = packed_dim(k_bw, self._nope_dim)
        self.v_packed_dim = packed_dim(v_bw, self._nope_dim)
        # bf16 bytes in the rope tail (one bf16 per channel).
        self._rope_bytes = self.rope_head_dim * 2
        self.k_signs1 = k_s1
        self.k_signs2 = k_s2
        self.v_signs1 = v_s1
        self.v_signs2 = v_s2
        # One-shot guard for the uint8 norm-saturation warning.
        self._norm_saturation_warned = False


# Process-wide shared-KV codec cache. Keyed on geometry + device so a
# multi-layer MLA model (e.g. V2-Lite, 27 layers) builds the codec once
# per (lora, rope, bw, device) tuple.
@lru_cache(maxsize=_SHARED_KV_CODEC_CACHE_SIZE)
def _shared_kv_codec_factory(
    kv_lora_rank: int,
    qk_rope_head_dim: int,
    k_bit_width: int,
    device_str: str,
) -> TkvCodec:
    """Build (or reuse) a shared-KV codec for the given MLA geometry."""
    codec = TkvCodec(
        head_dim=kv_lora_rank + qk_rope_head_dim,
        rope_head_dim=qk_rope_head_dim,
        bit_width=k_bit_width,
        device="cpu",  # build on CPU, then .to(device_str) below.
    )
    return codec.to(device_str)
