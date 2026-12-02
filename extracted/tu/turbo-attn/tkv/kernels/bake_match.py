# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Check whether a baked kernel root serves the current kernel tree."

from __future__ import annotations

import glob
import os
import sys
import tempfile
import types

#: The bake's recipe record inside a baked root (docker/bake_store_kernels.sh).
RECIPES = "tkv-bake-recipes.jsonl"


def _planned_modules(recipes: str) -> list[str]:
    """The ``<generation>/<name>-<key>-<arch>`` entries THIS tree builds for the
    recorded recipes, planned with every compile stubbed."""
    import torch.utils.cpp_extension as cpp_extension

    from tkv.kernels import _jit_common as jc
    from tkv.kernels import jit_prebuild

    work = tempfile.mkdtemp(prefix="tkv-bake-match-")
    saved = {k: os.environ.get(k) for k in ("TORCH_EXTENSIONS_DIR", "TKV_BAKED_KERNEL_DIR")}
    os.environ["TORCH_EXTENSIONS_DIR"] = os.path.join(work, "ext")
    os.environ["TKV_BAKED_KERNEL_DIR"] = ""
    stubs = {
        (cpp_extension, "load_inline"): lambda *a, **k: types.SimpleNamespace(),
        (cpp_extension, "_import_module_from_library"): lambda *a, **k: types.SimpleNamespace(),
    }
    try:  # device-only modules, where this tree has them
        from tkv.kernels import _devmod

        stubs[(_devmod, "nvcc_fatbin")] = lambda *a, **k: None
    except ImportError:
        pass
    real = {key: getattr(*key) for key in stubs}
    try:
        for (mod, name), fn in stubs.items():
            setattr(mod, name, fn)
        jc.PLANNED_BUILDS.clear()
        jit_prebuild.replay([recipes], rebase=True)
        return sorted(jc.PLANNED_BUILDS)
    finally:
        for (mod, name), fn in real.items():
            setattr(mod, name, fn)
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def coverage_holes(root: str) -> list[str] | None:
    """The planned modules the root lacks; ``None`` when it carries no record."""
    recipes = os.path.join(root, RECIPES)
    if not os.path.isfile(recipes):
        return None
    holes = []
    for entry in _planned_modules(recipes):
        gen, base = entry.split("/", 1)
        stem = base.rsplit("-", 1)[0]  # <name>-<key>, any arch tag
        if not glob.glob(os.path.join(root, "_tkv_gen", gen, stem + "-*")):
            holes.append(entry)
    return holes


def bake_serves_this_tree(root: str | None = None) -> tuple[int, str]:
    "Return status and reason: 0 if the root serves this tree, 1 if it does not, or 2 if no baked root exists."
    from tkv.config import tkv_flags
    from tkv.kernels import _jit_common as jc
    from tkv.kernels._jit_publish import _baked_generations

    root = root if root is not None else tkv_flags().baked_kernel_dir
    gen_root = os.path.join(root, "_tkv_gen") if root else ""
    names = sorted(os.listdir(gen_root)) if gen_root and os.path.isdir(gen_root) else []
    if not names:
        return 2, f"no baked kernel generations under {gen_root or '(TKV_BAKED_KERNEL_DIR unset)'}"
    local = jc.kernel_generation()
    usable = [g for g in _baked_generations(root) if g in names]
    if not usable:
        return 1, f"baked generations {names} were not built from this tree ({local})"
    holes = coverage_holes(root)
    if holes is None:
        return 1, (
            f"baked generation {usable[0]} matches this tree's toolchain, but the bake carries "
            f"no {RECIPES} to show which variants it holds; treating it as not serving"
        )
    if holes:
        return 1, (
            f"baked generation {usable[0]} matches this tree's toolchain, but {len(holes)} "
            f"variant(s) this tree builds for the bake's recipes are not in it (their content "
            f"keys moved), e.g. {holes[0]}"
        )
    return (
        0,
        f"baked generation {usable[0]} serves this tree ({local}), every recorded variant present",
    )


def main() -> int:
    status, reason = bake_serves_this_tree()
    print(("match" if status == 0 else "mismatch" if status == 1 else "none") + ": " + reason)
    return status


if __name__ == "__main__":
    sys.exit(main())
