# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolve SGLang server arguments for the TKV integration."

import logging

from tkv.config import tkv_flags
from tkv.engine import refuse
from tkv.errors import TkvConfigError, TkvUnsupportedError
from tkv.integrations.sglang._adapter import requested_of_server_args

logger = logging.getLogger("tkv.integrations.sglang")


# The turbo-attn backend is the only one that can read a
# :class:`TkvPool`'s packed uint8 slab, so it is registered as the
# ``paired_attention_backend`` of both TKV kv-cache dtypes:
# :func:`_pair_kv_dtype_and_backend` then defaults either flag from the
# other. The quant decision (kv-cache-dtype / TKV_BITS)
# stays explicit.
_TKV_KV_CACHE_DTYPE = "tkv"
# tkv-bypass: the turbo attention kernels run over the model's own
# UNCOMPRESSED KV slab (no codec, no calibration) via the shared
# :class:`tkv.runtime.bypass_bf16.BypassBf16Attend` — the sglang analog of
# arbi-serve's ``paged_kv:tkv-bypass`` and the vLLM ``--kv-cache-dtype
# tkv-bypass``. Same ``turbo-attn`` backend; the pool allocates the
# engine-declared native slot instead of the packed uint8 codec slab.
_TKV_BYPASS_KV_CACHE_DTYPE = "tkv-bypass"
_TKV_BF16_KV_CACHE_DTYPE = "tkv-bf16"
_TKV_BYPASS_KV_CACHE_DTYPES = (_TKV_BYPASS_KV_CACHE_DTYPE, _TKV_BF16_KV_CACHE_DTYPE)
_TKV_KV_CACHE_DTYPES = (_TKV_KV_CACHE_DTYPE, *_TKV_BYPASS_KV_CACHE_DTYPES)
_TKV_ATTENTION_BACKEND = "turbo-attn"
# Provenance of the declarations tkv makes during SGLang's resolution.
_TKV_DECLARATION_SOURCE = "tkv"
# The upstream SGLang release arbicity/sglang-turbo `main` is rebased onto.
_SGLANG_BASE = "v1.0.0"


def _reject_conflicting_backend(server_args) -> None:
    "Raise when the KV cache dtype and attention backend conflict."
    dtype = getattr(server_args, "kv_cache_dtype", None)
    backend = getattr(server_args, "attention_backend", None)
    if dtype in _TKV_KV_CACHE_DTYPES and backend not in (
        None,
        _TKV_ATTENTION_BACKEND,
    ):
        raise RuntimeError(
            f"\n\nTURBO ATTENTION CONFIG CONFLICT: --kv-cache-dtype={dtype} "
            f"requires --attention-backend={_TKV_ATTENTION_BACKEND} (the only "
            f"backend that can read a TkvPool), but --attention-backend="
            f"{backend!r} was set.\n"
            "\n"
            f"Either drop --attention-backend (it is paired with "
            f"--kv-cache-dtype={dtype}) or set it to "
            f"{_TKV_ATTENTION_BACKEND!r}.\n"
        )
    if backend == _TKV_ATTENTION_BACKEND and dtype not in (
        "auto",
        *_TKV_KV_CACHE_DTYPES,
    ):
        raise RuntimeError(
            f"\n\nTURBO ATTENTION CONFIG CONFLICT: --attention-backend="
            f"{_TKV_ATTENTION_BACKEND} reads a TkvPool, but --kv-cache-dtype="
            f"{dtype!r} allocates a built-in pool.\n"
            "\n"
            f"Either drop --kv-cache-dtype (it is paired with "
            f"--attention-backend={_TKV_ATTENTION_BACKEND}) or set it to one "
            f"of {list(_TKV_KV_CACHE_DTYPES)}.\n"
        )


def _selects_tkv(server_args) -> bool:
    "Whether the server arguments select a TKV pool."
    return (
        getattr(server_args, "kv_cache_dtype", None) in _TKV_KV_CACHE_DTYPES
        or getattr(server_args, "attention_backend", None) == _TKV_ATTENTION_BACKEND
    )


def _tkv_page_size_override(server_args) -> int | None:
    "Return the differing ``TKV_PAGE_SIZE`` override, if set."
    env_ps = tkv_flags().page_size  # 0 = unset
    if env_ps and env_ps != getattr(server_args, "page_size", None):
        return env_ps
    return None


