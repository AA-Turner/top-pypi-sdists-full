"Compute paged TQ KV-cache metadata from sequence lengths and block tables."

import functools
import os

import torch

# ── CUDA implementation (preferred) ────────────────────────────────────

#: The kernels' translation unit, built device-only and served through the
#: auxiliary launch pipeline (tkv/kernels/_devmod.py, ``aux_host``).
_CU_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cuda_page_metadata.cu")

#: The module's name; the device-only build is ``<name>_dev``.
_NAME = "tq_page_metadata_v5"

_CPP_SRC = r"""
#include "_tkv_aux_host.h"
void tkv_page_meta_inproc(const void** k);
namespace {
const tkv_aux::PageMetaKernels& _pm_stubs() {
    static const tkv_aux::PageMetaKernels* v = [] {
        auto* k = new tkv_aux::PageMetaKernels;
        tkv_page_meta_inproc(k->k);
        k->stubs = true;
        k->file = "tq_page_metadata (in process)";
        return k;
    }();
    return *v;
}
}  // namespace
void compute_decode_plan(
    torch::Tensor indptr, torch::Tensor lpl, torch::Tensor plan,
    int batch_size, int page_size, int num_splits) {
    tkv_aux::compute_decode_plan(_pm_stubs(), indptr, lpl, plan, batch_size, page_size, num_splits);
}
void compute_page_metadata(
    torch::Tensor seq_lens, torch::Tensor block_table, torch::Tensor indptr,
    torch::Tensor indices, torch::Tensor lpl, int batch_size, int page_size,
    c10::optional<torch::Tensor> plan_opt, int num_splits) {
    tkv_aux::compute_page_metadata(_pm_stubs(), seq_lens, block_table, indptr, indices, lpl,
                                   batch_size, page_size, plan_opt, num_splits);
}
"""
_FUNCTIONS = ["compute_page_metadata", "compute_decode_plan"]


def _device_fatbin() -> str:
    """Return the fatbin path for the device-only module."""
    from tkv.kernels import _devmod
    from tkv.kernels._jit_common import BINDING_CFLAGS, NVCC_DIAGNOSTIC_FLAGS, gencode_flags

    # The extension's flags (no fast math).
    return _devmod.compile_device_unit(
        f"{_NAME}_dev",
        cu_path=_CU_PATH,
        cflags=["-O3", *NVCC_DIAGNOSTIC_FLAGS, *gencode_flags(), "-std=c++17", *BINDING_CFLAGS],
        kernel_label="page-metadata kernel",
        params_repr="(no variant axes)",
    )


@functools.cache
def _in_process_module():

    from tkv.kernels._jit_baton import install_bounded_jit_baton
    from tkv.kernels._jit_common import (
        BINDING_CFLAGS,
        NVCC_DIAGNOSTIC_FLAGS,
        build_lock,
        commit_build,
        gencode_flags,
        load_extension,
        plan_build,
        require_jit_or_precompiled,
    )

    with open(_CU_PATH, encoding="utf-8") as fh:
        source = fh.read()
    src_dirs = [os.path.dirname(_CU_PATH)]
    _cflags = ["-O3", *NVCC_DIAGNOSTIC_FLAGS, *gencode_flags(), *BINDING_CFLAGS]
    _sources = {"cuda.cu": source, "main.cpp": _CPP_SRC, "functions": repr(_FUNCTIONS)}
    _dir, includes = plan_build(_NAME, src_dirs=src_dirs, sources=_sources, cflags=_cflags)
    require_jit_or_precompiled(_NAME, "page-metadata kernel", "(no variant axes)", directory=_dir)
    install_bounded_jit_baton()
    with build_lock(_dir):
        module = load_extension(
            name=_NAME,
            cpp_sources=[_CPP_SRC],
            cuda_sources=[source],
            functions=_FUNCTIONS,
            extra_include_paths=includes,
            extra_cuda_cflags=_cflags,
            build_directory=_dir,
            verbose=False,
        )
        commit_build(_NAME, _dir, includes, src_dirs=src_dirs, sources=_sources, cflags=_cflags)
    from tkv.kernels._jit_recipe import record_call

    record_call(f"{__name__}:_in_process_module")
    return module


