"""Compile kernels and report their ptxas register and spill profiles."""

from __future__ import annotations

import functools
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

from tkv.kernels._jit_common import NVCC_DIAGNOSTIC_FLAGS, TORCH_CUDA_CXX_FLAG
from tkv.kernels._smem_budget import smem_optin_cflags
from tkv.kernels._turbo_attn_decode_common import score_mod_defines
from tkv.kernels.turbo_attn_decode import (
    _RANGE_FULL,
    _UNIFIED_SPLITK_CU,
    _WIDE_MMA_VEC,
    DECODE_HPW_MMA,
    LEGACY_MIN_BLOCKS_PER_SM,
    SWEPT_MIN_BLOCKS_PER_SM,
    decode_cta_threads,
    default_decode_min_blocks_per_sm,
    mma_precision_defines,
    mtp_occupancy_axes,
    mtp_smem_half,
    resolve_decode_hpw,
    resolve_decode_variant_flags,
    verify_mma_wide_on,
    wide_verify_row_tile,
)

# Ada/Hopper/Blackwell SMs all expose a 64K x 32-bit register file and the
# 1536-thread / 48-warp / 32-block occupancy limits used below. If a future
# arch differs, add it here — the gate degrades to "regs only" otherwise.
_REGS_PER_SM = 65536
_MAX_WARPS_PER_SM = 48
_MAX_BLOCKS_PER_SM = 32
_REG_ALLOC_GRANULARITY = 256  # regs are allocated per-warp in 256-reg steps


#: Loader template arguments the unified ``.cu`` instantiates every decode
#: entry for. Both are shipping arms — ``TkvDecodeLoader`` is the codec path,
#: ``BypassDecodeLoaderT`` the raw 16-bit one — so a probe that returns
#: fewer than these is not "clean", it is blind. Callers that gate on the
#: probe should assert the returned key set against this.
#:
#: The bypass arm is spelled with its template suffix because that is what
#: ptxas emits: it is ``BypassDecodeLoaderT<Elem>``, and the mangled name
#: bounds the identifier at the template's own length prefix. One entry per
#: translation unit either way — a TU compiles the bf16 arm or the fp16 one,
#: never both — so the key does not need to carry the element type.
DECODE_LOADERS = ("BypassDecodeLoaderT", "TkvDecodeLoader")


