# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compile device-only kernel modules to fatbins and bind them through shared launch pipelines."

from __future__ import annotations

import functools
import hashlib
import logging
import os
import pathlib
import shlex
import subprocess
import tempfile
import threading
import types

from tkv.kernels import _nvcc_release

logger = logging.getLogger(__name__)

#: Bump when what a device module's key or layout means changes. /2: a
#: module carries its family's meta marker kernel and is launched by the
#: once-per-torch pipeline, so a /1 fatbin (kernels only) is never served
#: to it.
DEVMOD_SCHEMA = "tkv-devmod/2"

#: Beside each device generation: the toolchain line it was computed from.
DEVICE_TOOLCHAIN_FILE = ".tkv-device-toolchain"


def device_cuda_home() -> str:
    """The toolkit device modules build with: TKV_DEVICE_CUDA_HOME, else CUDA_HOME."""
    from tkv.config import tkv_flags

    explicit = tkv_flags().device_cuda_home
    if explicit:
        return explicit
    from tkv.kernels import _jit_common as jc

    jc.ensure_cuda_home()
    return os.environ.get("CUDA_HOME", "/usr/local/cuda")


def device_nvcc() -> str:
    return os.path.join(device_cuda_home(), "bin", "nvcc")


#: The toolchain of a host with no nvcc at all, where nothing compiles.
NO_NVCC = _nvcc_release.NO_NVCC

DeviceToolchainUnknown = _nvcc_release.NvccReleaseUnknown


def recorded_toolchains() -> list[str]:
    """Toolchains recorded beside device builds in the stores, newest record first."""

    def release_of(generation: str, record: str) -> str | None:
        ok = generation.startswith("dev-") and generation_for(record) == generation
        return record if ok else None

    return _nvcc_release.recorded(DEVICE_TOOLCHAIN_FILE, release_of)


@functools.cache
def _resolve_toolchain() -> tuple[str | None, str]:
    """``(toolchain, "")``, or ``(None, why it is unknown)``. Once per process
    (tkv/kernels/_nvcc_release.py, ``resolve``)."""
    return _nvcc_release.resolve(device_nvcc(), recorded_toolchains, "devmod")


def device_toolchain() -> str:
    """nvcc's release line: what a device module's binary depends on at build time.

    Raises :class:`DeviceToolchainUnknown` when nvcc is present, its
    ``--version`` failed twice, and no store records the toolchain.
    """
    toolchain, reason = _resolve_toolchain()
    if toolchain is None:
        raise _nvcc_release.refusal(
            device_nvcc(), reason, "devmod", "TKV_DEVICE_CUDA_HOME / CUDA_HOME"
        )
    return toolchain


device_toolchain.cache_clear = _resolve_toolchain.cache_clear  # type: ignore[attr-defined]


def generation_for(toolchain: str) -> str:
    digest = hashlib.sha256()
    for part in (DEVMOD_SCHEMA, toolchain):
        digest.update(part.encode())
        digest.update(b"\0")
    return "dev-" + digest.hexdigest()[:12]


def device_generation() -> str:
    return generation_for(device_toolchain())


def _record_device_toolchain(directory: str) -> None:
    parent = os.path.dirname(directory.rstrip(os.sep))
    path = os.path.join(parent, DEVICE_TOOLCHAIN_FILE)
    if os.path.isfile(path):
        return
    import tempfile

    try:
        fd, tmp = tempfile.mkstemp(prefix=f"{DEVICE_TOOLCHAIN_FILE}.", dir=parent)
        with os.fdopen(fd, "w") as fh:
            fh.write(device_toolchain() + "\n")
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except OSError:
        logger.debug("tkv devmod: could not record the toolchain in %s", parent, exc_info=True)


def _baked_device_generations(root: str) -> list[str]:
    """Device generations under ``root/_tkv_gen`` whose record reproduces their name."""
    from tkv.kernels import _jit_publish as publish

    gen_root = os.path.join(root, "_tkv_gen")
    found = [device_generation()]
    try:
        names = sorted(n for n in os.listdir(gen_root) if n.startswith("dev-"))
    except OSError:
        return found
    for name in names:
        if name in found:
            continue
        try:
            with open(os.path.join(gen_root, name, DEVICE_TOOLCHAIN_FILE)) as fh:
                recorded = fh.read().strip()
        except OSError:
            continue
        if publish.loadable_generation(name, recorded):
            found.append(name)
    return found