@functools.cache
def _get_cuda_module():
    "Return the page-metadata module bound to the auxiliary launch pipeline."
    path = _device_fatbin()
    from tkv.kernels._jit_recipe import record_call

    record_call(f"{__name__}:_get_cuda_module")
    from tkv.kernels import _devmod

    if not os.path.isfile(path):
        # A planned build compiled nothing here (a bake plan, another shard's
        # module): nothing to bind, but the pipeline a boot will load it with
        # is planned too.
        import types

        _devmod.aux_host()
        return types.SimpleNamespace()
    return _devmod.aux_variant("page_metadata", path)


#: Paged-KV CSR computes so far in this process. A decode plan is a function
#: of the CSR it was built from (tkv.runtime.decode_plan), so a new compute
#: retires every plan built before it, whoever ran it and whichever metadata
#: struct it filled.
_CSR_GENERATION = 0


def csr_generation() -> int:
    """How many paged-KV CSR computes this process has issued."""
    return _CSR_GENERATION


def build_decode_plan_cuda(
    indptr: torch.Tensor, lpl: torch.Tensor, batch_size: int, page_size: int, num_splits: int
) -> torch.Tensor:
    "Build a decode work list for the current CSR."
    rows = int(batch_size) * (int(num_splits) + 1) + 17 * int(batch_size)
    plan = torch.empty((rows, 4), dtype=torch.int32, device=indptr.device)
    compute_decode_plan_cuda(indptr, lpl, plan, batch_size, page_size, num_splits)
    return plan


def compute_decode_plan_cuda(
    indptr: torch.Tensor,
    lpl: torch.Tensor,
    plan: torch.Tensor,
    batch_size: int,
    page_size: int,
    num_splits: int,
) -> None:
    "Write a decode work list into `plan` for the current CSR."
    _get_cuda_module().compute_decode_plan(
        indptr, lpl, plan, int(batch_size), int(page_size), int(num_splits)
    )


def compute_page_metadata_cuda(
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    indptr: torch.Tensor,
    indices: torch.Tensor,
    lpl: torch.Tensor,
    batch_size: int,
    page_size: int,
    plan: torch.Tensor | None = None,
    plan_splits: int = 0,
):
    "Compute page metadata and optionally a decode work list from sequence lengths and block tables."
    global _CSR_GENERATION
    mod = _get_cuda_module()
    mod.compute_page_metadata(
        seq_lens, block_table, indptr, indices, lpl, batch_size, page_size, plan, int(plan_splits)
    )
    _CSR_GENERATION += 1


# ── Triton implementation (portable fallback) ──────────────────────────
#: Sequences per step of the Triton header's scan.
_TRITON_HEADER_BLOCK = 1024
#: Block-table columns per step of the Triton copy.
_TRITON_COPY_TILE = 128


try:
    import triton
    import triton.language as tl

    _triton_available = True
except ImportError:
    _triton_available = False