def _mamba_track_interval_alignment(server_args) -> int | None:
    "Return the next page-aligned tracking interval, or ``None`` if already aligned."
    mti = getattr(server_args, "mamba_track_interval", None)
    ps = int(getattr(server_args, "page_size", 1) or 1)
    if not mti or ps <= 1:
        return None
    mti = int(mti)
    aligned = ((mti + ps - 1) // ps) * ps
    return aligned if aligned != mti else None


#: The page size a codec cache takes when neither ``--page-size`` nor
#: ``TKV_PAGE_SIZE`` names one, on every model the paged codec cache serves
#: (dense and hybrid GDN/Mamba alike; MLA keeps its token-level pool). The
#: smallest page that holds page-tail slots (tkv.runtime.layout.page_layout),
#: which drop the per-token row padding a token-level (page_size=1) slot
#: carries. Token-level pages are also slow to decode at high batch: SGLang's
#: page_size=1 allocator hands each decode step's new tokens out of one free
#: list, so at batch B a sequence's generated tokens land B slots apart, and
#: the free list scatters further as requests of mixed length come and go.
#: The decode kernel then walks one page-table entry and one isolated slot per
#: token. MiniCPM5-2B at c64 x 2K on an RTX 4090: decode attention 70 vs 47 us
#: per layer, TPOT 11.1-13.8 ms (drifting with the server's history) at page 1
#: vs 10.9-11.5 ms at page 16.
DEFAULT_CODEC_PAGE_SIZE = 16


def _model_hf_configs(server_args) -> tuple:
    """The model's HF config and its text config (multimodal wrappers), or
    ``()`` when the config cannot be read."""
    try:
        from transformers import AutoConfig

        cfg = AutoConfig.from_pretrained(
            server_args.model_path,
            trust_remote_code=bool(getattr(server_args, "trust_remote_code", False)),
        )
    except Exception:
        return ()
    return tuple(c for c in (cfg, getattr(cfg, "text_config", None)) if c is not None)


def _model_is_mla(server_args) -> bool:
    """Whether the model's readable config declares a latent ``kv_lora_rank``."""
    return any(getattr(c, "kv_lora_rank", None) for c in _model_hf_configs(server_args))


def _model_takes_paged_codec(server_args) -> bool:
    "Whether the model uses a paged codec cache."
    cfgs = _model_hf_configs(server_args)
    if not cfgs:
        return False
    return not any(getattr(c, "kv_lora_rank", None) for c in cfgs)


def _tkv_default_page_size(server_args) -> int | None:
    "Return the default page size for an unspecified paged codec cache."
    known = getattr(server_args, "_tkv_default_page_size", "unset")
    if known != "unset":
        return known
    want = None
    if (
        getattr(server_args, "page_size", None) is None
        and not tkv_flags().page_size
        and getattr(server_args, "kv_cache_dtype", None) not in _TKV_BYPASS_KV_CACHE_DTYPES
        and _model_takes_paged_codec(server_args)
    ):
        want = DEFAULT_CODEC_PAGE_SIZE
    try:
        object.__setattr__(server_args, "_tkv_default_page_size", want)
    except Exception:
        pass
    return want


def _resolve_tkv_server_args(server_args, write) -> None:
    "Apply the page-size setting and validate the tracking interval."
    page_size = _tkv_page_size_override(server_args)
    default = _tkv_default_page_size(server_args)
    if page_size is None and default is not None and server_args.page_size != default:
        logger.info(
            "TKV: page_size=%d for the codec cache (page-tail slots, page-local "
            "decode reads; --page-size or TKV_PAGE_SIZE overrides).",
            default,
        )
        write(page_size=default)
    if page_size is not None:
        logger.info(
            "TKV: TKV_PAGE_SIZE=%d overrides page_size=%r for the codec cache.",
            page_size,
            getattr(server_args, "page_size", None),
        )
        write(page_size=page_size)
    interval = _mamba_track_interval_alignment(server_args)
    if interval is not None:
        # SGLang asserts the interval is a page multiple on a hybrid GDN/Mamba
        # model, and from v0.5.21 a plugin may not move it: it is operator
        # input, not a field resolution declares.
        raise TkvConfigError(
            f"TKV: --mamba-track-interval {server_args.mamba_track_interval} is not a "
            f"multiple of page_size={server_args.page_size}, which SGLang requires on a "
            f"hybrid GDN/Mamba model. Pass --mamba-track-interval {interval}."
        )


def _resolving(server_args):
    "Return a live view of resolved arguments when available."
    try:
        from sglang.srt.arg_groups.overrides import resolving_view
    except ImportError:
        return server_args
    return resolving_view(server_args)


def _declarer(server_args):
    "Return a writer for this resolution's field declarations."
    try:
        from sglang.srt.arg_groups.overrides import declare_resolution
    except ImportError:

        def write(**fields) -> None:
            for name, value in fields.items():
                setattr(server_args, name, value)

        return write

    def write(**fields) -> None:
        declare_resolution(server_args, _TKV_DECLARATION_SOURCE, **fields)

    return write


def _pair_kv_dtype_and_backend(server_args, write) -> None:
    "Pair the plugin cache dtype with its attention backend."
    try:
        from sglang.srt.plugins import kv_cache as sg_kv
    except ImportError:  # no plugin registry: nothing is paired
        return

    dtype = getattr(server_args, "kv_cache_dtype", None)
    backend = getattr(server_args, "attention_backend", None)
    if backend is None and dtype is not None and sg_kv.is_registered(dtype):
        paired = sg_kv.get_paired_attention_backend(dtype)
        if paired is not None:
            logger.info(
                "Auto-selecting --attention-backend %r for plugin-registered "
                "--kv-cache-dtype %r. Pass --attention-backend to override.",
                paired,
                dtype,
            )
            write(attention_backend=paired)
    elif backend is not None and dtype == "auto":
        paired_dtype = sg_kv.find_dtype_paired_with_backend(backend)
        if paired_dtype is not None:
            logger.info(
                "Auto-selecting --kv-cache-dtype %r for plugin-paired "
                "--attention-backend %r. Pass --kv-cache-dtype to override.",
                paired_dtype,
                backend,
            )
            write(kv_cache_dtype=paired_dtype)


def _tkv_pre_resolution(server_args, previous) -> None:
    "Run TKV checks and resolve settings during pre-resolution."
    previous(server_args)
    view = _resolving(server_args)
    _reject_conflicting_backend(view)
    write = _declarer(server_args)
    _pair_kv_dtype_and_backend(view, write)
    if _selects_tkv(view):
        _resolve_tkv_server_args(view, write)


def _tkv_final_check(server_args, previous) -> None:
    "Reapply page-size settings and validate TKV configuration."
    previous(server_args)
    view = _resolving(server_args)
    if not _selects_tkv(view):
        return
    _resolve_tkv_server_args(view, _declarer(server_args))
    from tkv.integrations.sglang import _config_plan

    refuse(
        _config_plan(),
        requested_of_server_args(
            view, is_mla=_model_is_mla(view), page_size=getattr(view, "page_size", None)
        ),
    )


#: The SGLang resolution step tkv's pre-pass runs after: the earliest one
#: with the model path resolved, ahead of every step that picks an attention
#: backend or reads ``page_size``.
_PRE_RESOLUTION_STEP = "handle_missing_default_values"
#: SGLang's last overridable resolution step.
_FINAL_RESOLUTION_STEP = "validate_deepep_v2_dispatch_token_budget"

_RESOLUTION_HOOKS_INSTALLED = False


def _install_resolution_hooks() -> None:
    """Register tkv's passes as SGLang resolution hooks
    (``sglang.srt.arg_groups.resolution_hooks``). Idempotent."""
    global _RESOLUTION_HOOKS_INSTALLED
    if _RESOLUTION_HOOKS_INSTALLED:
        return
    try:
        from sglang.srt.arg_groups.resolution_hooks import register_resolution_hook
    except ImportError as e:
        raise StaleSglangForkError(
            f"The installed SGLang has no resolution hooks ({e}). TKV needs "
            f"arbicity/sglang-turbo `main` (upstream {_SGLANG_BASE} plus the plugin-seam commit)."
        ) from e
    register_resolution_hook(_PRE_RESOLUTION_STEP)(_tkv_pre_resolution)
    register_resolution_hook(_FINAL_RESOLUTION_STEP)(_tkv_final_check)
    _RESOLUTION_HOOKS_INSTALLED = True


class StaleSglangForkError(TkvUnsupportedError):
    """The installed SGLang lacks a plugin seam this integration needs."""