#: Where a device-only TU is compiled from. nvcc names anonymous namespaces from the source's
#: absolute path, so a scratch directory per build gave one store key different bytes on every
#: builder; one path per (module, source) on every machine makes the build reproducible.
CANONICAL_SOURCE_ROOT = "/tmp/tkv-nvcc-src"


def canonical_source(source_path: str, out_name: str) -> str:
    """``source_path``'s bytes at a path that is a function of the module and the source alone.

    Same content, same path, on every builder; written by atomic rename, so two concurrent
    builds of identical bytes never see a partial file. Falls back to ``source_path`` (a
    build that only loses reproducibility) when the root cannot be written.
    """
    try:
        with open(source_path, "rb") as fh:
            blob = fh.read()
        tag = hashlib.sha256(out_name.encode() + b"\0" + blob).hexdigest()[:16]
        target_dir = os.path.join(CANONICAL_SOURCE_ROOT, tag)
        target = os.path.join(target_dir, os.path.basename(source_path))
        os.makedirs(target_dir, exist_ok=True)
        if not (os.path.isfile(target) and pathlib.Path(target).read_bytes() == blob):
            fd, tmp = tempfile.mkstemp(dir=target_dir, prefix=".src.")
            with os.fdopen(fd, "wb") as fh:
                fh.write(blob)
            os.chmod(tmp, 0o644)
            os.replace(tmp, target)
        return target
    except OSError:
        return source_path


#: The module directory each fatbin path :func:`build` is compiling belongs to. Only the real
#: :func:`nvcc_fatbin` reads it, so a plan's or another shard's stand-in never preprocesses.
_BUILDING: dict[str, str] = {}
#: Module directories whose fatbin was the share's build of the same preprocessed text.
_PP_COPIED: set[str] = set()


def nvcc_fatbin(
    source_path: str, out_path: str, include_paths: list[str], cflags: list[str]
) -> None:
    """Compile one device-only TU to a fatbin. The bake manifest stubs this."""
    from tkv.kernels import _jit_common as jc

    jc.refuse_unresolved(os.path.basename(out_path).rsplit(".", 1)[0], cflags)
    nvcc = device_nvcc()
    cmd = [
        nvcc,
        "-fatbin",
        *jc.with_nvcc_diagnostics(cflags),
        *(f"-I{p}" for p in include_paths),
        "-o",
        out_path,
        canonical_source(source_path, os.path.basename(out_path)),
    ]
    if _preprocessed_twin(cmd, include_paths):
        return
    _run_nvcc(cmd, out_path)


def _preprocessed_twin(cmd: list[str], include_paths: list[str]) -> bool:
    """Whether the share's build of this command's preprocessed text was copied to its output.

    TKV_KERNEL_SHARE_PP. A content key digests every header a variant's TU includes, so an edit
    inside an ``#if`` branch other variants compile (a relative-bias form, one loader) moves every
    variant's key; their preprocessed text, what cicc and ptxas are handed, does not move.
    """
    out_path = cmd[cmd.index("-o") + 1]
    directory = _BUILDING.get(out_path)
    from tkv.config import tkv_flags

    if directory is None or not tkv_flags().kernel_share_pp:
        return False
    from tkv.kernels import _jit_pp
    from tkv.kernels import _jit_share as share

    roles = {f"I{i}": p for i, p in enumerate(include_paths)}
    roles.update(
        CUDA=device_cuda_home(), SRC=os.path.dirname(cmd[-1]), BUILD=os.path.dirname(out_path)
    )
    name = os.path.basename(out_path).rsplit(".", 1)[0]
    copied = share.pp_copy(
        directory,
        name,
        lambda: _jit_pp.device_pp_key(cmd, generation=device_generation(), roles=roles),
        out_path,
    )
    if copied:
        _PP_COPIED.add(directory)
    return copied


