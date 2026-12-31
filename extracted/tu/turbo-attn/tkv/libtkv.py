# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
"""Discovery and lazy loader for standalone libtkv.so + tkv.h + _tkv_capi (zero libtorch)."""

from __future__ import annotations

import functools
import importlib.machinery
import importlib.util
import os
import pathlib
import sysconfig
from typing import Any

_PKG_DIR = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _PKG_DIR.parent


def _candidate_lib_dirs() -> list[pathlib.Path]:
    dirs: list[pathlib.Path] = []
    from tkv.config import tkv_flags

    env_dir = tkv_flags().lib_dir
    if env_dir:
        dirs.append(pathlib.Path(env_dir))
    env_build = os.environ.get("BUILD_DIR", "").strip()
    if env_build:
        dirs.append(pathlib.Path(env_build))
    dirs.append(_PKG_DIR / "_c_api" / "lib")
    dirs.append(_REPO_ROOT / "c_api" / "build")
    return dirs


def _candidate_include_dirs() -> list[pathlib.Path]:
    dirs: list[pathlib.Path] = []
    from tkv.config import tkv_flags

    env_inc = tkv_flags().include_dir
    if env_inc:
        dirs.append(pathlib.Path(env_inc))
    dirs.append(_PKG_DIR / "_c_api" / "include")
    dirs.append(_REPO_ROOT / "include")
    return dirs


def c_api_paths() -> dict[str, str]:
    """Return paths to standalone libtkv.so, include/tkv.h, and _tkv_capi for C++ & Python consumers.

    Downstream C++ builds (e.g. arbi-serve LayerRunner) can query:
        python -c "import tkv, json; print(json.dumps(tkv.c_api_paths()))"
    """
    include_dir = ""
    header = ""
    for d in _candidate_include_dirs():
        h = d / "tkv.h"
        if h.is_file():
            include_dir = str(d)
            header = str(h)
            break

    ext_suffix = sysconfig.get_config_var("EXT_SUFFIX") or ".so"
    lib_dir = ""
    libtkv = ""
    capi_ext = ""
    for d in _candidate_lib_dirs():
        so = d / "libtkv.so"
        if so.is_file() and not libtkv:
            lib_dir = str(d)
            libtkv = str(so)
        ext = d / f"_tkv_capi{ext_suffix}"
        if ext.is_file() and not capi_ext:
            capi_ext = str(ext)

    from tkv.config import tkv_flags

    fatbin_dir = tkv_flags().fatbin_dir
    if not fatbin_dir and lib_dir:
        fatbin_dir = lib_dir

    return {
        "include_dir": include_dir,
        "header": header,
        "lib_dir": lib_dir,
        "libtkv": libtkv,
        "capi_ext": capi_ext,
        "fatbin_dir": fatbin_dir,
    }


@functools.cache
def load_capi() -> Any | None:
    """Load the zero-libtorch _tkv_capi CPython C-API module, or None if not built."""
    from tkv.config import tkv_flags

    if not tkv_flags().native_libtkv:
        return None
    paths = c_api_paths()
    ext_path = paths["capi_ext"]
    if not ext_path:
        try:
            import _tkv_capi  # type: ignore[import-not-found]

            return _tkv_capi
        except ImportError:
            return None
    spec = importlib.util.spec_from_file_location("_tkv_capi", ext_path)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def available() -> bool:
    """Return True when standalone libtkv.so + _tkv_capi are loaded and active."""
    return load_capi() is not None


def find_fatbin(stem: str, arch: str = "sm_89") -> str | None:
    """Locate a pre-built device-only fatbin (e.g. 'mla_glue', 'kda', 'ring_stage')."""
    fname = f"{stem}_{arch}.fatbin"
    candidates: list[pathlib.Path] = []
    from tkv.config import tkv_flags

    env_fb = tkv_flags().fatbin_dir
    if env_fb:
        candidates.append(pathlib.Path(env_fb) / fname)
    for d in _candidate_lib_dirs():
        candidates.append(d / fname)
    for p in candidates:
        if p.is_file():
            return str(p)
    return None


