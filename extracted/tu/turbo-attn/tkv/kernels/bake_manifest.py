# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Utilities for listing, keying, seeding, and verifying baked kernel modules."

from __future__ import annotations

import contextlib
import hashlib
import os
import sys
import tempfile
import types

_KERNELS_DIR = os.path.dirname(os.path.abspath(__file__))
#: The manifest format. Bump it when a line's meaning or the cache layout
#: changes, so no bake of the old format is reused. /4: the decode and int8
#: prefill variants are device-only modules run by once-per-torch launch
#: pipelines (tkv/kernels/_devmod.py), which the manifest names too. /5: so is
#: the fused compress-store.
#: /6: page-metadata and the prefill split combine are too (``aux_host``). /7:
#: so are sparse top-k, the MLA gather-dequant and the trained-quant fused
#: kernels.
_KEY_SCHEMA = "tkv-kernel-bake/7"


def _read_lines(path: str) -> list[str]:
    try:
        with open(path) as fh:
            return [line.rstrip("\n") for line in fh if line.strip()]
    except FileNotFoundError:
        return []


#: ``ppkeys`` mode: (manifest entry, preprocessed key) of each stubbed build.
_PP_KEYS: list[tuple[str, str]] = []


def _pp_stub(**kwargs):
    """The ``load_inline`` stand-in of ``ppkeys``: digest the build, do not run it."""
    from tkv.kernels import _jit_common as jc
    from tkv.kernels import _jit_pp

    entry = os.path.basename(str(kwargs.get("build_directory", "")).rstrip(os.sep))
    # A build directory is ``.<name>-<key>-<arch>.building-<tmp>``.
    entry = entry.lstrip(".").split(".building-", 1)[0]
    key = _jit_pp.pp_key(kwargs, jc.kernel_generation())
    _PP_KEYS.append((entry, key or "-"))
    return types.SimpleNamespace()


#: ``prefetch`` mode: the outcome of each module, by manifest entry.
_PREFETCH: dict[str, str] = {}


def _install_prefetch() -> None:
    "Configure the selector stub to prefetch builds from the share."
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    real_pp_fetch = share.pp_fetch
    on_share: set[str] = set()

    def fetch(directory, plan):
        root = share.share_root()
        if root is not None and publish.published(share._entry_dir(root, plan), plan.module_name):
            on_share.add(directory)
            _PREFETCH[os.path.basename(directory)] = "content-key hit"
        return False

    def pp_fetch(directory, module_name, kwargs):
        if directory in on_share:
            return False
        hit = real_pp_fetch(directory, module_name, kwargs)
        with share._LOCK:
            ppk = share._PP_KEYS.get(directory, "-")
        _PREFETCH[os.path.basename(directory)] = f"pp hit {ppk}" if hit else f"compile {ppk}"
        return hit

    share.fetch = fetch
    share.pp_fetch = pp_fetch