def _run_nvcc(cmd: list[str], out_path: str) -> None:
    # Run from the build directory: a bake's memory sampler attributes a
    # compile to its module by the compiler's working directory
    # (scripts/ci/tkv_bake_memory.py, ``tree_rss_by_module``).
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
        cwd=os.path.dirname(os.path.abspath(out_path)) or None,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"tkv devmod: nvcc failed ({proc.returncode}) building {os.path.basename(out_path)}:\n"
            f"{shlex.join(cmd)}\n{proc.stderr[-4000:]}"
        )


def plan(
    name: str, *, source: str, src_dirs: list[str], cflags: list[str]
) -> tuple[str, list[str]]:
    "Return the cache directory and include paths for a device module."
    from tkv.kernels import _jit_common as jc

    return jc.plan_build(
        name,
        src_dirs=src_dirs,
        sources={"dev.cu": source},
        cflags=cflags,
        generation=device_generation(),
        baked_generations=_baked_device_generations,
    )


def build(
    name: str,
    *,
    source: str,
    src_dirs: list[str],
    cflags: list[str],
    kernel_label: str,
    params_repr: str,
    build_cflags: list[str] | None = None,
) -> str:
    "Build or retrieve a variant's fatbin. Returns its path."
    import time

    from tkv.kernels import _jit_common as jc
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    directory, include_paths = plan(name, source=source, src_dirs=src_dirs, cflags=cflags)
    jc.require_jit_or_precompiled(name, kernel_label, params_repr, directory=directory)
    path = publish.artifact(directory, name)
    if path is not None:
        return path
    with jc.build_lock(directory):
        path = publish.artifact(directory, name)
        if path is not None:
            return path
        jc._note_build(name, "device")
        started = time.monotonic()

        suffix = ".fatbin"

        def compile_into(tmp: str):
            src = os.path.join(tmp, "dev.cu")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(source)
            out = os.path.join(tmp, f"{name}{suffix}")
            _BUILDING[out] = directory
            try:
                # Resolved per call, so the bake manifest's stub is seen.
                globals()["nvcc_fatbin"](src, out, include_paths, build_cflags or cflags)
            finally:
                _BUILDING.pop(out, None)
            return None

        publish.build_and_publish(compile_into, directory, name)
        if not publish.published(directory, name):
            # The bake manifest's stub compiles nothing: the plan is the answer.
            return os.path.join(directory, f"{name}{suffix}")
        _record_device_toolchain(directory)
        if directory in _PP_COPIED:
            _PP_COPIED.discard(directory)  # the copy was logged as a share hit
        else:
            share.note_build(name, directory, time.monotonic() - started)
        share.offer(directory, name)
        return publish.artifact(directory, name) or os.path.join(directory, f"{name}{suffix}")


def compile_device_kernel(
    *,
    cu_path: str,
    cache_name: str,
    defines: dict,
    kernel_label: str,
    params_repr: str,
    extra_include_paths: list[str] | None = None,
    derived_defines: dict | None = None,
    **_in_process_only,
) -> str:
    "Compile a device-only kernel module for a compile_kernel variant; return its fatbin path."
    from tkv.kernels import _jit_common as jc

    key_cflags, build_cflags = jc.kernel_cflags(defines, derived_defines)
    key_cflags.append("-DTQ_DEVICE_ONLY=1")
    build_cflags.append("-DTQ_DEVICE_ONLY=1")
    with open(cu_path, encoding="utf-8") as fh:
        source = fh.read()
    src_dirs = list(dict.fromkeys([os.path.dirname(cu_path), *(extra_include_paths or [])]))
    from tkv.kernels._jit_baton import install_bounded_jit_baton

    install_bounded_jit_baton()
    path = build(
        jc.built_module_name(cache_name) + "_dev",
        source=source,
        src_dirs=src_dirs,
        cflags=key_cflags,
        build_cflags=build_cflags,
        kernel_label=f"{kernel_label} (device-only)",
        params_repr=params_repr,
    )
    from tkv.kernels._jit_recipe import record_kernel

    record_kernel(
        cu_path=cu_path,
        cpp_header=_in_process_only.get("cpp_header", ""),
        exported_functions=list(_in_process_only.get("exported_functions") or ()),
        cache_name=cache_name,
        defines=defines,
        kernel_label=kernel_label,
        params_repr=params_repr,
        extra_include_paths=extra_include_paths,
        derived_defines=derived_defines,
        device=True,
    )
    return path


