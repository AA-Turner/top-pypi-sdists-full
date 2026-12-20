# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"TurboQuant MLA attention adapter for vLLM."

from __future__ import annotations

import logging

import torch

from tkv import TkvCodec
from tkv.config import resolve_mla_prefill_impl, tkv_flags
from tkv.engine import refuse_layer
from tkv.integrations.vllm._adapter import boot_plan, mla_init_facts
from tkv.integrations.vllm.constants import (
    BYPASS_CACHE_DTYPE,
    BYPASS_CACHE_DTYPES,
    UNQUANTIZED_MLA_CACHE_DTYPE,
    is_bypass_cache_dtype,
)
from tkv.runtime.mla import (
    compress_into_slot,
    decompress_into_bf16,
    detect_mla_geometry,
    fused_decode,
)

logger = logging.getLogger(__name__)

#: Slot 0 sits in vLLM's null block (``BlockPool.null_block``, block 0), which
#: the block pool never hands to a request; padding writes are sent there.
_NULL_BLOCK_SLOT = 0


def _host_max_seq_len(decode_md, attn_metadata) -> int:
    "Return the host-side maximum decode sequence length."
    own = getattr(decode_md, "max_seq_len", None)
    return int(own) if own is not None else int(attn_metadata.max_seq_len)


# ── MLA detection (vLLM-coupled introspection) ────────────────────────────────
#
# MLA (Multi-head Latent Attention) — DeepSeek V2/V3 — stores ONE
# shared KV vector per token per layer, sized (kv_lora_rank +
# qk_rope_head_dim). This is a fundamentally different cache geometry
# from GQA / MHA. TurboQuant has a dedicated shared-KV codec for it.
#
# The pure-int predicate lives in
# :func:`tkv.runtime.mla.detect_mla_geometry`. The two predicates below
# adapt it to vLLM's surfaces — module attribute introspection and impl
# class-name string matching — and stay here so the runtime package
# never needs to know about vLLM types.


def _is_mla_attn_module(attn_module) -> bool:
    "Return whether a vLLM attention module uses MLA geometry."
    return detect_mla_geometry(
        getattr(attn_module, "kv_lora_rank", None),
        getattr(attn_module, "qk_rope_head_dim", 0),
    )


def mla_bypass_active() -> bool:
    "Return whether MLA bypass mode is active."
    from tkv.runtime.bypass_bf16 import bypass_mode_active

    return bypass_mode_active()


def mla_bypass_is_native() -> bool:
    "Return whether the bypass slot uses a quantized latent."
    from tkv.runtime.bypass_slot import BF16, bypass_latent_slot

    return bypass_latent_slot().element_format != BF16


def refuse_unadopted_bypass_container() -> None:
    "Raise if the bypass container does not match its declared slot."
    from vllm.utils.torch_utils import STR_DTYPE_TO_TORCH_DTYPE

    from tkv.runtime.bypass_slot import bypass_latent_slot

    active_dtype = BYPASS_CACHE_DTYPE
    try:
        from vllm.config import get_current_vllm_config

        cc = getattr(get_current_vllm_config(), "cache_config", None)
        configured = getattr(cc, "cache_dtype", None)
        if is_bypass_cache_dtype(configured):
            active_dtype = configured
    except Exception:
        pass

    slot = bypass_latent_slot()
    bound = STR_DTYPE_TO_TORCH_DTYPE.get(active_dtype)
    if bound is slot.cache_dtype:
        return
    raise RuntimeError(
        "\n\nTURBO ATTENTION PRE-FLIGHT FAIL: --kv-cache-dtype "
        f"{active_dtype} resolves to {bound}, but the declared "
        f"{slot.element_format!r} latent slot is stored as {slot.cache_dtype}.\n"
        "\n"
        "The engine binds that flag to one torch dtype and views the whole KV\n"
        "allocation as it. The binding follows the declaration through\n"
        "tkv.runtime.bypass_slot.adopt_bypass_slot, so this disagreement means\n"
        "declare_bypass_slot() never reached the plugin's hook.\n"
        "\n"
        "Either:\n"
        "    - declare the slot through tkv.runtime.declare_bypass_slot (which\n"
        "      re-binds the flag), or\n"
        "    - set --kv-cache-dtype tkv   (the tkv MLA codec).\n"
    )


def _is_mla_impl_class(impl_cls: type | None) -> bool:
    "Return whether a class appears to be a vLLM MLA implementation."
    if impl_cls is None:
        return False
    name = getattr(impl_cls, "__name__", "")
    return name.endswith("MLAImpl")