@functools.cache
def get_mla_glue(arch: str = "sm_89") -> Any | None:
    capi = load_capi()
    if capi is None:
        return None
    fb = find_fatbin("mla_glue", arch)
    if not fb:
        return None
    return capi.mla_glue_load(fb)


@functools.cache
def get_kda_mod(arch: str = "sm_89") -> Any | None:
    capi = load_capi()
    if capi is None:
        return None
    fb = find_fatbin("kda", arch)
    if not fb:
        return None
    return capi.kda_mod_load(fb)


@functools.cache
def get_qsa_mod(arch: str = "sm_89") -> Any | None:
    capi = load_capi()
    if capi is None:
        return None
    fb = find_fatbin("sparse_topk", arch)
    if not fb:
        return None
    return capi.qsa_mod_load(fb)


class _NativeVariant:
    """Zero-libtorch device-module handle backed by standalone libtkv.so + _tkv_capi.

    Exposes the same callable/metadata surface as a ``tkv_launch_host`` bound variant.
    If a legacy C++ binder (``_tkv_layer.h`` or ``_prefill_bind.h``) explicitly reads
    ``._module``, it lazily resolves the torch-side adapter handle on demand so direct
    prefill calls never trigger ``tkv_launch_host`` JIT.
    """

    def __init__(self, *, _lazy_module=None, **attrs: Any) -> None:
        self.__dict__.update(attrs)
        self._lazy_module_fn = _lazy_module

    def __getattr__(self, name: str) -> Any:
        if name == "_module" and self._lazy_module_fn is not None:
            mod = self._lazy_module_fn()
            self.__dict__["_module"] = mod
            return mod
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")


