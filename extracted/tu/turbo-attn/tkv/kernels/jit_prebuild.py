# SPDX-License-Identifier: Apache-2.0
"Build recorded kernel variants and save their recipes."

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import sys
import time
from collections.abc import Iterable
from functools import partial

from tkv.config import clear_no_jit
from tkv.kernels import _jit_recipe
from tkv.kernels._jit_common import ensure_cuda_home


def read_renames(path: str) -> dict[str, str]:
    "Read path renames from a tab-separated file."
    renames: dict[str, str] = {}
    try:
        with open(path) as fh:
            for raw in fh:
                old, sep, new = raw.rstrip("\n").partition("\t")
                if sep and old and new:
                    renames[old] = new
    except OSError:
        pass
    return renames


def _module_of(path: str) -> str:
    return path[: -len(".py")].replace("/", ".") if path.endswith(".py") else ""


def follow_renames(recipe: dict, renames: dict[str, str]) -> dict:
    "Return a recipe with renamed paths updated."
    if not renames:
        return recipe
    out = dict(recipe)
    if recipe["kind"] == "kernel":
        out["cu_path"] = renames.get(recipe.get("cu_path", ""), recipe.get("cu_path", ""))
        return out
    module, sep, qualname = recipe.get("fn", "").partition(":")
    modules = {_module_of(old): _module_of(new) for old, new in renames.items() if _module_of(old)}
    if sep and module in modules:
        out["fn"] = f"{modules[module]}:{qualname}"
    return out


def read_recipes(
    paths: Iterable[str], *, rebase: bool = False, renames: dict[str, str] | None = None
) -> list[dict]:
    "Read unique recipes from paths, optionally rebasing renamed kernels."
    seen: set[str] = set()
    out: list[dict] = []
    for path in paths:
        try:
            with open(path) as fh:
                lines = fh.readlines()
        except OSError:
            continue
        for raw in lines:
            raw = raw.strip()
            if not raw:
                continue
            try:
                recipe = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(recipe, dict) or recipe.get("kind") not in ("kernel", "call"):
                continue
            # A kernel recipe's defines are ordered pairs; an object has lost
            # the order the flags were emitted in, and replaying it would
            # rebuild under a different command line.
            if recipe["kind"] == "kernel" and not isinstance(recipe.get("defines"), list):
                continue
            # A kernel recipe carries its binding stub as text and names its .cu
            # by path, so it replays only against the .cu it was recorded with:
            # any other pairs one revision's binding with another's kernel, a
            # module whose import fails on an undefined entry point. A recipe
            # without the digest predates it and is re-recorded by this run.
            if (
                not rebase
                and recipe["kind"] == "kernel"
                and recipe.get("cu_sha256")
                != _jit_recipe._file_sha256(
                    os.path.join(_jit_recipe.PACKAGE_PARENT, recipe.get("cu_path", ""))
                )
            ):
                continue
            if rebase and renames:
                recipe = follow_renames(recipe, renames)
            if rebase and recipe["kind"] == "kernel":
                # The digest is what differs between two recordings of one
                # variant across revisions; it must not split them. The
                # recorded stub is replaced at build time (current_header).
                recipe = {k: v for k, v in recipe.items() if k != "cu_sha256"}
                recipe["rebased"] = True
            canon = json.dumps(recipe, sort_keys=True)
            if canon in seen:
                continue
            seen.add(canon)
            out.append(recipe)
    return out


def recipe_label(recipe: dict) -> str:
    if recipe["kind"] == "kernel":
        return recipe["cache_name"]
    args = ",".join(f"{k}={v}" for k, v in sorted(recipe.get("kwargs", {}).items()))
    return f"{recipe['fn']}({args})"


def _resolve(target: str):
    module_name, _, qualname = target.partition(":")
    obj = importlib.import_module(module_name)
    for part in qualname.split("."):
        obj = getattr(obj, part)
    return obj


#: Modules whose launchers hand ``compile_kernel`` a binding stub, searched by
#: :func:`current_header`. A launcher missing here only loses the rebase: its
#: moved recipes replay with the recorded stub, and once a function moves from the
#: ``.cu`` into the stub, that build fails on an undefined symbol.
_HEADER_MODULES: tuple[str, ...] = (
    "tkv.kernels.turbo_attn_decode",
    "tkv.kernels.turbo_attn_decode_mla",
    "tkv.kernels.turbo_attn_decode_latent_mqa",
    "tkv.kernels.cuda.prefill.turbo_attn_int8",
    "tkv.kernels.cuda.prefill.turbo_attn_bf16_paged",
    "tkv.kernels.cuda_compress_store",
    "tkv.kernels.cuda_prefill_split_combine",
    "tkv.kernels.cuda_rows_matmul",
    "tkv.kernels.cuda_sparse_topk",
    "tkv.kernels.cuda_trained_quant_fused",
    "tkv.kernels.mamba2.decode",
    "tkv.kernels.sparse_mqa",
)