def compile_device_unit(
    name: str,
    *,
    cu_path: str,
    cflags: list[str],
    kernel_label: str,
    params_repr: str,
    src_dirs: list[str] | None = None,
) -> str:
    "Compile a translation unit as a device-only module and return its fatbin path."
    from tkv.kernels._jit_baton import install_bounded_jit_baton

    with open(cu_path, encoding="utf-8") as fh:
        source = fh.read()
    install_bounded_jit_baton()
    return build(
        name,
        source=source,
        src_dirs=list(src_dirs or [os.path.dirname(cu_path)]),
        cflags=[*cflags, "-DTQ_DEVICE_ONLY=1"],
        kernel_label=f"{kernel_label} (device-only)",
        params_repr=params_repr,
    )


#: Mangled-name prefixes of the empty marker kernels a family's device-only
#: build adds to carry its constants (_turbo_attn_decode_kernels.cuh). They
#: are never launched and have no in-process twin.
MARKER_KERNELS = (
    "_Z21tq_decode_meta_kernel",
    "_Z23ni8_prefill_meta_kernel",
    "_Z20tkv_bf16_meta_kernel",
    "_Z14cs_meta_kernel",
    "_Z29tkv_page_metadata_meta_kernel",
    "_Z29tkv_split_combine_meta_kernel",
    "_Z27tkv_rows_matmul_meta_kernel",
    "_Z23tkv_compact_meta_kernel",
    "_Z27tkv_sparse_topk_meta_kernel",
    "_Z26tkv_mla_gather_meta_kernel",
    "_Z25tkv_pooled_cs_meta_kernel",
    "_Z21tkv_rhfp4_meta_kernel",
)


def is_marker_kernel(symbol: str) -> bool:
    return symbol.startswith(MARKER_KERNELS)


def canonical_symbol(symbol: str) -> str:
    "Canonicalize a symbol's anonymous-namespace name across builds."
    if not symbol.startswith("_ZN"):
        return symbol
    i = 3
    j = i
    while j < len(symbol) and symbol[j].isdigit():
        j += 1
    if j == i:
        return symbol
    n = int(symbol[i:j])
    if not symbol.startswith("_GLOBAL__N_", j):
        return symbol
    return symbol[:i] + "12_GLOBAL__N_1" + symbol[j + n :]


def kernel_code_canonical(path: str, arch: int) -> dict[str, bytes]:
    """:func:`kernel_code` keyed by :func:`canonical_symbol`, marker kernels left out."""
    return {
        canonical_symbol(k): v
        for k, v in kernel_code(path, arch).items()
        if not is_marker_kernel(k)
    }


def kernel_code(path: str, arch: int) -> dict[str, bytes]:
    "Return machine code for kernels of the requested architecture."
    import glob
    import shutil
    import struct
    import tempfile

    tool = os.path.join(device_cuda_home(), "bin", "cuobjdump")
    work = tempfile.mkdtemp(prefix="tkv-sass-")
    try:
        with open(path, "rb") as fh:
            head = fh.read(4)
        if head == b"\x7fELF" and path.endswith(".cubin"):
            cubins = [path]
        else:
            src = os.path.join(work, os.path.basename(path))
            shutil.copyfile(path, src)
            subprocess.run([tool, "-xelf", "all", src], cwd=work, capture_output=True, check=True)
            cubins = sorted(glob.glob(os.path.join(work, f"*.sm_{arch}.cubin")))
        out: dict[str, bytes] = {}
        for cubin in cubins:
            data = open(cubin, "rb").read()
            (shoff,) = struct.unpack_from("<Q", data, 0x28)
            shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x3A)
            hdrs = [
                struct.unpack_from("<IIQQQQ", data, shoff + i * shentsize) for i in range(shnum)
            ]
            stroff = hdrs[shstrndx][4]
            for nm, _t, _f, _a, off, size in hdrs:
                end = data.index(b"\0", stroff + nm)
                sec = data[stroff + nm : end].decode()
                if sec.startswith(".text."):
                    out[sec[len(".text.") :]] = data[off : off + size]
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