def bind_bf16_variant(path: str, *, _lazy_module=None) -> Any | None:
    """Bind a bf16 prefill device fatbin via standalone libtkv.so (zero launch_host JIT)."""
    capi = load_capi()
    if capi is None or not hasattr(capi, "prefill_bf16_mod_load"):
        return None

    mod_holder: list[Any] = [None]

    def _ready():
        if mod_holder[0] is None:
            mod_holder[0] = capi.prefill_bf16_mod_load(path)
        return mod_holder[0]

    def bf16_paged_prefill_forward(
        q,
        k,
        v,
        block_table,
        cu_q,
        cu_k,
        out,
        lse,
        softmax_scale,
        causal,
        window_left,
        window_right,
        sink,
        ancestor_mask,
        num_splits,
        o_accum,
        lse_accum,
        softcap,
        alibi_slopes,
        rel_r,
        rel_p,
        k_scale,
        v_scale,
        k_norm=None,
        v_norm=None,
        k_tab=None,
        v_tab=None,
        k_lut=None,
        v_lut=None,
        fresh_k=None,
        fresh_v=None,
        cached_len=None,
        fresh_off=None,
        keys_out=None,
        values_out=None,
        key_first=0,
        key_count=0,
    ):
        import torch

        mod = _ready()
        is_paged = block_table is not None
        q_eb = q.element_size()
        kv_eb = k.element_size()
        o_eb = out.element_size()
        total_q = int(q.size(0))
        num_q_heads = int(q.size(1))
        num_kv_heads = int(k.size(2) if is_paged else k.size(1))
        num_seqs = int(cu_q.size(0)) - 1
        meta = capi.prefill_bf16_get_meta(mod)
        rel_e = 0
        if meta["relbias"] == 2 and rel_r is not None:
            rel_e = int(rel_r.size(-1))
        elif meta["relbias"] == 1 and rel_p is not None:
            rel_e = int(rel_p.size(1))
        sink_tok = 1 if (sink is not None and sink.dim() == 2) else 0
        anc_m = int(ancestor_mask.size(1)) if ancestor_mask is not None else 0
        anc_ss = (
            (anc_m * anc_m)
            if (ancestor_mask is not None and ancestor_mask.size(0) == num_seqs)
            else 0
        )
        codec_cfg: dict[str, Any] | None = None
        if meta["kv_fmt"] == 3:
            kn_eb = k_norm.element_size() if k_norm is not None else 0
            vn_eb = v_norm.element_size() if v_norm is not None else 0
            fk_eb = fresh_k.element_size() if fresh_k is not None else 0
            codec_cfg = {
                "k_norm": k_norm,
                "v_norm": v_norm,
                "k_norm_page_bytes": int(k_norm.stride(0) * kn_eb)
                if (k_norm is not None and is_paged)
                else 0,
                "k_norm_tok_bytes": int(k_norm.stride(1 if is_paged else 0) * kn_eb)
                if k_norm is not None
                else 0,
                "k_norm_head_bytes": int(k_norm.stride(2 if is_paged else 1) * kn_eb)
                if k_norm is not None
                else 0,
                "v_norm_page_bytes": int(v_norm.stride(0) * vn_eb)
                if (v_norm is not None and is_paged)
                else 0,
                "v_norm_tok_bytes": int(v_norm.stride(1 if is_paged else 0) * vn_eb)
                if v_norm is not None
                else 0,
                "v_norm_head_bytes": int(v_norm.stride(2 if is_paged else 1) * vn_eb)
                if v_norm is not None
                else 0,
                "k_lut": k_lut,
                "v_lut": v_lut,
                "k_tab_host": k_tab.detach().to(device="cpu", dtype=torch.int64).tolist()
                if k_tab is not None
                else None,
                "v_tab_host": v_tab.detach().to(device="cpu", dtype=torch.int64).tolist()
                if v_tab is not None
                else None,
                "fresh_k": fresh_k,
                "fresh_v": fresh_v,
                "fresh_tok_bytes": int(fresh_k.stride(0) * fk_eb) if fresh_k is not None else 0,
                "fresh_head_bytes": int(fresh_k.stride(1) * fk_eb) if fresh_k is not None else 0,
                "cached_len": cached_len,
                "fresh_off": fresh_off,
                "keys_out": keys_out,
                "values_out": values_out,
                "decode_rows": int(keys_out.size(0)) if keys_out is not None else 0,
            }
        call_args = (
            mod,
            q,
            k,
            v,
            block_table,
            cu_q,
            cu_k,
            out,
            lse,
            o_accum,
            lse_accum,
            int(q.stride(0) * q_eb),
            int(q.stride(1) * q_eb),
            int(k.stride(0) * kv_eb) if is_paged else 0,
            int(k.stride(1 if is_paged else 0) * kv_eb),
            int(k.stride(2 if is_paged else 1) * kv_eb),
            int(v.stride(0) * kv_eb) if is_paged else 0,
            int(v.stride(1 if is_paged else 0) * kv_eb),
            int(v.stride(2 if is_paged else 1) * kv_eb),
            int(out.stride(0) * o_eb),
            int(out.stride(1) * o_eb),
            int(block_table.stride(0)) if is_paged else 0,
            int(k.size(1)) if is_paged else 1,
            total_q,
            num_q_heads,
            num_kv_heads,
            num_seqs,
            int(num_splits),
            float(softmax_scale),
            1 if causal else 0,
            int(window_left),
            int(window_right),
            float(softcap),
            float(k_scale),
            float(v_scale),
            sink,
            sink_tok,
            ancestor_mask,
            anc_m,
            anc_ss,
            alibi_slopes,
            rel_r,
            rel_p,
            rel_e,
            int(key_first),
            int(key_count),
            torch.cuda.current_stream(q.device).cuda_stream,
        )
        if codec_cfg is not None:
            capi.attn_prefill_bf16(*call_args, codec_cfg)
        else:
            capi.attn_prefill_bf16(*call_args)

    def preload():
        _ready()
        return 1

    def meta():
        return capi.prefill_bf16_get_meta(_ready())

    return _NativeVariant(
        _lazy_module=_lazy_module,
        __file__=path,
        _native_libtkv=True,
        _ready=_ready,
        bf16_paged_prefill_forward=bf16_paged_prefill_forward,
        preload=preload,
        meta=meta,
    )