def _header_text_with_local_includes(value: str, module_file: str | None) -> str:
    """Return ``value`` plus any local ``#include "..."`` headers beside ``module_file``."""
    if not module_file or '#include "' not in value:
        return value
    from pathlib import Path

    base = Path(module_file).parent
    chunks = [value]
    for line in value.splitlines():
        s = line.strip()
        if s.startswith('#include "') and s.endswith('"'):
            inc = base / s[len('#include "') : -1]
            if inc.is_file():
                chunks.append(inc.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(chunks)


def current_header(exported_functions: list[str]) -> str | None:
    "Find the current binding stub for exported functions."
    found: set[str] = set()
    for name in _HEADER_MODULES:
        try:
            module = importlib.import_module(name)
        except Exception:  # noqa: BLE001 -- an unimportable launcher is no candidate
            continue
        mod_file = getattr(module, "__file__", None)
        for value in vars(module).values():
            if isinstance(value, str) and value.lstrip().startswith("#include <torch/extension.h>"):
                haystack = _header_text_with_local_includes(value, mod_file)
                if all(f"{fn}(" in haystack for fn in exported_functions):
                    found.add(value)
    return found.pop() if len(found) == 1 else None


#: The auxiliary units ``compile_kernel`` builds device-only, run from
#: ``_devmod.aux_host``.
_AUX_UNITS = (
    "_cuda_prefill_split_combine.cu",
    "_cuda_rows_matmul.cu",
    "_cuda_sparse_topk.cu",
    "_compact_verify.cu",
)


def builds_device_only(recipe: dict) -> bool:
    "Return whether the recipe uses a device-only module."
    if recipe.get("device"):
        return True
    if recipe.get("in_process"):
        return False
    cu = recipe["cu_path"]
    return cu.endswith(
        (
            *_AUX_UNITS,
            "_turbo_attn_int8.cu",
            "_turbo_attn_bf16_paged.cu",
            "_cuda_compress_store.cu",
            "_turbo_attn_decode.cu",
        )
    )


def _build_kernel(recipe: dict) -> None:
    from tkv.kernels._jit_common import compile_kernel

    if builds_device_only(recipe):
        from tkv.kernels import _devmod

        compile_kernel = _devmod.compile_device_kernel  # noqa: N806 - same keyword arguments
        # A device-only module runs from its family's once-per-torch pipeline.
        if recipe["cu_path"].endswith("_turbo_attn_decode.cu"):
            _devmod.decode_host()
        elif recipe["cu_path"].endswith("_turbo_attn_int8.cu"):
            _devmod.prefill_host()
        elif recipe["cu_path"].endswith("_turbo_attn_bf16_paged.cu"):
            _devmod.bf16_host()
        elif recipe["cu_path"].endswith("_cuda_compress_store.cu"):
            _devmod.compress_store_host()
        elif recipe["cu_path"].endswith(_AUX_UNITS):
            _devmod.aux_host()
    root = _jit_recipe.PACKAGE_PARENT
    header = recipe["cpp_header"]
    if recipe.get("rebased"):
        current = current_header(list(recipe["exported_functions"]))
        if current is not None:
            from tkv.kernels._turbo_attn_decode_common import with_score_mod_params

            defines = dict(recipe["defines"])
            header = with_score_mod_params(
                current, bool(defines.get("TQ_ALIBI", 0)), bool(defines.get("TQ_RELBIAS", 0))
            )
    compile_kernel(
        cu_path=os.path.join(root, recipe["cu_path"]),
        cpp_header=header,
        exported_functions=list(recipe["exported_functions"]),
        cache_name=recipe["cache_name"],
        defines=dict(recipe["defines"]),
        cache_dict={},
        key=recipe["cache_name"],
        kernel_label=recipe["kernel_label"],
        params_repr=recipe["params_repr"],
        extra_include_paths=[os.path.join(root, p) for p in recipe["extra_include_paths"]] or None,
        derived_defines={k: (r, v) for k, r, v in recipe.get("derived_defines", [])} or None,
    )


def _build_call(recipe: dict) -> None:
    _resolve(recipe["fn"])(**recipe.get("kwargs", {}))


def in_shard(label: str, shard: tuple[int, int] | None) -> bool:
    "Return whether a label belongs to the specified shard."
    if shard is None:
        return True
    index, total = shard
    return int(hashlib.sha256(label.encode()).hexdigest(), 16) % total == index - 1


def parse_shard(spec: str) -> tuple[int, int]:
    index, _, total = spec.partition("/")
    i, n = int(index), int(total)
    if not 1 <= i <= n:
        raise ValueError(f"--shard {spec!r}: I must be in 1..N")
    return i, n


def replay(
    paths: list[str],
    *,
    rebase: bool = False,
    shard: tuple[int, int] | None = None,
    emit_shared: str = "",
    renames: dict[str, str] | None = None,
) -> int:
    """Build every recipe in ``paths``; return how many failed."""
    from tkv.kernels._parallel_bake import run_bake_entries

    ensure_cuda_home()
    clear_no_jit()
    from tkv.kernels.jit_events import expect_builds

    expect_builds()
    # Replaying must not re-record: the manifest is what the TESTS asked for.
    _jit_recipe.set_log_path("")
    recipes = [
        r
        for r in read_recipes(paths, rebase=rebase, renames=renames)
        if in_shard(recipe_label(r), shard)
    ]
    if renames:
        print(f"[tkv prebuild] following {len(renames)} rename(s) of this candidate")
    if emit_shared:
        # Written even when there is nothing to build, so a consumer can tell
        # "this builder ran and shared nothing" from "it never ran".
        _write_shared(emit_shared)
    if not recipes:
        print(f"[tkv prebuild] no recorded recipes in {paths} -- tests compile on demand")
        return 0
    entries = [
        (
            recipe_label(r),
            partial(_build_kernel if r["kind"] == "kernel" else _build_call, r),
            r,
        )
        for r in recipes
    ]
    t0 = time.monotonic()
    failed = 0
    for oc in run_bake_entries(entries, label="prebuild"):
        if oc.error is not None:
            failed += 1
            first = str(oc.error).strip().splitlines()[:1]
            print(
                f"[tkv prebuild] FAILED {oc.label}: {type(oc.error).__name__}: "
                f"{first[0] if first else ''} -- left to the test that requests it"
            )
    print(
        f"[tkv prebuild] {len(recipes) - failed}/{len(recipes)} variant(s) ready in "
        f"{time.monotonic() - t0:.1f}s ({failed} failed)",
        flush=True,
    )
    if emit_shared:
        _write_shared(emit_shared)
    return failed


def _write_shared(path: str) -> None:
    from tkv.kernels import _jit_share

    shared = sorted(_jit_share.SHARED)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        fh.writelines(f"{entry}\n" for entry in shared)
    print(f"[tkv prebuild] {len(shared)} module(s) on the kernel share listed in {path}")


def save(log: str, manifest: str, merge: bool) -> int:
    "Write recorded recipes to the manifest and return their count."
    sources = [manifest, log] if merge else [log]
    recipes = read_recipes(sources)
    if not recipes:
        # An empty recording is a run that built nothing, not evidence that
        # nothing is needed: keep what the manifest had.
        print(f"[tkv prebuild] nothing recorded in {log}; {manifest} left as it was")
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(manifest)), exist_ok=True)
    tmp = f"{manifest}.{os.getpid()}.tmp"
    with open(tmp, "w") as fh:
        for r in recipes:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    os.replace(tmp, manifest)
    print(f"[tkv prebuild] {len(recipes)} recipe(s) saved to {manifest}")
    return len(recipes)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tkv.kernels.jit_prebuild")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("replay", help="build every recorded variant")
    rp.add_argument("manifests", nargs="+")
    rp.add_argument("--rebase", action="store_true", help="replay recipes whose .cu moved")
    rp.add_argument("--shard", default="", metavar="I/N", help="build only slice I of N")
    rp.add_argument("--emit-shared", default="", metavar="FILE")
    rp.add_argument(
        "--renames", default="", metavar="FILE", help="old<TAB>new paths to follow (with --rebase)"
    )
    sp = sub.add_parser("save", help="store a run's recording as the manifest")
    sp.add_argument("--from", dest="log", required=True)
    sp.add_argument("--into", dest="manifest", required=True)
    sp.add_argument("--merge", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "replay":
        replay(
            args.manifests,
            rebase=args.rebase,
            shard=parse_shard(args.shard) if args.shard else None,
            emit_shared=args.emit_shared,
            renames=read_renames(args.renames) if args.renames else None,
        )
        return 0
    save(args.log, args.manifest, args.merge)
    return 0


if __name__ == "__main__":
    sys.exit(main())
