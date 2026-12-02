# SPDX-License-Identifier: Apache-2.0
"CPU-side tests for dummy K/V descriptors and loader-hook safety."

from __future__ import annotations

import ast
import pathlib

import torch

from tkv.kernels.cuda.prefill.dummy_kv import dummy_kv_like

#: The gmem-partition parameters a load hook is handed and must not read.
_GMEM_PARAMS = ("tKgK", "tVgV")

#: Every module holding ``load_K``/``load_V`` the dispatcher can compile.
_LOADER_MODULES = (
    "turbo_attn_cute_load_codec.py",
    "turbo_attn_cute_load_bypass.py",
    "turbo_attn_cute_load_hybrid.py",
)

_PREFILL_DIR = pathlib.Path(__file__).resolve().parent.parent


def _load_hooks():
    "Yield load hooks from loader-module source as AST nodes."
    for name in _LOADER_MODULES:
        path = _PREFILL_DIR / name
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and member.name in (
                    "load_K",
                    "load_V",
                ):
                    yield f"{path.stem}.{node.name}.{member.name}", member


def test_at_least_one_hook_per_loader_family_is_checked():
    "Ensure each loader family contributes hooks to the checks."
    names = [name for name, _fn in _load_hooks()]
    assert len(names) >= 6, names
    # One module going missing (a rename, a move) must not thin the set
    # silently either.
    for module in _LOADER_MODULES:
        assert any(n.startswith(pathlib.Path(module).stem + ".") for n in names), (
            f"{module} contributed no load hook: {names}"
        )


def test_no_load_hook_reads_its_gmem_partition():
    for name, fn in _load_hooks():
        params = {arg.arg for arg in fn.args.args} | {arg.arg for arg in fn.args.kwonlyargs}
        for gmem in _GMEM_PARAMS:
            if gmem not in params:
                continue
            # The parameter is declared; the body must never name it.
            body_uses = sum(
                1
                for stmt in fn.body
                for node in ast.walk(stmt)
                if isinstance(node, ast.Name) and node.id == gmem
            )
            assert body_uses == 0, (
                f"{name} references {gmem}. The dispatcher passes an "
                f"UNBACKED layout descriptor for mK/mV (see dummy_kv_like); "
                f"reading it is an illegal access. Give the kernel a real K/V "
                f"tensor before consuming this argument."
            )


def test_descriptor_matches_a_really_backed_tensor():
    "Verify descriptor shape, stride, dtype, and contiguity match a backed tensor."
    donor = torch.empty(64, dtype=torch.bfloat16)
    for shape in ((4096 + 128, 4, 128), (2, 1024, 8, 64), (1, 1, 1, 128)):
        dummy = dummy_kv_like(donor, shape)
        real = torch.empty(shape, dtype=torch.bfloat16)
        assert tuple(dummy.shape) == shape
        assert dummy.stride() == real.stride()
        assert dummy.dtype == donor.dtype
        assert dummy.is_contiguous()
        assert dummy.requires_grad is False


def test_descriptor_does_not_resize_the_donor():
    "Verify creating a descriptor does not resize the donor's storage."
    for shape in ((1 << 10, 4, 128), (1 << 20, 4, 128)):
        donor = torch.empty(64, dtype=torch.bfloat16)
        before = donor.untyped_storage().nbytes()
        dummy_kv_like(donor, shape)
        after = donor.untyped_storage().nbytes()
        assert after == before, (
            f"building the {shape} descriptor grew the donor's storage "
            f"{before} B -> {after} B; the caller's tensor is not scratch"
        )


def test_the_descriptor_owns_no_memory():
    "Verify descriptor storage is non-resizable and does not enlarge the donor."
    donor = torch.empty(64, dtype=torch.bfloat16)
    for shape in ((1 << 10, 4, 128), (1 << 20, 4, 128)):
        storage = dummy_kv_like(donor, shape).untyped_storage()
        assert not storage.resizable(), f"the {shape} descriptor's storage can be grown"
    assert donor.untyped_storage().nbytes() == 64 * donor.element_size()


def test_the_descriptor_holds_no_reference_to_the_donor():
    "Verify the descriptor does not keep its donor alive."
    import gc
    import weakref

    donor = torch.empty(64, dtype=torch.float16)
    ref = weakref.ref(donor)
    dummy_kv_like(donor, (512, 2, 64))
    del donor
    gc.collect()
    assert ref() is None, "the memoized descriptor keeps its first donor alive"