# ── vLLM impl / backend dynamic subclassing ───────────────────────────────────


def make_turboquant_mla_impl_class(base_cls: type) -> type:
    "Build a cached TkvMLAImpl subclass for the given backend."
    cached = _TQ_SUBCLASS_CACHE.get(base_cls)
    if cached is not None:
        return cached
    cls = _build_tq_mla_impl(base_cls)
    _TQ_SUBCLASS_CACHE[base_cls] = cls
    return cls


_TQ_SUBCLASS_CACHE: dict[type, type] = {}


def _build_latent_attend(impl):
    "Build latent-MQA attention for an MLA layer."
    from tkv.runtime.bypass_latent_mqa import BypassLatentMqaAttend

    kv_lora_rank = int(impl.kv_lora_rank)
    qk_rope_head_dim = int(impl.qk_rope_head_dim)
    attend = BypassLatentMqaAttend(
        num_heads=int(impl.num_heads),
        head_dim=kv_lora_rank + qk_rope_head_dim,
        scale=float(impl.scale),
    )
    attend.check_rope_dim(qk_rope_head_dim)
    return attend


def _build_tq_mla_impl(base_cls: type) -> type:

    class TkvMLAImpl(base_cls):  # type: ignore[misc, valid-type]
        "TurboQuant wrapper for a vLLM MLA attention implementation."

        # Marker attribute for introspection + tests.
        is_turboquant_mla: bool = True

        def __init__(self, *args, **kwargs) -> None:
            self._tq_bypass = is_bypass_cache_dtype(kwargs.get("kv_cache_dtype"))
            # The codec's fused decode and the latent-MQA kernel apply neither a
            # soft-cap nor ALiBi, and replace the parent's attention that would.
            # Only the inert bypass over the model's own bf16 latent leaves the
            # parent to serve them.
            route = (
                "the MLA codec decode"
                if not self._tq_bypass
                else "the latent-MQA decode over the model's own quantized latent"
                if mla_bypass_is_native()
                else None
            )
            if route is not None:
                refuse_layer(
                    boot_plan(),
                    mla_init_facts(base_cls, args, kwargs, route=route),
                    where="a vLLM MLA attention layer",
                )
            self._tq_codec: TkvCodec | None = None
            self._tq_latent = None
            if self._tq_bypass:
                from tkv.runtime.bypass_bf16 import mark_bypass_active

                mark_bypass_active()
                kwargs["kv_cache_dtype"] = UNQUANTIZED_MLA_CACHE_DTYPE
                super().__init__(*args, **kwargs)
                self._tq_k_bit_width = None
                self._tq_v_bit_width = None
                if mla_bypass_is_native():
                    self._tq_latent = _build_latent_attend(self)
                return
            super().__init__(*args, **kwargs)
            # Codec construction is deferred to first forward so we know
            # the device. All we store at init is the geometry needed to
            # build the codec, plus the bit widths from env. Geometry
            # comes from the parent class (set in MLACommonImpl.__init__).
            # Single source of truth: TKV_BITS (see
            # tkv.runtime.calibration.resolve_declared_tkv_bits). MLA is
            # shared-KV (one quantiser for K and V), so we take the single
            # declared width; there is no per-side TKV_K_BITS/TKV_V_BITS.
            from tkv.runtime.calibration import resolve_declared_tkv_bits

            k_bits, _ = resolve_declared_tkv_bits(default=None)
            self._tq_k_bit_width = k_bits
            self._tq_v_bit_width = k_bits

        def _tq_get_codec(self, ref_tensor: torch.Tensor) -> TkvCodec:
            """Lazy-init the codec on the device of ref_tensor."""
            if self._tq_codec is None:
                self._tq_codec = TkvCodec.for_shared_kv(
                    int(self.kv_lora_rank),
                    int(self.qk_rope_head_dim),
                    int(self._tq_k_bit_width),
                    ref_tensor.device,
                )
            return self._tq_codec

        def do_kv_cache_update(
            self,
            kv_c_normed: torch.Tensor,
            k_pe: torch.Tensor,
            kv_cache: torch.Tensor,
            slot_mapping: torch.Tensor,
            kv_cache_dtype: str,
            k_scale: torch.Tensor,
            *extra_args,
            **extra_kwargs,
        ) -> None:
            "Write the compressed or bypass latent to the KV cache slot."
            if kv_cache.numel() == 0:
                return
            if self._tq_latent is not None:
                self._tq_latent.refuse_split_tail(k_pe)
                return self._tq_latent.scatter_slots(
                    kv_cache,
                    kv_c_normed,
                    slot_mapping,
                    num_tokens=int(kv_c_normed.shape[0]),
                )
            if self._tq_bypass:
                return super().do_kv_cache_update(
                    kv_c_normed,
                    k_pe,
                    kv_cache,
                    slot_mapping,
                    self.kv_cache_dtype,
                    k_scale,
                    *extra_args,
                    **extra_kwargs,
                )
            codec = self._tq_get_codec(kv_cache)
            compress_into_slot(
                codec=codec,
                kv_c_normed=kv_c_normed,
                k_pe=k_pe,
                kv_cache=kv_cache,
                slot_mapping=slot_mapping.flatten(),
                # Padding rows land in vLLM's null block (block 0, never
                # handed to a request) instead of being filtered, which
                # would read a device bool on the host every layer.
                pad_slot=_NULL_BLOCK_SLOT,
            )

        @staticmethod
        def _tq_active_block_ids(attn_metadata, page_size: int) -> torch.Tensor | None:
            "Gather active block IDs from attention metadata."
            cols = -(-int(attn_metadata.max_seq_len) // max(1, int(page_size)))
            blocks = []
            for sub in (
                getattr(attn_metadata, "decode", None),
                getattr(attn_metadata, "prefill", None),
                attn_metadata,
            ):
                bt = getattr(sub, "block_table", None) if sub is not None else None
                if bt is not None and isinstance(bt, torch.Tensor):
                    blocks.append(bt[:, :cols].flatten() if bt.dim() == 2 else bt.flatten())
            if not blocks:
                return None
            return torch.cat(blocks)

        def forward_mqa(self, q, kv_c_and_k_pe_cache, attn_metadata, layer):
            "Run MLA decode using the configured cache path."
            if self._tq_latent is not None and kv_c_and_k_pe_cache.numel() != 0:
                return self._tq_forward_mqa_latent(q, kv_c_and_k_pe_cache, attn_metadata)
            if self._tq_bypass or kv_c_and_k_pe_cache.numel() == 0:
                return super().forward_mqa(q, kv_c_and_k_pe_cache, attn_metadata, layer)

            codec = self._tq_get_codec(kv_c_and_k_pe_cache)
            return self._tq_forward_mqa_kernel(q, kv_c_and_k_pe_cache, attn_metadata, layer, codec)

        def _tq_forward_mqa_latent(self, q, kv_c_and_k_pe_cache, attn_metadata):
            "Decode the packed latent using the latent-MQA kernel."
            decode_md = getattr(attn_metadata, "decode", None)
            if decode_md is None:
                raise RuntimeError(
                    "tkv-bypass latent-MQA decode requires attn_metadata.decode "
                    "(MQA decode path). Got None."
                )
            kv_lora_rank = int(self.kv_lora_rank)
            if isinstance(q, tuple):
                q = torch.cat((q[0], q[1]), dim=-1)
            out = self._tq_latent.decode(
                q,
                kv_c_and_k_pe_cache,
                block_table=decode_md.block_table,
                seq_lens=decode_md.seq_lens,
                max_seq_len=_host_max_seq_len(decode_md, attn_metadata),
            )
            return out[..., :kv_lora_rank].contiguous(), None

        # ── Fused decode kernel path (vLLM metadata extraction) ───────
        def _tq_forward_mqa_kernel(
            self,
            q,
            kv_c_and_k_pe_cache,
            attn_metadata,
            layer,
            codec,
        ):
            "Run the fused MLA decode kernel."
            decode_md = getattr(attn_metadata, "decode", None)
            if decode_md is None:
                raise RuntimeError(
                    "MLA fused decode kernel requires attn_metadata.decode "
                    "(MQA decode path). Got None."
                )
            block_table = getattr(decode_md, "block_table", None)
            seq_lens = getattr(decode_md, "seq_lens", None)
            if block_table is None or seq_lens is None:
                raise RuntimeError(
                    "MLA fused decode kernel: attn_metadata.decode is "
                    "missing block_table or seq_lens"
                )

            # Split Q into nope + rope chunks.
            kv_lora_rank = int(self.kv_lora_rank)
            qk_rope_head_dim = int(self.qk_rope_head_dim)
            if isinstance(q, tuple):
                ql_nope, q_pe = q[0], q[1]
                model_dtype = q[0].dtype
            else:
                ql_nope = q[..., :kv_lora_rank]
                q_pe = q[..., kv_lora_rank : kv_lora_rank + qk_rope_head_dim]
                model_dtype = q.dtype

            # Speculative decode hands ``block_m`` query tokens per sequence
            # (the builder keeps decode rows uniform, see the backend's
            # builder below), request-major: the shapes alone say how many.
            n_seq = int(block_table.shape[0])
            n_tok = int(ql_nope.shape[0])
            if n_tok != n_seq and not getattr(attn_metadata, "causal", True):
                # A non-causal draft block: every query token of a sequence
                # attends the same committed prefix and none of its siblings,
                # i.e. one single-token decode row per query token.
                if n_seq == 0 or n_tok % n_seq:
                    raise RuntimeError(
                        f"MLA fused decode: {n_tok} query tokens over {n_seq} sequences "
                        "is not a uniform per-sequence count"
                    )
                reps = n_tok // n_seq
                block_table = block_table.repeat_interleave(reps, dim=0)
                seq_lens = seq_lens.repeat_interleave(reps)
                n_seq = n_tok
            if n_tok != n_seq:
                if n_seq == 0 or n_tok % n_seq:
                    raise RuntimeError(
                        f"MLA fused decode: {n_tok} query tokens over {n_seq} sequences "
                        "is not a uniform per-sequence count"
                    )
                block_m = n_tok // n_seq
                ql_nope = ql_nope.reshape(n_seq, block_m, *ql_nope.shape[1:])
                q_pe = q_pe.reshape(n_seq, block_m, *q_pe.shape[1:])

            # Resolve page_size from the kv_cache geometry (not from the
            # stock MLA kv_cache — our shape is [num_blocks, block_size,
            # slot_bytes]).
            page_size = int(kv_c_and_k_pe_cache.size(1))
            scale = float(self.scale)

            dcp = int(getattr(self, "dcp_world_size", 1) or 1) > 1
            res = fused_decode(
                codec=codec,
                ql_nope=ql_nope,
                q_pe=q_pe,
                kv_cache=kv_c_and_k_pe_cache,
                block_table=block_table,
                seq_lens=seq_lens,
                scale=scale,
                page_size=page_size,
                out_dtype=model_dtype,
                # Host int from the builder: the batch's longest sequence,
                # which bounds the decode rows'.
                max_seq_len=int(attn_metadata.max_seq_len),
                return_lse=dcp,
            )
            # Parent returns (o, lse); only decode context parallelism's
            # cross-rank merge reads the LSE.
            out, lse = res if dcp else (res, None)
            out = out.reshape(n_tok, *out.shape[-2:])
            if lse is not None:
                lse = lse.reshape(n_tok, lse.shape[-1])
            return out, lse

        def forward_mha(
            self,
            q,
            kv_c_normed,
            k_pe,
            kv_c_and_k_pe_cache,
            attn_metadata,
            k_scale,
            output,
            output_scale=None,
        ) -> None:
            "Run MLA prefill using the configured cache path."
            if self._tq_latent is not None and kv_c_and_k_pe_cache.numel() != 0:
                return self._tq_latent.refuse_prefill()
            if self._tq_bypass or kv_c_and_k_pe_cache.numel() == 0:
                return super().forward_mha(
                    q,
                    kv_c_normed,
                    k_pe,
                    kv_c_and_k_pe_cache,
                    attn_metadata,
                    k_scale,
                    output,
                    output_scale=output_scale,
                )

            impl = resolve_mla_prefill_impl()
            codec = self._tq_get_codec(kv_c_and_k_pe_cache)

            if impl in ("reference", "kernel"):
                return self._tq_forward_mha_gather_dequant(
                    q,
                    kv_c_normed,
                    k_pe,
                    kv_c_and_k_pe_cache,
                    attn_metadata,
                    k_scale,
                    output,
                    codec,
                    use_kernel=(impl == "kernel"),
                    output_scale=output_scale,
                )

            active = self._tq_active_block_ids(attn_metadata, kv_c_and_k_pe_cache.size(1))
            bf16_cache = decompress_into_bf16(
                codec=codec,
                kv_cache=kv_c_and_k_pe_cache,
                active_block_ids=active,
            )
            return super().forward_mha(
                q,
                kv_c_normed,
                k_pe,
                bf16_cache,
                attn_metadata,
                k_scale,
                output,
                output_scale=output_scale,
            )

        def _make_gather_shim(self, codec, *, use_kernel: bool):
            "Build a gather-and-dequant shim for the packed cache."
            from tkv.runtime.mla import mla_prefill_reference

            if use_kernel:
                from tkv.kernels.cuda_mla_dequant_gather import (
                    tq_gather_and_dequant_mla,
                )

            def _shim(
                src_cache,
                dst,
                block_table,
                cu_seq_lens,
                token_to_seq,
                num_tokens,
                kv_cache_dtype,
                scale,
                seq_starts=None,
            ):
                # Identity: src_cache is OUR packed uint8 cache, dst is
                # the bounded bf16 workspace; both come from the
                # parent's _compute_prefill_context.
                if use_kernel:
                    tq_gather_and_dequant_mla(
                        src_cache=src_cache,
                        dst=dst,
                        block_table=block_table,
                        cu_seq_lens=cu_seq_lens,
                        token_to_seq=token_to_seq,
                        num_tokens=int(num_tokens),
                        codec=codec,
                        seq_starts=seq_starts,
                    )
                    return
                mla_prefill_reference(
                    src_cache=src_cache,
                    dst=dst,
                    block_table=block_table,
                    cu_seq_lens=cu_seq_lens,
                    token_to_seq=token_to_seq,
                    num_tokens=int(num_tokens),
                    codec=codec,
                    seq_starts=seq_starts,
                )

            return _shim

        def _get_gather_op(self):
            "Return the installed TQ gather shim or the parent operation."
            shim = getattr(self, "_tq_gather_shim", None)
            if shim is not None:
                return shim
            return super()._get_gather_op()

        def _tq_forward_mha_gather_dequant(
            self,
            q,
            kv_c_normed,
            k_pe,
            kv_c_and_k_pe_cache,
            attn_metadata,
            k_scale,
            output,
            codec,
            *,
            use_kernel: bool,
            output_scale=None,
        ) -> None:
            """MLA prefill with a TQ-aware gather-dequant shim.

            Installs a per-instance ``_tq_gather_shim`` for the duration
            of ``super().forward_mha``; the parent's
            ``_compute_prefill_context`` consults it via
            ``_get_gather_op``.
            """
            self._tq_gather_shim = self._make_gather_shim(codec, use_kernel=use_kernel)
            try:
                return super().forward_mha(
                    q,
                    kv_c_normed,
                    k_pe,
                    kv_c_and_k_pe_cache,
                    attn_metadata,
                    k_scale,
                    output,
                    output_scale=output_scale,
                )
            finally:
                self._tq_gather_shim = None

    TkvMLAImpl.__name__ = f"TkvMLA[{base_cls.__name__}]"
    TkvMLAImpl.__qualname__ = TkvMLAImpl.__name__
    return TkvMLAImpl


def _with_tkv_dtypes(base_backend_cls: type) -> list[str]:
    """The base backend's KV-cache dtypes plus the TKV ones."""
    base = list(getattr(base_backend_cls, "supported_kv_cache_dtypes", None) or [])
    return base + [d for d in ("tkv", *BYPASS_CACHE_DTYPES) if d not in base]


def make_turboquant_mla_backend_class(base_backend_cls: type) -> type:
    """Build a ``TkvMLABackend`` subclass that returns our impl.

    Returns a thin subclass of the stock vLLM MLA backend (e.g.
    TritonMLABackend) whose ``get_impl_cls`` produces
    ``make_turboquant_mla_impl_class(base.get_impl_cls())``.
    """
    cached = _TQ_BACKEND_CACHE.get(base_backend_cls)
    if cached is not None:
        return cached
    base_impl_cls = base_backend_cls.get_impl_cls()
    tq_impl_cls = make_turboquant_mla_impl_class(base_impl_cls)

    class TkvMLABackend(base_backend_cls):  # type: ignore[misc, valid-type]
        # The dtype gate engines read directly (vLLM >= 0.31 has no
        # get_supported_kv_cache_dtypes hook): the base backend's dtypes plus
        # the two TKV ones the wrapper serves.
        supported_kv_cache_dtypes = _with_tkv_dtypes(base_backend_cls)

        @staticmethod
        def get_impl_cls() -> type:
            return tq_impl_cls

        @staticmethod
        def get_name() -> str:
            # Keep the upstream name so vLLM's enum lookups are happy;
            # the impl class is what differs.
            return base_backend_cls.get_name()

        @staticmethod
        def get_builder_cls() -> type:
            "Return a builder configured for uniform decode rows."
            base_builder = base_backend_cls.get_builder_cls()
            if mla_bypass_active():
                return base_builder
            return uniform_decode_builder(base_builder)

        @classmethod
        def get_kv_cache_spec_class(cls, spec_kind: str = "full") -> type | None:
            "Return the MLA cache spec class for this run."
            if spec_kind != "mla":
                return None
            if not mla_bypass_active():
                from tkv.integrations.vllm.mla_spec import TkvMLAAttentionSpec

                return TkvMLAAttentionSpec
            if not mla_bypass_is_native():
                return None
            refuse_unadopted_bypass_container()
            from tkv.integrations.vllm.mla_spec import BypassMLAAttentionSpec

            return BypassMLAAttentionSpec

        @classmethod
        def customize_spec(cls, spec):
            "Convert the stock MLA spec to the selected cache spec."
            import dataclasses

            from vllm.v1.kv_cache_interface import MLAAttentionSpec

            spec = super().customize_spec(spec)
            target = cls.get_kv_cache_spec_class("mla")
            if target is None or isinstance(spec, target) or not isinstance(spec, MLAAttentionSpec):
                return spec
            names = {f.name for f in dataclasses.fields(target) if f.init}
            return target(
                **{
                    f.name: getattr(spec, f.name)
                    for f in dataclasses.fields(spec)
                    if f.init and f.name in names
                }
            )

        @classmethod
        def get_supported_kv_cache_dtypes(cls) -> list[str]:
            "Return supported KV-cache dtypes, including TKV options."
            base_supported = list(base_backend_cls.supported_kv_cache_dtypes)
            for dtype in ("tkv", *BYPASS_CACHE_DTYPES):
                if dtype not in base_supported:
                    base_supported.append(dtype)
            return base_supported

        @staticmethod
        def get_kv_cache_shape(
            num_blocks: int,
            block_size: int,
            num_kv_heads: int,
            head_size: int,
            cache_dtype_str: str = "auto",
        ) -> tuple[int, ...]:
            "Return the MLA KV-cache shape for the selected cache format."
            if mla_bypass_active():
                if mla_bypass_is_native():
                    from tkv.runtime.bypass_slot import bypass_latent_slot

                    refuse_unadopted_bypass_container()
                    return (
                        num_blocks,
                        block_size,
                        bypass_latent_slot().cache_last_dim(1, head_size),
                    )
                return base_backend_cls.get_kv_cache_shape(
                    num_blocks,
                    block_size,
                    num_kv_heads,
                    head_size,
                    UNQUANTIZED_MLA_CACHE_DTYPE
                    if is_bypass_cache_dtype(cache_dtype_str)
                    else cache_dtype_str,
                )
            from tkv.runtime.calibration import resolve_declared_tkv_bits
            from tkv.runtime.mla import mla_slot_bytes, split_head_size

            k_bw, _ = resolve_declared_tkv_bits(default=None)  # single source; MLA uses K
            # Default rope dim covers DeepSeek V2-Lite / V3 (576=512+64).
            lora, rope = split_head_size(head_size, tkv_flags().mla_rope_head_dim)
            slot_bytes = mla_slot_bytes(
                kv_lora_rank=lora,
                qk_rope_head_dim=rope,
                k_bit_width=k_bw,
            )
            return (num_blocks, block_size, slot_bytes)

    TkvMLABackend.__name__ = f"TkvMLABackend[{base_backend_cls.__name__}]"
    TkvMLABackend.__qualname__ = TkvMLABackend.__name__
    _TQ_BACKEND_CACHE[base_backend_cls] = TkvMLABackend
    return TkvMLABackend


_TQ_BACKEND_CACHE: dict[type, type] = {}
_UNIFORM_BUILDER_CACHE: dict[type, type] = {}


def uniform_decode_builder(base_builder: type) -> type:
    "Return a builder with VARLEN query support lowered to UNIFORM."
    support = getattr(base_builder, "query_len_support", None)
    if support is None or getattr(support, "name", None) != "VARLEN":
        return base_builder
    cached = _UNIFORM_BUILDER_CACHE.get(base_builder)
    if cached is None:
        cached = type(
            f"TkvUniformDecode[{base_builder.__name__}]",
            (base_builder,),
            {"query_len_support": type(support).UNIFORM},
        )
        _UNIFORM_BUILDER_CACHE[base_builder] = cached
    return cached


def tkv_mla_enabled() -> bool:
    "Return whether the MLA codec is enabled."
    return tkv_flags().mla_enable