@functools.cache
def launch_host():
    "Build the shared host-side launch pipelines for device-only kernel families."
    from tkv.kernels import _jit_common as jc

    here = os.path.dirname(os.path.abspath(__file__))
    prefill = os.path.join(here, "cuda", "prefill")
    with open(os.path.join(here, "_tkv_launch_adapter.cpp"), encoding="utf-8") as fh:
        cpp = fh.read()
    # load_inline gives a .cpp no optimization level, and this one is the
    # launch pipeline on every call: built as the extension's nvcc host pass is.
    # No contracted multiply-adds: the prefill choice compares float64 times,
    # and an Arm host would otherwise break a tie the other way.
    host = ["-O3", "-ffp-contract=off"]
    cflags = [*host, jc.TORCH_CUDA_CXX_FLAG, *jc.BINDING_CFLAGS]
    name = "tkv_launch_host"
    directory, roots = jc.plan_build(
        name, src_dirs=[here, prefill], sources={"main.cpp": cpp}, cflags=cflags
    )
    jc.require_jit_or_precompiled(
        name, "torch-free launch pipelines", "per torch build", directory=directory
    )
    jc.ensure_cuda_home()
    cuda_include = os.path.join(os.environ.get("CUDA_HOME", "/usr/local/cuda"), "include")
    with jc.build_lock(directory):
        return jc.load_extension(
            name=name,
            cpp_sources=[cpp],
            extra_include_paths=[*roots, cuda_include],
            extra_cuda_cflags=cflags,
            extra_cflags=host,
            build_directory=directory,
            with_cuda=True,
            verbose=False,
        )


def _family(name: str):
    "Return a family's launch pipeline from the shared host module."
    host = launch_host()
    return getattr(host, name, host)


def decode_host():
    "Return the decode launch pipeline."
    return _family("decode")


_VARIANTS: dict[tuple, object] = {}
_VARIANTS_LOCK = threading.Lock()


def decode_variant(path: str, *, alibi: bool, relbias: bool = False, entries=None):
    "Bind a decode fatbin as an object exposing the requested entry points."
    names = tuple(entries or ())
    key = (path, bool(alibi), bool(relbias), names)
    got = _VARIANTS.get(key)
    if got is not None:
        return got
    with _VARIANTS_LOCK:
        got = _VARIANTS.get(key)
        if got is None:
            host = decode_host()
            if not hasattr(host, "bind"):
                # A bake shard that does not own the pipeline gets a stub for
                # it; it names the variant and serves nothing.
                return types.SimpleNamespace(__file__=path)
            got = host.bind(path, bool(alibi), list(names), bool(relbias))
            _VARIANTS[key] = got
    return got


def prefill_host():
    """The int8 prefill's launch pipeline (cuda/prefill/_turbo_attn_int8_adapter.h)."""
    return _family("prefill")


_PREFILL_VARIANTS: dict[str, object] = {}


def prefill_variant(path: str):
    "Bind an int8 prefill fatbin as an in-process module stand-in."
    got = _PREFILL_VARIANTS.get(path)
    if got is not None:
        return got
    with _VARIANTS_LOCK:
        got = _PREFILL_VARIANTS.get(path)
        if got is None:
            from tkv.libtkv import bind_prefill_int8_variant

            got = bind_prefill_int8_variant(
                path, _lazy_module=lambda: prefill_host().bind(path)._module
            )
            if got is None:
                host = prefill_host()
                if not hasattr(host, "bind"):
                    return types.SimpleNamespace(__file__=path)
                got = host.bind(path)
            _PREFILL_VARIANTS[path] = got
    return got