def _run_selector(
    precompile_argv: list[str], *, verify: bool, pp: bool = False, prefetch: bool = False
) -> tuple[list[str], list[str], list[str]]:
    "Run the selector with build operations stubbed and return requested, missed, and planned modules."
    work = tempfile.mkdtemp(prefix="tkv-bake-manifest-")
    request_log = os.path.join(work, "requested.txt")
    miss_log = os.path.join(work, "missed.txt")
    os.environ.update(TKV_JIT_REQUEST_LOG=request_log)
    if not verify:
        # A private extension dir: the names do not depend on what is on disk,
        # and planning a build creates directories that must not land in an
        # image's real cache.
        os.environ["TORCH_EXTENSIONS_DIR"] = os.path.join(work, "ext")

    import torch.utils.cpp_extension as cpp_extension

    cpp_extension.load_inline = _pp_stub if pp else (lambda *a, **k: types.SimpleNamespace())
    # Device-only modules compile with nvcc directly (tkv/kernels/_devmod.py):
    # stubbed the same way, so a plan compiles nothing. A bound variant is the
    # same empty stand-in load_inline's stub returns (no file, so nothing reads
    # a binary off it), but its launch pipeline is still planned (load_inline is
    # stubbed above), so the bake builds it for a TKV_NO_JIT boot.
    from tkv.kernels import _devmod

    _devmod.nvcc_fatbin = lambda *a, **k: None
    _devmod.install_standin_binders(plan_hosts=True)
    # A published build is imported without load_inline; stubbed the same way,
    # so a verify against a real cache loads nothing.
    cpp_extension._import_module_from_library = lambda *a, **k: types.SimpleNamespace()

    from tkv.kernels import _jit_common as jc
    from tkv.kernels import precompile

    if prefetch:
        _install_prefetch()
    jc.PLANNED_BUILDS.clear()
    if verify:
        # After the import: precompile clears TKV_NO_JIT when it loads, being
        # the tool that builds. Here nothing is built, and the guard is what
        # reports a module missing.
        os.environ.update(TKV_NO_JIT="1", TKV_JIT_MISS_LOG=miss_log)

    saved_argv = sys.argv
    sys.argv = ["precompile", *precompile_argv]
    try:
        precompile.main()
    finally:
        sys.argv = saved_argv
    requested = sorted(set(_read_lines(request_log)))
    missed = sorted({line.split("\t", 1)[0] for line in _read_lines(miss_log)})
    return requested, missed, sorted(jc.PLANNED_BUILDS)


def bake_key(manifest: list[str]) -> str:
    """Content key of a bake whose modules are ``manifest``."""
    digest = hashlib.sha256()
    for part in (
        _KEY_SCHEMA,
        f"cp{sys.version_info.major}{sys.version_info.minor}",
        os.environ.get("BAKE_KEY_EXTRA", ""),
        "\n".join(sorted(manifest)),
    ):
        digest.update(part.encode())
        digest.update(b"\0")
    return digest.hexdigest()[:24]


def key_of(paths: list[str]) -> int:
    """Print the key of the union of the manifests in ``paths``."""
    if not paths:
        print("bake_manifest: key-of needs at least one manifest file", file=sys.stderr)
        return 2
    union: set[str] = set()
    for path in paths:
        lines = _read_lines(path) if os.path.isfile(path) else []
        if not lines:
            print(f"bake_manifest: {path} is not a manifest (missing or empty)", file=sys.stderr)
            return 1
        union.update(lines)
    print(bake_key(sorted(union)))
    return 0


def seed(manifest: list[str], sources: list[str], dest: str) -> tuple[int, int]:
    """Copy each module of ``manifest`` that ``dest`` lacks from the first of
    ``sources`` (extension-cache roots) that holds it published. Returns
    ``(copied, still missing)``."""
    import shutil

    from tkv.kernels import _jit_publish as publish

    copied = missing = 0
    for entry in manifest:
        name = entry.rsplit("/", 1)[1].rsplit("-", 2)[0]
        target = os.path.join(dest, "_tkv_gen", entry)
        if not publish.published(target, name):
            found = next(
                (
                    os.path.join(root, "_tkv_gen", entry)
                    for root in sources
                    if publish.published(os.path.join(root, "_tkv_gen", entry), name)
                ),
                None,
            )
            if found is None:
                missing += 1
                continue
            parent = os.path.dirname(target)
            os.makedirs(parent, exist_ok=True)
            tmp = os.path.join(parent, f".{os.path.basename(target)}.seed-{os.getpid()}")
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(found, tmp, symlinks=True)
            publish._publish(tmp, target, name)
            shutil.rmtree(tmp, ignore_errors=True)
            copied += 1
        # Planned by this process, so the generation it names is this
        # toolchain's: the record a serving stage accepts the bake by.
        publish.record_toolchain(target)
    return copied, missing


