"Profiles spill usage for sparse-indexer and trained-quant kernels."

from __future__ import annotations

import re

from tkv.kernels._spill_gate import (
    _CACHE,
    SpillProfile,
    _parse_named_entries,
    _run_ptxas,
    _run_ptxas_source,
)

#: Entries the sparse-indexer selection translation unit emits. They are plain
#: ``__global__`` kernels, not ``Loader`` instantiations, so the loader-keyed
#: parsers above can never report them — the key here is the kernel name.
SPARSE_TOPK_ENTRIES = (
    "tq_sparse_topk_kernel",
    "tq_sparse_index_plan_kernel",
    "tq_sparse_index_score_kernel",
    "tq_sparse_index_score_ring_kernel",
    "tq_sparse_index_score_verify_kernel",
    "tq_sparse_index_select_verify_kernel",
    "tq_sparse_index_merge_verify_kernel",
    "tq_build_union_pages_kernel",
)


def _parse_plain_entries(log: str, entry_pat: str) -> dict[str, tuple[int, int, int, int]]:
    "Parse ptxas resource usage for matching plain kernel entries."
    pat = re.compile(
        r"Function properties for \S*?(?P<sym>" + entry_pat + r")\S*\s*\n"
        r"\s*\d+ bytes stack frame, (?P<st>\d+) bytes spill stores, "
        r"(?P<ld>\d+) bytes spill loads\s*\n"
        r"ptxas info\s*:\s*Used (?P<regs>\d+) registers"
        r"(?:[^\n]*?, (?P<smem>\d+) bytes smem)?"
    )
    out: dict[str, tuple[int, int, int, int]] = {}
    for m in pat.finditer(log):
        out[m.group("sym")] = (
            int(m.group("regs")),
            int(m.group("st")),
            int(m.group("ld")),
            int(m.group("smem") or 0),
        )
    return out


def probe_sparse_topk_entries(*, arch: int, threads: int) -> dict[str, SpillProfile]:
    "Profile ptxas resource usage for sparse-indexer selection kernels."
    from tkv.kernels.cuda_sparse_topk import _SPARSE_TOPK_CU, sparse_topk_defines  # noqa: PLC0415

    key = ("sparse_topk", arch, int(threads))
    if key in _CACHE:
        return _CACHE[key]

    log = _run_ptxas(sparse_topk_defines(threads=threads), arch, _SPARSE_TOPK_CU)
    parsed = {}
    for entry in SPARSE_TOPK_ENTRIES:
        parsed.update(_parse_plain_entries(log, entry))
    if not parsed:
        raise RuntimeError(
            f"spill-gate: no ptxas sparse top-k line (arch=sm_{arch}); ptxas tail:\n{log[-800:]}"
        )
    profs = {
        name: SpillProfile(
            block_m=1,
            tile_tokens=int(threads),
            regs=regs,
            spill_store_bytes=st,
            spill_load_bytes=ld,
            threads_per_cta=int(threads),
            loader=name,
            smem_bytes=smem,
        )
        for name, (regs, st, ld, smem) in parsed.items()
    }
    _CACHE[key] = profs
    return profs


#: The two trained-quant fused kernel entries. A probe that returns fewer entries than
#: it asked for is blind, not clean.
TRAINED_QUANT_FUSED_ENTRIES = {
    "compress_store": "fused_pooled_compress_store_kernel",
    "indexer_q": "fused_rope_hadamard_fp4_kernel",
}


def _trained_quant_fused_profiles(
    *, cu_path: str, symbol: str, defines: dict, arch: int, threads_per_cta: int, key: tuple
) -> dict[str, SpillProfile]:
    from tkv.kernels.cuda_trained_quant_fused import NVCC_NUMERIC_FLAGS  # noqa: PLC0415

    if key in _CACHE:
        return _CACHE[key]
    # -O3/-std come from _run_ptxas_source; only the numeric switches differ.
    numeric = [f for f in NVCC_NUMERIC_FLAGS if f != "-O3" and not f.startswith("-std=")]
    log = _run_ptxas_source(cu_path, defines, arch, numeric)
    parsed = _parse_named_entries(log, symbol)
    if not parsed:
        raise RuntimeError(
            f"spill-gate: no ptxas entry for {symbol} (arch=sm_{arch}, "
            f"defines={defines}); ptxas tail:\n{log[-800:]}"
        )
    profs = {
        sym: SpillProfile(
            block_m=0,
            tile_tokens=0,
            regs=regs,
            spill_store_bytes=st,
            spill_load_bytes=ld,
            threads_per_cta=threads_per_cta,
            loader=sym,
        )
        for sym, (regs, st, ld) in parsed.items()
    }
    _CACHE[key] = profs
    return profs


def probe_pooled_compress_store(
    *, arch: int, width: int, rope: int, group: int, span: int
) -> dict[str, SpillProfile]:
    "Profile ptxas resource usage for the fused pooled compress-store kernel."
    from tkv.kernels.cuda_trained_quant_fused import (  # noqa: PLC0415
        POOLED_COMPRESS_STORE_CU,
        pooled_compress_store_defines,
    )

    return _trained_quant_fused_profiles(
        cu_path=POOLED_COMPRESS_STORE_CU,
        symbol=TRAINED_QUANT_FUSED_ENTRIES["compress_store"],
        defines=pooled_compress_store_defines(width=width, rope=rope, group=group, span=span),
        arch=arch,
        threads_per_cta=width // 4,
        key=("pooled_compress_store", arch, width, rope, group, span),
    )


def probe_rope_hadamard_fp4(
    *, arch: int, head_dim: int, rope: int, fp4_group: int, bf16: bool
) -> dict[str, SpillProfile]:
    """ptxas profile of the fused indexer-query rotate + Hadamard + FP4 kernel."""
    from tkv.kernels.cuda_trained_quant_fused import (  # noqa: PLC0415
        ROPE_HADAMARD_FP4_CU,
        rope_hadamard_fp4_defines,
    )

    return _trained_quant_fused_profiles(
        cu_path=ROPE_HADAMARD_FP4_CU,
        symbol=TRAINED_QUANT_FUSED_ENTRIES["indexer_q"],
        defines=rope_hadamard_fp4_defines(
            head_dim=head_dim, rope=rope, fp4_group=fp4_group, bf16=bf16
        ),
        arch=arch,
        threads_per_cta=128,
        key=("rope_hadamard_fp4", arch, head_dim, rope, fp4_group, bool(bf16)),
    )