@dataclass(frozen=True)
class SpillProfile:
    "ptxas profile for one kernel geometry and loader."

    block_m: int
    tile_tokens: int
    regs: int
    spill_store_bytes: int
    spill_load_bytes: int
    threads_per_cta: int
    loader: str
    #: Static shared memory ptxas allocated to the entry. Zero when ptxas
    #: printed no ``bytes smem`` field, which it omits at zero and for
    #: memory the launch supplies dynamically.
    smem_bytes: int = 0

    @property
    def spills(self) -> bool:
        return self.spill_store_bytes > 0 or self.spill_load_bytes > 0

    @property
    def ctas_per_sm(self) -> int:
        """Register- and thread-limited resident CTAs/SM (occupancy proxy)."""
        regs_per_warp = (
            (self.regs * 32 + _REG_ALLOC_GRANULARITY - 1)
            // _REG_ALLOC_GRANULARITY
            * _REG_ALLOC_GRANULARITY
        )
        warps_per_cta = max(1, self.threads_per_cta // 32)
        by_regs = _REGS_PER_SM // max(1, regs_per_warp * warps_per_cta)
        by_threads = _MAX_WARPS_PER_SM // warps_per_cta
        return max(0, min(by_regs, by_threads, _MAX_BLOCKS_PER_SM))

    def passes(self, *, min_ctas_per_sm: int = 1) -> bool:
        """True iff the geometry is spill-free and reaches the occupancy floor."""
        return (not self.spills) and self.ctas_per_sm >= min_ctas_per_sm


def decode_min_blocks_candidates(vec_size: int) -> tuple[int, ...]:
    "Return launch-bounds minBlocks hints available for this decode shape."
    return tuple(
        sorted(
            {
                *(int(v) for v in SWEPT_MIN_BLOCKS_PER_SM),
                int(default_decode_min_blocks_per_sm(vec_size)),
                int(LEGACY_MIN_BLOCKS_PER_SM),
            }
        )
    )


def worst_case(profiles: dict[str, SpillProfile]) -> SpillProfile:
    "Return a conservative envelope over loader profiles for one geometry."
    if not profiles:
        raise ValueError("worst_case() needs at least one loader profile")
    vals = list(profiles.values())
    return SpillProfile(
        block_m=vals[0].block_m,
        tile_tokens=vals[0].tile_tokens,
        regs=max(p.regs for p in vals),
        spill_store_bytes=max(p.spill_store_bytes for p in vals),
        spill_load_bytes=max(p.spill_load_bytes for p in vals),
        threads_per_cta=vals[0].threads_per_cta,
        loader="<envelope>",
        smem_bytes=max(p.smem_bytes for p in vals),
    )


@functools.lru_cache(maxsize=1)
def _nvcc() -> str:
    cuda_home = os.environ.get("CUDA_HOME") or os.environ.get("CUDA_PATH") or "/usr/local/cuda"
    cand = os.path.join(cuda_home, "bin", "nvcc")
    return cand if os.path.exists(cand) else (shutil.which("nvcc") or cand)


@functools.lru_cache(maxsize=1)
def _torch_includes() -> tuple[str, ...]:
    import sysconfig  # noqa: PLC0415

    # torch's CUDA include_paths raises "CUDA_HOME not set" under a CPU-only
    # torch build (no auto-detect). When nvcc resolves but CUDA_HOME isn't
    # exported (e.g. a heterogeneous CI runner), derive it from the nvcc
    # location so the probe is self-sufficient anywhere a toolkit exists.
    if not (os.environ.get("CUDA_HOME") or os.environ.get("CUDA_PATH")):
        nvcc = _nvcc()
        if os.path.exists(nvcc):
            os.environ["CUDA_HOME"] = os.path.dirname(os.path.dirname(nvcc))

    from torch.utils.cpp_extension import include_paths  # noqa: PLC0415

    incs = list(include_paths(device_type="cuda"))
    # torch/extension.h -> python_headers.h -> <Python.h>, so the CPython
    # include dir must be on the path too (cpp_extension adds it via the host
    # compiler env; a bare nvcc call does not).
    py_inc = sysconfig.get_path("include")
    if py_inc and py_inc not in incs:
        incs.append(py_inc)
    return tuple(incs)


def _parse_entries(log: str, entry_pat: str) -> dict[str, tuple[int, int, int]]:
    "Parse matching ptxas entries into loader-keyed register and spill counts."
    pat = re.compile(
        r"Function properties for \S*" + entry_pat + r"I(?P<n>\d+)(?P<sym>[A-Za-z_]\w*)\S*\s*\n"
        r"\s*\d+ bytes stack frame, (?P<st>\d+) bytes spill stores, "
        r"(?P<ld>\d+) bytes spill loads\s*\n"
        r"ptxas info\s*:\s*Used (?P<regs>\d+) registers"
    )
    out: dict[str, tuple[int, int, int]] = {}
    for m in pat.finditer(log):
        loader = m.group("sym")[: int(m.group("n"))]
        out[loader] = (int(m.group("regs")), int(m.group("st")), int(m.group("ld")))
    return out


def _parse_mtp(
    log: str, block_m: int, range_policy: int = _RANGE_FULL
) -> dict[str, tuple[int, int, int]]:
    "Parse per-loader ptxas counts for the MTP entry at block_m and range_policy."
    rp = "RangePolicy_SWA" if range_policy != _RANGE_FULL else "RangePolicy_FullAttention"
    pat = rp + r"\S*MTPILi" + str(block_m) + r"E(?:Li\d+E)?E)"
    return _parse_entries(log, r"tq_decode_unified_splitk_mtp_kernel(?=\S*" + pat)


def _parse_named_entries(log: str, symbol: str) -> dict[str, tuple[int, int, int]]:
    "Parse ptxas counts for entries containing the specified symbol."
    pat = re.compile(
        r"Function properties for (?P<sym>\S*" + re.escape(symbol) + r"\S*)\s*\n"
        r"\s*\d+ bytes stack frame, (?P<st>\d+) bytes spill stores, "
        r"(?P<ld>\d+) bytes spill loads\s*\n"
        r"ptxas info\s*:\s*Used (?P<regs>\d+) registers"
    )
    return {
        m.group("sym"): (int(m.group("regs")), int(m.group("st")), int(m.group("ld")))
        for m in pat.finditer(log)
    }


def _parse_single_token(log: str) -> dict[str, tuple[int, int, int]]:
    "Parse per-loader ptxas counts for the single-token decode kernel."
    return _parse_entries(log, r"tq_decode_unified_splitk_kernel")


def _run_ptxas_source(
    cu_path: str, defines: dict[str, int | str], arch: int, numeric_flags: list[str]
) -> str:
    "Compile a CUDA source to a cubin and return the ptxas log."
    cu_path = cu_path or _UNIFIED_SPLITK_CU
    cmd = [
        _nvcc(),
        "--cubin",
        "-O3",
        *numeric_flags,
        *NVCC_DIAGNOSTIC_FLAGS,
        # The units include torch's headers, so they take torch's standard.
        TORCH_CUDA_CXX_FLAG,
        "-gencode",
        f"arch=compute_{arch},code=sm_{arch}",
        # The launcher's build carries the arch's SMEM tier; a probe without it
        # would measure the 99 KB shape on every other arch.
        *smem_optin_cflags([str(arch)]),
        "-Xptxas",
        "-v",
    ]
    for inc in _torch_includes():
        cmd += ["-I", inc]
    cmd += ["-I", os.path.dirname(cu_path)]
    cmd += [f"-D{k}={v if isinstance(v, str) else int(v)}" for k, v in defines.items()]
    with tempfile.TemporaryDirectory(prefix="tkv_spillgate_") as td:
        out = os.path.join(td, "probe.cubin")
        proc = subprocess.run(cmd + [cu_path, "-o", out], capture_output=True, text=True)
    log = proc.stderr + proc.stdout
    if proc.returncode != 0:
        raise RuntimeError(
            f"spill-gate nvcc failed (arch=sm_{arch}, cu={os.path.basename(cu_path)}, "
            f"defines={defines}): {log[-800:]}"
        )
    return log


def _run_ptxas(defines: dict[str, int], arch: int, cu_path: str | None = None) -> str:
    "Compile a tkv CUDA source using default code-generation flags."
    return _run_ptxas_source(cu_path or _UNIFIED_SPLITK_CU, defines, arch, ["--use_fast_math"])


# (arch, gqa, vec, k_bw, v_bw, block_m, tile_tokens, reduce_nwarps, range,
#  emit_lse, fuse_q_rot) -> {loader: SpillProfile}
_CACHE: dict[tuple, dict[str, SpillProfile]] = {}


def probe_mtp_loaders(
    *,
    arch: int,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    block_m: int,
    tile_tokens: int,
    row_tile: int | None = None,
    reduce_nwarps: int = 1,
    range_policy: int = _RANGE_FULL,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    mtp_min_blocks_per_sm: int | None = None,
    mtp_target_blocks: int | None = None,
    smem_half: int | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
) -> dict[str, SpillProfile]:
    "Compile the MTP kernel and return per-loader ptxas profiles."
    _mb, _tb = mtp_occupancy_axes()
    if mtp_min_blocks_per_sm is None:
        mtp_min_blocks_per_sm = _mb
    if mtp_target_blocks is None:
        mtp_target_blocks = _tb
    if smem_half is None:
        smem_half = mtp_smem_half()
    mtp_row_tile = int(block_m) if row_tile is None else int(row_tile)
    wide = verify_mma_wide_on(vec_size, gqa_ratio, loader_kind="codec", emit_aging_scores=False)
    if wide:
        # As dispatch builds the wide verify: no occupancy hint, and rows
        # tiled over CTAs (tq_splitk_batch_mtp_decode).
        mtp_min_blocks_per_sm = 0
        if row_tile is None:
            mtp_row_tile = wide_verify_row_tile(block_m, gqa_ratio, tile_tokens)
    key = (
        arch,
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        block_m,
        tile_tokens,
        mtp_row_tile,
        reduce_nwarps,
        range_policy,
        emit_lse,
        fuse_q_rot,
        fuse_oscar_q,
        fuse_oscar_out,
        mtp_min_blocks_per_sm,
        mtp_target_blocks,
        smem_half,
        bool(vq_mode_k),
        bool(vq_mode_v),
        *((("softcap", float(softcap)),) if softcap else ()),
        *((("alibi",),) if alibi else ()),
        *((("relbias",) if relbias == 1 else ("relbias", "logits"),) if relbias else ()),
    )
    if key in _CACHE:
        return _CACHE[key]

    defines = {
        "TQ_GQA_RATIO": gqa_ratio,
        "TQ_VEC_SIZE": vec_size,
        "TQ_K_BIT_WIDTH": k_bit_width,
        "TQ_V_BIT_WIDTH": v_bit_width,
        "TQ_BLOCK_M": block_m,
        "TQ_EMIT_AGING_SCORES": 0,
        "TQ_EMIT_LSE": int(bool(emit_lse)),
        "TQ_FUSE_Q_ROT": int(bool(fuse_q_rot)),
        "TQ_FUSE_OSCAR_Q": int(bool(fuse_oscar_q)),
        "TQ_FUSE_OSCAR_OUT": int(bool(fuse_oscar_out)),
        "TQ_DECODE_MIN_BLOCKS_PER_SM": 0,
        "TQ_MTP_MIN_BLOCKS_PER_SM": int(mtp_min_blocks_per_sm),
        "TQ_MTP_TARGET_BLOCKS": int(mtp_target_blocks),
        "TQ_SMEM_HALF": int(smem_half),
        "TQ_RANGE_POLICY": int(range_policy),
        "TQ_TILE_TOKENS": tile_tokens,
        "TQ_REDUCE_NWARPS": reduce_nwarps,
        "TQ_MTP_ROW_TILE": 0 if mtp_row_tile == int(block_m) else mtp_row_tile,
        # As _compile_unified_splitk_mtp spells the wide tensor-core verify.
        **({"TQ_DECODE_MMA": 1, **mma_precision_defines(wide=True)} if wide else {}),
        "VQ_MODE_K": int(bool(vq_mode_k)),
        "VQ_MODE_V": int(bool(vq_mode_v)),
        **score_mod_defines(float(softcap), bool(alibi), int(relbias)),
    }
    log = _run_ptxas(defines, arch)
    parsed = _parse_mtp(log, block_m, range_policy=range_policy)
    if not parsed:
        raise RuntimeError(
            f"spill-gate: no ptxas MTP line for block_m={block_m} "
            f"(arch=sm_{arch}); ptxas tail:\n{log[-800:]}"
        )
    profs = {
        loader: SpillProfile(
            block_m=block_m,
            tile_tokens=tile_tokens,
            regs=regs,
            spill_store_bytes=st,
            spill_load_bytes=ld,
            threads_per_cta=32 * gqa_ratio,
            loader=loader,
        )
        for loader, (regs, st, ld) in parsed.items()
    }
    _CACHE[key] = profs
    return profs


def probe_mtp(**kwargs) -> SpillProfile:
    "Return a conservative envelope over MTP loader profiles."
    return worst_case(probe_mtp_loaders(**kwargs))


def probe_single_token_loaders(
    *,
    arch: int,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    tile_tokens: int,
    range_policy: int = _RANGE_FULL,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    decode_min_blocks_per_sm: int | None = None,
    hpw: int = 1,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
) -> dict[str, SpillProfile]:
    "Return per-loader ptxas profiles for the single-token decode kernel."
    smem_half, reduce_nchunk, prefetch = resolve_decode_variant_flags(vec_size)
    if decode_min_blocks_per_sm is None:
        decode_min_blocks_per_sm = default_decode_min_blocks_per_sm(vec_size)
    hpw = resolve_decode_hpw(
        hpw, gqa_ratio, tile_tokens=tile_tokens, use_nsmem=False,
        emit_aging_scores=False, loader_kind="codec", vec_size=vec_size,
        k_bit_width=k_bit_width, v_bit_width=v_bit_width, smem_half=smem_half,
        fuse_q_rot=fuse_q_rot,
    )  # fmt: skip
    key = (
        "single",
        arch,
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        tile_tokens,
        range_policy,
        emit_lse,
        fuse_q_rot,
        fuse_oscar_q,
        fuse_oscar_out,
        int(decode_min_blocks_per_sm),
        smem_half,
        reduce_nchunk,
        prefetch,
        hpw,
        *((("softcap", float(softcap)),) if softcap else ()),
        *((("alibi",),) if alibi else ()),
        *((("relbias",) if relbias == 1 else ("relbias", "logits"),) if relbias else ()),
    )
    if key in _CACHE:
        return _CACHE[key]

    defines = {
        "TQ_GQA_RATIO": gqa_ratio,
        "TQ_VEC_SIZE": vec_size,
        "TQ_K_BIT_WIDTH": k_bit_width,
        "TQ_V_BIT_WIDTH": v_bit_width,
        "TQ_BLOCK_M": 1,
        # As _compile_unified_splitk spells the tensor-core body.
        "TQ_DECODE_HPW": 1 if hpw == DECODE_HPW_MMA else hpw,
        **(
            {"TQ_DECODE_MMA": 1, **mma_precision_defines(wide=int(vec_size) >= _WIDE_MMA_VEC)}
            if hpw == DECODE_HPW_MMA
            else {}
        ),
        "TQ_EMIT_AGING_SCORES": 0,
        "TQ_EMIT_LSE": int(bool(emit_lse)),
        "TQ_FUSE_Q_ROT": int(bool(fuse_q_rot)),
        "TQ_FUSE_OSCAR_Q": int(bool(fuse_oscar_q)),
        "TQ_FUSE_OSCAR_OUT": int(bool(fuse_oscar_out)),
        "TQ_DECODE_MIN_BLOCKS_PER_SM": int(decode_min_blocks_per_sm),
        "TQ_RANGE_POLICY": int(range_policy),
        "TQ_TILE_TOKENS": tile_tokens,
        "TQ_SMEM_HALF": int(smem_half),
        "TQ_REDUCE_NCHUNK": int(reduce_nchunk),
        "TQ_PREFETCH": int(prefetch),
        **score_mod_defines(float(softcap), bool(alibi), int(relbias)),
    }
    log = _run_ptxas(defines, arch)
    parsed = _parse_single_token(log)
    if not parsed:
        raise RuntimeError(
            f"spill-gate: no ptxas single-token line (arch=sm_{arch}); ptxas tail:\n{log[-800:]}"
        )
    profs = {
        loader: SpillProfile(
            block_m=1,
            tile_tokens=tile_tokens,
            regs=regs,
            spill_store_bytes=st,
            spill_load_bytes=ld,
            threads_per_cta=(
                decode_cta_threads(gqa_ratio, hpw, tile_tokens, vec_size)
                if hpw == DECODE_HPW_MMA
                else 32 * gqa_ratio // (hpw if loader == "TkvDecodeLoader" else 1)
            ),
            loader=loader,
        )
        for loader, (regs, st, ld) in parsed.items()
    }
    _CACHE[key] = profs
    return profs


def probe_single_token(**kwargs) -> SpillProfile:
    "Return a conservative envelope over single-token loader profiles."
    return worst_case(probe_single_token_loaders(**kwargs))


#: Loader the MLA entry instantiates. The GQA define set compiles at
#: ``TQ_VEC_SIZE_R == 0``, which drops the MLA wrapper from the
#: translation unit entirely, so :func:`probe_single_token_loaders` can
#: never report this arm — it needs its own probe.
MLA_DECODE_LOADERS = ("MlaDecodeLoader",)


def probe_mla_single_token_loaders(
    *,
    arch: int,
    gqa_ratio: int,
    vec_size: int,
    rope_head_dim: int,
    k_bit_width: int,
    tile_tokens: int,
    range_policy: int = _RANGE_FULL,
    emit_lse: bool = False,
) -> dict[str, SpillProfile]:
    "Return per-loader ptxas profiles for the MLA single-token decode kernel."
    from tkv.kernels.turbo_attn_decode_mla import _mla_defines  # noqa: PLC0415

    key = (
        "mla",
        arch,
        gqa_ratio,
        vec_size,
        int(rope_head_dim),
        k_bit_width,
        tile_tokens,
        range_policy,
        bool(emit_lse),
    )
    if key in _CACHE:
        return _CACHE[key]

    defines = _mla_defines(
        gqa_ratio=gqa_ratio,
        vec_size=vec_size,
        rope_head_dim=rope_head_dim,
        k_bit_width=k_bit_width,
        tile_tokens=tile_tokens,
        block_m=1,
        range_policy=range_policy,
        emit_lse=emit_lse,
    )
    log = _run_ptxas(defines, arch)
    parsed = _parse_single_token(log)
    if not parsed:
        raise RuntimeError(
            f"spill-gate: no ptxas MLA single-token line (arch=sm_{arch}); "
            f"ptxas tail:\n{log[-800:]}"
        )
    profs = {
        loader: SpillProfile(
            block_m=1,
            tile_tokens=tile_tokens,
            regs=regs,
            spill_store_bytes=st,
            spill_load_bytes=ld,
            threads_per_cta=32 * gqa_ratio,
            loader=loader,
        )
        for loader, (regs, st, ld) in parsed.items()
    }
    _CACHE[key] = profs
    return profs


#: Loader the latent-MQA entry instantiates — bypass over a shared latent.
#: It compiles at
#: ``TQ_VEC_SIZE_R == 0`` like the GQA arms, but behind ``TQ_COMPILE_LATENT_MQA``,
#: which the GQA define set leaves off — so
#: :func:`probe_single_token_loaders` can never report this arm either.
LATENT_MQA_DECODE_LOADERS = ("BypassLatentMqaDecodeLoader",)


def probe_latent_mqa_single_token_loaders(
    *,
    arch: int,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    range_policy: int = _RANGE_FULL,
    emit_lse: bool = False,
) -> dict[str, SpillProfile]:
    "Return per-loader ptxas profiles for the latent-MQA single-token decode kernel."
    from tkv.kernels.turbo_attn_decode_latent_mqa import _latent_mqa_defines  # noqa: PLC0415

    key = ("latent_mqa", arch, gqa_ratio, vec_size, tile_tokens, range_policy, bool(emit_lse))
    if key in _CACHE:
        return _CACHE[key]

    defines = _latent_mqa_defines(
        gqa_ratio=gqa_ratio,
        vec_size=vec_size,
        tile_tokens=tile_tokens,
        range_policy=range_policy,
        emit_lse=emit_lse,
    )
    log = _run_ptxas(defines, arch)
    parsed = _parse_single_token(log)
    if not parsed:
        raise RuntimeError(
            f"spill-gate: no ptxas latent-MQA single-token line (arch=sm_{arch}); "
            f"ptxas tail:\n{log[-800:]}"
        )
    profs = {
        loader: SpillProfile(
            block_m=1,
            tile_tokens=tile_tokens,
            regs=regs,
            spill_store_bytes=st,
            spill_load_bytes=ld,
            threads_per_cta=32 * gqa_ratio,
            loader=loader,
        )
        for loader, (regs, st, ld) in parsed.items()
    }
    _CACHE[key] = profs
    return profs


def max_spillfree_block_m(
    *,
    arch: int,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    tile_tokens: int,
    min_ctas_per_sm: int = 1,
    hard_max: int = 64,
    **probe_kwargs,
) -> int:
    "Return the largest block_m whose MTP geometry passes the spill and occupancy gate."
    best = 0
    for m in range(2, hard_max + 1):
        prof = probe_mtp(
            arch=arch,
            gqa_ratio=gqa_ratio,
            vec_size=vec_size,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            block_m=m,
            tile_tokens=tile_tokens,
            **probe_kwargs,
        )
        if prof.passes(min_ctas_per_sm=min_ctas_per_sm):
            best = m
    return best


def spillfree_tile_tokens(
    *,
    arch: int,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    block_m: int,
    candidates: tuple[int, ...] = (4, 6, 8, 12, 16),
    min_ctas_per_sm: int = 1,
    **probe_kwargs,
) -> list[int]:
    "Return candidate tile sizes that pass the gate at this block_m."
    ok = []
    for tt in candidates:
        prof = probe_mtp(
            arch=arch,
            gqa_ratio=gqa_ratio,
            vec_size=vec_size,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            block_m=block_m,
            tile_tokens=tt,
            **probe_kwargs,
        )
        if prof.passes(min_ctas_per_sm=min_ctas_per_sm):
            ok.append(tt)
    return ok


if __name__ == "__main__":  # quick self-test / ad-hoc probe
    import argparse

    ap = argparse.ArgumentParser(description="Probe a tkv kernel's register/spill via ptxas.")
    ap.add_argument("--kernel", choices=("mtp", "sparse-topk"), default="mtp")
    ap.add_argument("--arch", type=int, nargs="+", default=[89])
    ap.add_argument("--threads", type=int, default=256)
    ap.add_argument("--gqa", type=int, default=6)
    ap.add_argument("--vec", type=int, default=8)
    ap.add_argument("--kbits", type=int, default=4)
    ap.add_argument("--vbits", type=int, default=4)
    ap.add_argument("--block-m", type=int, nargs="+", default=[2, 4, 8, 9, 10, 12, 16])
    ap.add_argument("--tile-tokens", type=int, default=6)
    args = ap.parse_args()

    def _row(tag: str, name: str, p: SpillProfile, floor: int) -> str:
        verdict = (
            "PASS" if p.passes(min_ctas_per_sm=floor) else ("SPILL" if p.spills else "low-occ")
        )
        return (
            f"{tag:>7} {name:>22} {p.regs:>5} {p.spill_store_bytes:>8} "
            f"{p.spill_load_bytes:>8} {p.smem_bytes:>6} {p.threads_per_cta:>4} "
            f"{p.ctas_per_sm:>6}  {verdict}"
        )

    header = (
        f"{'geom':>7} {'entry':>22} {'regs':>5} {'spill_st':>8} "
        f"{'spill_ld':>8} {'smem':>6} {'thr':>4} {'CTA/SM':>6}  gate"
    )
    if args.kernel == "sparse-topk":
        from tkv.kernels._spill_gate_kernels import probe_sparse_topk_entries  # noqa: PLC0415

        for arch in args.arch:
            print(f"# sm_{arch}")
            print(header)
            profs = probe_sparse_topk_entries(arch=arch, threads=args.threads)
            for name, p in sorted(profs.items()):
                # Shared memory holds the fused score-select to two CTAs/SM.
                floor = 2 if name == "tq_sparse_index_score_kernel" else 4
                print(_row(f"t{args.threads}", name, p, floor))
        raise SystemExit(0)

    for arch in args.arch:
        print(f"# sm_{arch}")
        print(header)
        for m in args.block_m:
            profs = probe_mtp_loaders(
                arch=arch,
                gqa_ratio=args.gqa,
                vec_size=args.vec,
                k_bit_width=args.kbits,
                v_bit_width=args.vbits,
                block_m=m,
                tile_tokens=args.tile_tokens,
            )
            for loader, p in sorted(profs.items()):
                print(_row(f"m{m}", loader, p, 1))


# The probes of the non-decode kernels (the sparse-indexer selection and the
# trained-quant fused kernels) live in _spill_gate_kernels, which builds on
# this module's compile and parse helpers; their names stay importable here.
_KERNEL_PROBE_NAMES = frozenset(
    {
        "SPARSE_TOPK_ENTRIES",
        "TRAINED_QUANT_FUSED_ENTRIES",
        "probe_sparse_topk_entries",
        "probe_pooled_compress_store",
        "probe_rope_hadamard_fp4",
    }
)


def __getattr__(name: str):
    if name in _KERNEL_PROBE_NAMES:
        from tkv.kernels import _spill_gate_kernels  # noqa: PLC0415

        return getattr(_spill_gate_kernels, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