if _triton_available:

    @triton.jit
    def _page_metadata_header_kernel(
        seq_lens_ptr,
        indptr_ptr,
        lpl_ptr,
        num_seqs,
        BS: tl.constexpr,
        BLOCK: tl.constexpr,
    ):
        # One program walks the batch BLOCK sequences at a time, carrying the
        # page count across blocks: a runtime loop, so the kernel's size does
        # not grow with the batch.
        tl.store(indptr_ptr, tl.cast(0, tl.int32))
        carry = tl.cast(0, tl.int32)
        for start in range(0, num_seqs, BLOCK):
            offs = start + tl.arange(0, BLOCK)
            live = offs < num_seqs
            sl = tl.load(seq_lens_ptr + offs, mask=live, other=0).to(tl.int32)
            nb = (sl + BS - 1) // BS
            tl.store(indptr_ptr + offs + 1, tl.cumsum(nb, axis=0) + carry, mask=live)
            rem = sl % BS
            tl.store(lpl_ptr + offs, tl.where(rem == 0, tl.where(sl > 0, BS, 0), rem), mask=live)
            carry += tl.sum(nb, axis=0)

    @triton.jit
    def _page_metadata_copy_kernel(
        seq_lens_ptr,
        block_table_ptr,
        indptr_ptr,
        indices_ptr,
        bt_row_stride,
        BS: tl.constexpr,
        TILE: tl.constexpr,
    ):
        # One program per sequence copies its block-table row into indices
        # at the offset the header launch wrote.
        i = tl.program_id(0)
        sl = tl.load(seq_lens_ptr + i).to(tl.int32)
        nb = (sl + BS - 1) // BS
        dst = tl.load(indptr_ptr + i)
        row = block_table_ptr + i.to(tl.int64) * bt_row_stride
        for j0 in range(0, nb, TILE):
            offs = j0 + tl.arange(0, TILE)
            live = offs < nb
            tl.store(indices_ptr + dst + offs, tl.load(row + offs, mask=live), mask=live)


def compute_page_metadata_triton(
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    block_size: int,
    indptr: torch.Tensor,
    indices: torch.Tensor,
    lpl: torch.Tensor,
):
    "Compute page metadata using Triton."
    if not _triton_available:
        raise RuntimeError("Triton not available")
    num_seqs = seq_lens.shape[0]
    # Same layout contract as the CUDA path: row-strided views are
    # honoured, columns must be dense, 1-D tensors must be dense.
    if block_table.dim() != 2 or block_table.stride(1) != 1:
        raise ValueError(
            "compute_page_metadata_triton: block_table must be 2-D with dense "
            f"columns; got dim={block_table.dim()} stride={tuple(block_table.stride())}"
        )
    if not (
        seq_lens.is_contiguous()
        and indptr.is_contiguous()
        and indices.is_contiguous()
        and lpl.is_contiguous()
    ):
        raise ValueError(
            "compute_page_metadata_triton: seq_lens/indptr/indices/lpl must be contiguous"
        )
    global _CSR_GENERATION
    _CSR_GENERATION += 1
    _page_metadata_header_kernel[(1,)](
        seq_lens, indptr, lpl, num_seqs, BS=block_size, BLOCK=_TRITON_HEADER_BLOCK
    )
    if num_seqs > 0:
        _page_metadata_copy_kernel[(num_seqs,)](
            seq_lens,
            block_table,
            indptr,
            indices,
            block_table.stride(0),
            BS=block_size,
            TILE=_TRITON_COPY_TILE,
        )


def prepare_mla_decode_pages(
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    page_size: int,
    *,
    out: tuple[torch.Tensor, torch.Tensor, torch.Tensor] | None = None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Fill (indices, indptr, last_page_len) for one batch of shared-KV layers.

    A graph owner can retain the returned tensors and record the same fill
    with `out` inside capture. Every replay then reads the live scheduler rows.
    """
    if (
        seq_lens.ndim != 1
        or block_table.ndim != 2
        or block_table.shape[0] < seq_lens.numel()
        or block_table.device != seq_lens.device
        or page_size <= 0
    ):
        raise ValueError(
            "MLA decode needs one block-table row per sequence on the same device and a positive page size"
        )
    n = seq_lens.shape[0]
    if out is None:

        def scratch(count: int) -> torch.Tensor:
            return torch.empty(count, dtype=torch.int32, device=block_table.device)

        out = (scratch(block_table.numel()), scratch(n + 1), scratch(n))
    indices, indptr, lpl = out
    if (
        indices.numel() < block_table.numel()
        or indptr.numel() < n + 1
        or lpl.numel() < n
        or any(t.device != block_table.device for t in out)
    ):
        raise ValueError("MLA page metadata buffers must fit this batch and share its device")
    compute_page_metadata_cuda(
        seq_lens.to(torch.int32).contiguous(),
        block_table.to(torch.int32),
        indptr,
        indices,
        lpl,
        n,
        page_size,
    )
    return out