def accepts(root: str) -> int:
    "Check whether this process can load a generation baked into root."
    from tkv.kernels import _jit_common as jc
    from tkv.kernels import _jit_publish as publish

    gen_root = os.path.join(root, "_tkv_gen")
    try:
        baked = sorted(n for n in os.listdir(gen_root) if os.path.isdir(os.path.join(gen_root, n)))
    except OSError:
        baked = []
    if not baked:
        print(f"bake_manifest: {gen_root} holds no baked generation", file=sys.stderr)
        return 1
    usable = set(publish._baked_generations(root))
    print(f"bake_manifest: this process's toolchain: {jc._toolchain_identity()}")
    for name in baked:
        try:
            with open(os.path.join(gen_root, name, publish.TOOLCHAIN_FILE)) as fh:
                recorded = fh.read().strip()
        except OSError:
            recorded = "(no record)"
        verdict = "loadable" if name in usable else "NOT loadable"
        print(f"bake_manifest: generation {name} built by {recorded}: {verdict}")
    if not usable.intersection(baked):
        print(
            "bake_manifest: no baked generation is loadable here: the serving toolchain's "
            "torch or kernel tree differs from the bake's, and every baked kernel would "
            "be rebuilt at boot",
            file=sys.stderr,
        )
        return 1
    return 0