def bf16_host():
    """The bf16 prefill's launch pipeline (cuda/prefill/_turbo_attn_bf16_adapter.h)."""
    return _family("bf16")


_BF16_VARIANTS: dict[str, object] = {}


def bf16_variant(path: str):
    "Bind a bf16 prefill fatbin as an in-process module stand-in."
    got = _BF16_VARIANTS.get(path)
    if got is not None:
        return got
    with _VARIANTS_LOCK:
        got = _BF16_VARIANTS.get(path)
        if got is None:
            from tkv.libtkv import bind_bf16_variant

            got = bind_bf16_variant(path, _lazy_module=lambda: bf16_host().bind(path)._module)
            if got is None:
                host = bf16_host()
                if not hasattr(host, "bind"):
                    return types.SimpleNamespace(__file__=path)
                got = host.bind(path)
            _BF16_VARIANTS[path] = got
    return got


def compress_store_host():
    """The fused compress-store's launch pipeline (_cuda_compress_store_adapter.h)."""
    return _family("compress_store")


_CS_VARIANTS: dict[str, object] = {}


def compress_store_variant(path: str):
    "Bind a compress-store fatbin as an in-process module stand-in."
    got = _CS_VARIANTS.get(path)
    if got is not None:
        return got
    with _VARIANTS_LOCK:
        got = _CS_VARIANTS.get(path)
        if got is None:
            host = compress_store_host()
            if not hasattr(host, "bind"):
                return types.SimpleNamespace(__file__=path)
            got = host.bind(path)
            _CS_VARIANTS[path] = got
    return got


def aux_host():
    "Return the auxiliary kernels' shared launch pipeline."
    return _family("aux")


_AUX_VARIANTS: dict[tuple[str, str], object] = {}


def aux_variant(kind: str, path: str):
    "Bind an auxiliary fatbin as an in-process module stand-in."
    key = (kind, path)
    got = _AUX_VARIANTS.get(key)
    if got is not None:
        return got
    with _VARIANTS_LOCK:
        got = _AUX_VARIANTS.get(key)
        if got is None:
            host = aux_host()
            if not hasattr(host, f"bind_{kind}"):
                # A bake shard that does not own the pipeline gets a stub for
                # it; it names the variant and serves nothing.
                return types.SimpleNamespace(__file__=path)
            got = getattr(host, f"bind_{kind}")(path)
            _AUX_VARIANTS[key] = got
    return got


def install_standin_binders(*, plan_hosts: bool) -> None:
    """Replace every family's variant binder by a stand-in that compiles and binds nothing.

    For a tool that walks the served kernel set without a GPU (the bake plan, the served-kernel
    compile, the SASS gate): each binder is ``(*args, **kwargs)``, so a build axis added to a
    family's binder reaches every such tool by construction, instead of failing the tool with an
    unexpected keyword at the first axis it did not list. ``plan_hosts`` also instantiates the
    family's launch pipeline, which a bake plans so the bake builds it for a TKV_NO_JIT boot.
    """
    families = (
        # binder name, the family's host, the position of the module path in its arguments
        ("decode_variant", decode_host, 0),
        ("prefill_variant", prefill_host, 0),
        ("bf16_variant", bf16_host, 0),
        ("aux_variant", aux_host, 1),
        ("compress_store_variant", compress_store_host, 0),
    )

    def standin(host, path_at):
        def bind(*args, **kwargs):
            if plan_hosts:
                host()
                return types.SimpleNamespace()
            return types.SimpleNamespace(__file__=args[path_at])

        return bind

    module = globals()
    for name, host, path_at in families:
        module[name] = standin(host, path_at)


def preload_bound_modules() -> int:
    "Preload kernels in all bound device modules on the current device; return the number loaded."
    with _VARIANTS_LOCK:
        bound = [
            *_VARIANTS.values(),
            *_PREFILL_VARIANTS.values(),
            *_BF16_VARIANTS.values(),
            *_CS_VARIANTS.values(),
            *_AUX_VARIANTS.values(),
        ]
    loaded = 0
    for module in bound:
        preload = getattr(module, "preload", None)
        if preload is not None:
            loaded += int(preload())
    return loaded