def bind_prefill_int8_variant(path: str, *, _lazy_module=None) -> Any | None:
    """Bind an int8 prefill device fatbin via standalone libtkv.so (zero launch_host JIT)."""
    capi = load_capi()
    if capi is None or not hasattr(capi, "prefill_int8_mod_load"):
        return None

    mod_holder: list[Any] = [None]

    def _ready():
        if mod_holder[0] is None:
            mod_holder[0] = capi.prefill_int8_mod_load(path)
        return mod_holder[0]

    def ni8_prefill_forward(
        q,
        q_i8,
        q_scale,
        kv_cache,
        block_table,
        cu_q,
        cu_k,
        k_lut,
        v_lut,
        k_tab,
        v_tab,
        k_unit,
        v_unit,
        vmax,
        fresh_k,
        fresh_v,
        cached_len,
        fresh_off,
        out,
        lse,
        num_kv_heads,
        k_packed_off,
        v_packed_off,
        k_norm_off,
        v_norm_off,
        softmax_scale,
        causal,
        window_left,
        window_right,
        sink,
        ancestor_mask,
        num_splits,
        o_accum,
        lse_accum,
        prof,
        tile_counter,
        max_seqlen_k_bound,
        pd_scratch,
        fresh_s8,
        kv_lo,
        kv_hi,
        carry,
        phases,
        ring_q,
        ring_s,
        ring_tag,
        ring_w,
        ring_entries,
        ring_idx,
        softcap,
        alibi_slopes,
        rel_r,
        rel_p,
        norm_q,
        norm_k,
        norm_eps,
        rope_cos,
        rope_sin,
        mb_part,
        pool_splits,
        sp_ids,
        sp_bs,
    ):
        import torch

        mod = _ready()
        meta = capi.prefill_int8_get_meta(mod)
        fresh_build = bool(meta["fresh"])
        nb = int(kv_cache.size(0)) if not fresh_build else 0
        bs = int(kv_cache.size(1)) if not fresh_build else 1
        row = int(kv_cache.size(2)) if not fresh_build else 0
        kv_rs = (
            (int(kv_cache.stride(1)) if bs > 1 else (int(kv_cache.stride(0)) if nb > 1 else row))
            if not fresh_build
            else 0
        )
        kv_ps = (int(kv_cache.stride(0)) if nb > 1 else bs * kv_rs) if not fresh_build else 0
        num_seqs = int(cu_q.numel()) - 1
        anc_m = int(ancestor_mask.size(1)) if ancestor_mask is not None else 0
        anc_ss = 0 if (ancestor_mask is None or ancestor_mask.size(0) == 1) else anc_m * anc_m
        rel_e = 0
        if meta["relbias"] in (1, 3) and rel_p is not None:
            rel_e = int(rel_p.size(1))
        elif meta["relbias"] == 2 and rel_r is not None:
            rel_e = int(rel_r.size(2))
        cfg = {
            "q": q,
            "q_i8": q_i8,
            "q_scale": q_scale,
            "kv_cache": kv_cache if not fresh_build else None,
            "block_table": block_table if not fresh_build else None,
            "cu_q": cu_q,
            "cu_k": cu_k,
            "k_lut": k_lut,
            "v_lut": v_lut,
            "k_tab": k_tab,
            "v_tab": v_tab,
            "vmax": vmax,
            "fresh_k": fresh_k,
            "fresh_v": fresh_v,
            "cached_len": cached_len,
            "fresh_off": fresh_off,
            "out": out,
            "lse": lse,
            "total_q": int(q.size(0)),
            "num_q_heads": int(q.size(1)),
            "num_kv_heads": int(num_kv_heads),
            "num_seqs": num_seqs,
            "page_size": bs,
            "bt_row_stride": int(block_table.stride(0)) if not fresh_build else 0,
            "table_pages": int(block_table.size(1)) if not fresh_build else 0,
            "cache_pages": nb,
            "kv_row_stride": kv_rs,
            "kv_page_stride": kv_ps,
            "k_packed_off": int(k_packed_off),
            "v_packed_off": int(v_packed_off),
            "k_norm_off": int(k_norm_off),
            "v_norm_off": int(v_norm_off),
            "page_tail": 1 if (not fresh_build and int(k_norm_off) >= row) else 0,
            "q_tok_stride": int(q.stride(0)),
            "out_tok_stride": int(out.stride(0)),
            "kv_tok_stride": int(fresh_k.stride(0)) if (fresh_build and fresh_k is not None) else 0,
            "fresh_rows": int(fresh_k.size(0)) if fresh_k is not None else 0,
            "fresh_s8": 1 if fresh_s8 else 0,
            "k_unit": float(k_unit),
            "v_unit": float(v_unit),
            "softmax_scale": float(softmax_scale),
            "softcap": float(softcap),
            "causal": 1 if causal else 0,
            "window_left": int(window_left),
            "window_right": int(window_right),
            "sink": sink,
            "sink_tok": 1 if (sink is not None and sink.dim() == 2) else 0,
            "ancestor_mask": ancestor_mask,
            "ancestor_m": anc_m,
            "ancestor_seq_stride": anc_ss,
            "num_splits": int(num_splits),
            "pool_splits": int(pool_splits),
            "o_accum": o_accum,
            "lse_accum": lse_accum,
            "prof": prof,
            "tile_counter": tile_counter,
            "max_seqlen_k_bound": int(max_seqlen_k_bound),
            "pd_scratch": pd_scratch,
            "pd_scratch_bytes": int(pd_scratch.numel()) if pd_scratch is not None else 0,
            "kv_lo": int(kv_lo),
            "kv_hi": int(kv_hi),
            "carry": int(carry),
            "phases": int(phases),
            "mb_part": int(mb_part),
            "ring_q": ring_q,
            "ring_s": ring_s,
            "ring_tag": ring_tag,
            "ring_w": int(ring_w),
            "ring_entries": int(ring_entries),
            "ring_idx": ring_idx,
            "alibi_slopes": alibi_slopes,
            "rel_r": rel_r,
            "rel_p": rel_p,
            "rel_e": rel_e,
            "norm_q": norm_q,
            "norm_k": norm_k,
            "norm_eps": float(norm_eps),
            "rope_cos": rope_cos,
            "rope_sin": rope_sin,
            "rope_tok": int(rope_cos.stride(0)) if rope_cos is not None else 0,
            "rope_pair": 1 if (rope_cos is not None and rope_cos.size(1) == meta["d"] // 2) else 0,
            "sp_ids": sp_ids,
            "sp_k": int(sp_ids.size(1)) if sp_ids is not None else 0,
            "sp_stride": int(sp_ids.stride(0)) if sp_ids is not None else 0,
            "sp_bs": int(sp_bs),
        }
        capi.attn_prefill_int8(mod, cfg, torch.cuda.current_stream(q.device).cuda_stream)

    def ctas_per_sm(device: int = 0):
        return capi.prefill_int8_ctas_per_sm(_ready(), int(device))

    def preload():
        _ready()
        return 1

    def meta():
        return capi.prefill_int8_get_meta(_ready())

    return _NativeVariant(
        _lazy_module=_lazy_module,
        __file__=path,
        _native_libtkv=True,
        _ready=_ready,
        ni8_prefill_forward=ni8_prefill_forward,
        ctas_per_sm=ctas_per_sm,
        preload=preload,
        meta=meta,
    )