def _store_prefetch(planned: list[str], ext_dir: str | None, strict: bool) -> int:
    "Resolve planned module entries into the extension cache."
    from tkv.kernels import _kernel_store as store

    if ext_dir is None:
        os.environ.pop("TORCH_EXTENSIONS_DIR", None)
    else:
        os.environ["TORCH_EXTENSIONS_DIR"] = ext_dir
    from tkv.kernels import _jit_common as jc

    outcomes = store.prefetch(planned, jc._ext_root())
    print("\n".join(f"{e}\t{o}" for e, o in sorted(outcomes.items())))
    counts: dict[str, int] = {}
    for outcome in outcomes.values():
        kind = outcome.split(":", 1)[0]
        counts[kind] = counts.get(kind, 0) + 1
    summary = ", ".join(f"{n} {k}" for k, n in sorted(counts.items()))
    print(f"bake_manifest: store-prefetch of {len(planned)} module(s): {summary}", file=sys.stderr)
    from tkv.kernels import kernel_tiers

    print(f"bake_manifest: tiers: {kernel_tiers.summary()}", file=sys.stderr)
    missing = [e for e, o in outcomes.items() if o.startswith("miss")]
    if missing and strict:
        print(
            f"bake_manifest: {len(missing)} module(s) not resolved; see the miss lines above",
            file=sys.stderr,
        )
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    usage = (
        "usage: python -m tkv.kernels.bake_manifest {names,manifest,key,verify} "
        "-- <precompile args, with --from-store or --bypass>\n"
        "       python -m tkv.kernels.bake_manifest seed --from <dir> [--from <dir>...] "
        "-- <precompile args>\n"
        "       python -m tkv.kernels.bake_manifest key-of <manifest file>...\n"
        "       python -m tkv.kernels.bake_manifest accepts [<baked root>]"
    )
    if argv[:1] == ["accepts"]:
        from tkv.config import tkv_flags

        root = argv[1] if len(argv) > 1 else tkv_flags().baked_kernel_dir
        if not root:
            print(
                "bake_manifest: no baked root given and TKV_BAKED_KERNEL_DIR is unset",
                file=sys.stderr,
            )
            return 2
        return accepts(root)
    if argv[:1] == ["key-of"]:
        return key_of(argv[1:])
    if argv[:1] in (["store-fetch"], ["store-publish-back"]):
        # Entries given (bake-manifest lines), no selector: CI resolves a plan
        # it already holds into an extension root (the fleet share), or offers
        # what it compiled back to the store (docs/kernel-store.md).
        rest = [a for a in argv[1:] if a != "--strict"]
        if len(rest) != 1:
            print(usage, file=sys.stderr)
            return 2
        with open(rest[0]) as fh:
            entries = [ln.strip() for ln in fh if ln.strip()]
        if argv[0] == "store-fetch":
            return _store_prefetch(
                entries, os.environ.get("TORCH_EXTENSIONS_DIR"), "--strict" in argv
            )
        from tkv.kernels import _kernel_store as store

        print(store.publish_back(entries), file=sys.stderr)
        return 0
    strict = "--strict" in argv[:2]
    if strict:
        argv.remove("--strict")
    if not argv or argv[0] not in (
        "store-prefetch",
        "names",
        "manifest",
        "key",
        "seed",
        "verify",
        "ppkeys",
        "prefetch",
    ):
        print(usage, file=sys.stderr)
        return 2
    mode, rest = argv[0], argv[1:]
    sources: list[str] = []
    while rest[:1] == ["--from"] and len(rest) > 1:
        sources.append(rest[1])
        rest = rest[2:]
    if mode == "seed" and not sources:
        print(usage, file=sys.stderr)
        return 2
    if rest[:1] == ["--"]:
        rest = rest[1:]
    if "--bypass" in rest and "--from-store" in rest:
        print("bake_manifest: --bypass and --from-store are different selectors", file=sys.stderr)
        return 2
    if "--from-store" not in rest and "--bypass" not in rest:
        print(
            "bake_manifest: the served set is a selector's: pass --from-store (the calibrated "
            "codec) or --bypass (the uncalibrated tkv-bypass runtime, --kv-cache-dtype auto)",
            file=sys.stderr,
        )
        return 2

    # The selector prints its build log to stdout; the manifest owns stdout.
    # Both levels: Python's prints, and anything a child process or C code
    # writes to the descriptor.
    ext_dir = os.environ.get("TORCH_EXTENSIONS_DIR")
    dest = os.environ.get("TORCH_EXTENSIONS_DIR") or os.path.expanduser("~/.cache/torch_extensions")
    hidden: dict[str, str | None] = {}
    if mode in ("store-prefetch", "manifest", "key", "names", "seed"):
        # Plan only: a share or store hit while planning would land in the
        # private extension dir the selector runs against, and be thrown away.
        # The entry is named before any lookup (``_jit_common.plan_build``), so
        # a lookup cannot change what is planned; it only costs a fetch.
        # The store is switched OFF, not unset: unset means the public store.
        for var, off in (("TKV_KERNEL_SHARE_DIR", None), ("TKV_KERNEL_STORE_URL", "off")):
            hidden[var] = os.environ.pop(var, None)
            if off is not None:
                os.environ[var] = off
    sys.stdout.flush()
    real_stdout = os.dup(1)
    os.dup2(2, 1)
    try:
        with contextlib.redirect_stdout(sys.stderr):
            requested, missed, planned = _run_selector(
                rest, verify=mode == "verify", pp=mode == "ppkeys", prefetch=mode == "prefetch"
            )
    finally:
        sys.stderr.flush()
        os.dup2(real_stdout, 1)
        os.close(real_stdout)
        for var, value in hidden.items():
            if value is None:
                os.environ.pop(var, None)
            else:
                os.environ[var] = value

    if not requested:
        print("bake_manifest: the selector requested no kernels", file=sys.stderr)
        return 1
    if mode in ("manifest", "key", "seed", "store-prefetch") and not planned:
        print("bake_manifest: the selector planned no builds", file=sys.stderr)
        return 1
    if mode == "names":
        print("\n".join(requested))
    elif mode == "prefetch":
        # <entry>\t<outcome>; the compile lines are the modules an edit really
        # moved (their preprocessed text has no build anywhere on the share).
        print("\n".join(f"{e}\t{o}" for e, o in sorted(_PREFETCH.items())))
    elif mode == "ppkeys":
        # <entry>\t<preprocessed key>, "-" where none could be computed.
        print("\n".join(f"{e}\t{k}" for e, k in sorted(_PP_KEYS)))
    elif mode == "manifest":
        print("\n".join(planned))
    elif mode == "store-prefetch":
        return _store_prefetch(planned, ext_dir, strict)
    elif mode == "key":
        print(bake_key(planned))
    elif mode == "seed":
        copied, missing = seed(planned, sources, dest)
        print(
            f"bake_manifest: seeded {copied} module(s) into {dest} from {', '.join(sources)}; "
            f"{missing} of {len(planned)} still to compile"
        )
    else:
        if missed:
            print(
                f"bake_manifest: {len(missed)} of {len(requested)} served kernels are not "
                "in the extension cache:",
                file=sys.stderr,
            )
            for name in missed:
                print(f"  {name}", file=sys.stderr)
            return 1
        print(f"bake_manifest: all {len(requested)} served kernels are in the extension cache")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
