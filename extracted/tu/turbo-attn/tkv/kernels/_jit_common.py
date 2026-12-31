# SPDX-License-Identifier: Apache-2.0
"Shared helpers for compiling and caching CUDA kernel modules."

from __future__ import annotations

import contextlib
import functools
import glob
import hashlib
import json
import logging
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
from importlib.metadata import version as distribution_version

from tkv.config import tkv_flags
from tkv.kernels._torch_cxx import _torch_cuda_cxx_flag

logger = logging.getLogger(__name__)

#: Flags for the pybind11 binding every tkv extension carries, applied to the
#: host AND the device compile. They reach no kernel code.
#:
#: pybind11 >= 3 gives each extension module its own internals managers
#: (``get_internals_pp_manager`` / ``get_local_internals_pp_manager`` in
#: ``pybind11/detail/internals.h``): function-local statics, private to the
#: module because pybind11's symbols are hidden. With
#: ``PYBIND11_HAS_SUBINTERPRETER_SUPPORT`` on, which pybind11 defaults to from
#: CPython 3.12, each manager holds two ``thread_specific_storage`` members,
#: so every module that initialises allocates pthread TSS keys. A module is
#: never unloaded, so the keys are never returned, and tkv loads one module
#: per kernel variant: a process that loads enough variants exhausts
#: ``PTHREAD_KEYS_MAX``, and the next key request anywhere fails as
#: ``thread_specific_storage constructor: could not initialize the TSS key!``
#: inside whichever op asked. tkv never runs in a subinterpreter, so the
#: support buys nothing. tests/kernels/test_extension_tss_keys.py measures the
#: per-module cost.
#:
#: Both compiles must agree: ``main.cpp`` and ``cuda.cu`` both instantiate the
#: inline managers, whose layout depends on the macro, and one ``.so`` holding
#: both layouts is an ODR violation.
BINDING_CFLAGS: tuple[str, ...] = ("-DPYBIND11_HAS_SUBINTERPRETER_SUPPORT=0",)


# Preserve older toolchains' flags and cache keys; 2.14 headers require C++20.
TORCH_CUDA_CXX_FLAG = _torch_cuda_cxx_flag(distribution_version("torch"))


# Reject uninitialised device reads, including self-initialised fused epilogue operands.
NVCC_DIAGNOSTIC_FLAGS = ("--diag-error=549",)


def with_nvcc_diagnostics(cflags) -> list[str]:
    "The nvcc flags with :data:`NVCC_DIAGNOSTIC_FLAGS` appended where absent."
    cflags = list(cflags or ())
    return cflags + [f for f in NVCC_DIAGNOSTIC_FLAGS if f not in cflags]


def load_extension(**kwargs):
    "Call ``load_inline`` with the required binding flags."
    cuda_cflags = list(kwargs.get("extra_cuda_cflags") or ())
    missing = [flag for flag in BINDING_CFLAGS if flag not in cuda_cflags]
    if missing:
        raise ValueError(
            f"extra_cuda_cflags lacks the binding flags {missing}; add *BINDING_CFLAGS "
            "to the flag list the build is planned with, not only to this call"
        )
    host_flags = list(kwargs.get("extra_cflags") or ())
    if TORCH_CUDA_CXX_FLAG in cuda_cflags:
        host_flags.append(TORCH_CUDA_CXX_FLAG)
    kwargs["extra_cflags"] = [*host_flags, *BINDING_CFLAGS]
    if kwargs.get("cuda_sources"):
        # Every nvcc build rejects reads before a value is set, keyed or not.
        kwargs["extra_cuda_cflags"] = with_nvcc_diagnostics(cuda_cflags)
    # Resolved per call so a test's monkeypatch of torch's function is seen.
    from torch.utils.cpp_extension import load_inline

    directory = kwargs.get("build_directory")
    if not directory:
        _note_build(kwargs["name"], "extension")
        return load_inline(**kwargs)
    # The directory plan_build names is keyed on everything compiled into the
    # module, so one that holds its .so is this build and is imported as it
    # is. A new build goes to a private directory and is renamed onto the key
    # once complete (tkv/kernels/_jit_publish.py).
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    name = kwargs["name"]
    if publish.published(directory, name):
        # A share-filling builder indexes what it took by content key under
        # its preprocessed key too (TKV_KERNEL_SHARE_PP_BACKFILL).
        share.pp_backfill(directory, name, kwargs)
    else:
        # The content key missed the share in plan_build. A build of the same
        # preprocessed text serves it (tkv/kernels/_jit_pp.py): an edit that
        # reaches no #if branch this variant compiles costs a copy.
        share.pp_fetch(directory, name, kwargs)
    if publish.published(directory, name):
        try:
            return publish.import_published(name, directory, kwargs.get("is_python_module", True))
        except Exception as exc:
            # Only a module copied from the fleet share is rebuilt on an
            # import failure: it passed its digest checks, so this is a binary
            # that does not load here, and building is the answer a miss gets.
            # A module this cache built itself raises as it always did.
            if not share.fetched(directory):
                raise
            logger.warning(
                "tkv kernel share: %s copied from the share does not import (%s); "
                "discarding the copy and building",
                name,
                exc,
            )
            share.forget_fetched(directory)
            shutil.rmtree(directory, ignore_errors=True)
            os.makedirs(directory, exist_ok=True)
    # Only the real compiler refuses: a plan's stubbed load_inline names the
    # module without building it.
    if getattr(load_inline, "__module__", "") == "torch.utils.cpp_extension":
        refuse_unresolved(name, list(kwargs.get("extra_cuda_cflags") or ()))
    _note_build(name, "extension")
    started = time.monotonic()
    module = publish.build_and_publish(
        lambda tmp: load_inline(**{**kwargs, "build_directory": tmp}), directory, name
    )
    share.note_build(name, directory, time.monotonic() - started)
    share.offer(directory, name)
    return module


def _cuda_home_candidates() -> list[str]:
    """Candidate CUDA toolkit dirs: the unversioned symlink, then any
    ``/usr/local/cuda-*`` install, newest version first."""
    versioned = sorted(glob.glob("/usr/local/cuda-*"), reverse=True)
    return ["/usr/local/cuda", *versioned]


def ensure_cuda_home() -> None:
    "Set ``CUDA_HOME`` to an existing CUDA toolkit directory if unset."
    if "CUDA_HOME" in os.environ:
        return
    for path in _cuda_home_candidates():
        if os.path.isdir(path):
            os.environ["CUDA_HOME"] = path
            return


# Suffixes nvcc can reach through ``-I``; nothing else belongs in a snapshot.
_INCLUDABLE_SUFFIXES = (".cuh", ".cu", ".h", ".hpp", ".inl", ".cc", ".cpp")


def _tree_files(src_dir: str, suffixes: tuple[str, ...]) -> list[tuple[str, str]]:
    """``(relpath, abspath)`` of every file under ``src_dir`` with a suffix."""
    found: list[tuple[str, str]] = []
    for root, dirs, names in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            if name.endswith(suffixes):
                abspath = os.path.join(root, name)
                found.append((os.path.relpath(abspath, src_dir), abspath))
    found.sort()
    return found


def _includable_files(src_dir: str) -> list[tuple[str, str]]:
    """``(relpath, abspath)`` of every nvcc-reachable file under ``src_dir``."""
    return _tree_files(src_dir, _INCLUDABLE_SUFFIXES)


def _content_digest(files: list[tuple[str, str]]) -> str:
    "Compute a digest of file names and contents."
    digest = hashlib.sha256()
    for rel, abspath in files:
        with open(abspath, "rb") as fh:
            blob = fh.read()
        digest.update(rel.encode())
        digest.update(b"\0")
        digest.update(str(len(blob)).encode())
        digest.update(b"\0")
        digest.update(blob)
    return digest.hexdigest()[:16]


_SNAPSHOT_DIR_NAME = "_tkv_include_snapshots"


def _snapshot_root() -> str:
    "Return the parent directory for include snapshots."
    env = os.environ.get("TORCH_EXTENSIONS_DIR")
    if env:
        root = os.path.join(env, _SNAPSHOT_DIR_NAME)
        os.makedirs(root, exist_ok=True)
        return root
    from torch.utils.cpp_extension import _get_build_directory

    return _get_build_directory(_SNAPSHOT_DIR_NAME, verbose=False)


@functools.cache
def stable_include_root(src_dir: str) -> str:
    "Return a content-addressed copy of ``src_dir`` for nvcc includes."
    files = _includable_files(src_dir)
    if not files:
        return src_dir
    staging = None
    try:
        root = _snapshot_root()
        target = os.path.join(root, _content_digest(files))
        stamp = os.path.join(target, ".complete")
        if os.path.isfile(stamp):
            # The stamp only says the copy once finished. Cache eviction that
            # works file by file (age- or size-capped runner hygiene) can
            # since have removed headers and left the stamp, and nvcc would
            # then fail on a missing include. Every expected file present is
            # cheap to check (one stat each) and makes the snapshot self-heal.
            if all(os.path.isfile(os.path.join(target, rel)) for rel, _ in files):
                return target
            logger.warning(
                "tkv: include snapshot %s is stamped complete but missing files "
                "(evicted?); re-staging it",
                target,
            )
            os.remove(stamp)
        # Stage then rename: no reader — a peer process, a peer thread —
        # may ever see a half-copied include root. ``mkdtemp`` is what
        # makes the staging directory exclusively this call's.
        staging = tempfile.mkdtemp(prefix=f"{os.path.basename(target)}.staging.", dir=root)
        # mkdtemp's 0700 would outlive the rename, and a cache copied by
        # another uid (a host pushing a container's cache) then carries the
        # snapshot as an empty directory. Its bytes are public source.
        os.chmod(staging, 0o755)
        for rel, abspath in files:
            dest = os.path.join(staging, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(abspath, dest)
        pathlib.Path(staging, ".complete").touch()
        # The stamp is what publishes a snapshot, so an unstamped target is
        # an abandoned partial copy nothing can have compiled against.
        if os.path.isdir(target) and not os.path.isfile(stamp):
            shutil.rmtree(target, ignore_errors=True)
        try:
            os.rename(staging, target)
        except OSError:
            # A peer published the same digest; the path is the content.
            shutil.rmtree(staging, ignore_errors=True)
            if not os.path.isfile(stamp):
                raise
        staging = None
        return target
    except Exception as exc:  # noqa: BLE001 — speed optimisation, never fatal
        logger.warning(
            "tkv: could not snapshot kernel headers from %s (%s); compiling "
            "against the checkout, so the nvcc command line no longer carries "
            "the header content and every kernel this generation has not "
            "already built rebuilds",
            src_dir,
            exc,
        )
        return src_dir
    finally:
        # An abandoned staging copy is invisible to every reader (only the
        # renamed, stamped target is ever returned) but it is the full
        # tree on disk, so it does not get to accumulate per failed call.
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)


def stable_include_paths(paths: list[str]) -> list[str]:
    "Return deduplicated stable include roots in input order."
    out: list[str] = []
    for path in paths:
        root = stable_include_root(path)
        if root not in out:
            out.append(root)
    return out


#: Parent of the per-generation extension trees. One level under
#: ``TORCH_EXTENSIONS_DIR``, so a generation is one ``rm -rf`` and so nothing
#: outside it (vLLM's and FlashInfer's own JIT modules live in the same root)
#: is ever in reach of a prune.
_GENERATION_DIR_NAME = "_tkv_gen"

_KERNELS_DIR = os.path.dirname(os.path.abspath(__file__))


#: The generation's own format. Bumped when what a generation digests
#: changes, so no directory named under the old meaning is ever read as one of
#: the new.
_GENERATION_SCHEMA = "tkv-gen/2"


@functools.cache
def kernel_generation() -> str:
    "Return the generation identifier for the current toolchain."
    return generation_for_toolchain(_toolchain_identity())


def generation_for_toolchain(toolchain: str) -> str:
    "Return the generation identifier for ``toolchain``."
    digest = hashlib.sha256()
    digest.update(_GENERATION_SCHEMA.encode())
    digest.update(b"\0")
    digest.update(toolchain.encode())
    digest.update(b"\0")
    digest.update(repr(BINDING_CFLAGS).encode())
    return digest.hexdigest()[:16]


@functools.cache
def tree_generation() -> str:
    "Return a digest identifying the kernel include tree and toolchain."
    files = _includable_files(_KERNELS_DIR)
    # An empty tree means the package was not laid out as expected; a fixed
    # token keeps every module in one generation rather than inventing one
    # per process.
    if not files:
        return "unkeyed"
    digest = hashlib.sha256()
    digest.update(_content_digest(files).encode())
    digest.update(b"\0")
    digest.update(_toolchain_identity().encode())
    digest.update(b"\0")
    digest.update(repr(BINDING_CFLAGS).encode())
    return digest.hexdigest()[:16]


def _torch_identity() -> str:
    """The toolchain identity after nvcc's line: torch, its CUDA build, the CPython ABI, the host.

    A module built here is a CPython extension, so the interpreter's ABI is part
    of what it was compiled against: a cp312 ``.so`` does not import on 3.14
    (``undefined symbol: _PyThreadState_UncheckedGet``). Without it, two
    interpreters on one torch shared a generation, and a share or store entry
    built by one was served to the other. The tag is machine-independent
    (``cpython-314``, ``cpython-314t`` free-threaded), so a cross-arch bake keys
    its target the same way the target does; the machine is the host suffix.
    """
    try:
        import torch

        torch_line = f"torch {torch.__version__} cuda {torch.version.cuda}"
    except ImportError:
        torch_line = "torch:none"
    return f"{torch_line} py {python_abi()}{_host_identity()}"


def python_abi() -> str:
    """This interpreter's extension ABI, without the machine: ``cpython-314``, ``cpython-314t``."""
    return f"{sys.implementation.cache_tag}{sys.abiflags}"


def _nvcc_path() -> str:
    ensure_cuda_home()
    return os.path.join(os.environ.get("CUDA_HOME", "/usr/local/cuda"), "bin", "nvcc")


@functools.cache
def _nvcc_release_line() -> tuple[str | None, str]:
    """nvcc's release line for the identity, or ``(None, why it is unknown)``.

    A failed probe falls back to the release recorded beside existing builds
    of this torch (tkv/kernels/_nvcc_release.py, ``resolve``).
    """
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _nvcc_release

    tail = _torch_identity()

    def release_of(generation: str, record: str) -> str | None:
        nvcc_line, sep, rest = record.partition("|")
        if not sep or rest != tail or generation.startswith("dev-"):
            return None
        return nvcc_line if generation_for_toolchain(record) == generation else None

    return _nvcc_release.resolve(
        _nvcc_path(),
        lambda: _nvcc_release.recorded(publish.TOOLCHAIN_FILE, release_of),
        "jit",
    )


@functools.cache
def _toolchain_identity() -> str:
    """nvcc's release line plus torch's version and CUDA build, as one string.

    A host without nvcc or torch names the missing piece, so it still yields a
    stable key (it cannot compile anyway). A present nvcc whose release cannot
    be read, from a probe or a store's record, raises
    :class:`tkv.kernels._nvcc_release.NvccReleaseUnknown` naming the failure.
    """
    line, reason = _nvcc_release_line()
    if line is None:
        from tkv.kernels import _nvcc_release

        raise _nvcc_release.refusal(_nvcc_path(), reason, "jit", "CUDA_HOME")
    return f"{line}|{_torch_identity()}"


def _host_identity() -> str:
    "Return the host identity suffix for the target machine."
    import platform

    machine = (tkv_flags().target_machine or platform.machine()).lower()
    if machine in ("x86_64", "amd64", ""):
        return ""
    return f"|host {'aarch64' if machine == 'arm64' else machine}"


@contextlib.contextmanager
def build_lock(directory: str):
    "Hold an exclusive lock for builds using ``directory``."
    import fcntl

    # A published build is only read: nothing to serialise, and its root may
    # be read-only (the baked root, TKV_BAKED_KERNEL_DIR).
    if os.path.isdir(directory) and any(
        n.endswith((".so", ".fatbin")) for n in os.listdir(directory)
    ):
        yield
        return
    path = directory.rstrip(os.sep) + ".build.flock"
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


#: Stamp naming which generation owns a flat (unkeyed) build directory, and
#: therefore built what is in it.
#:
#: The NAME moved when that second half became true. The previous scheme
#: wrote the stamp on ADOPTING a populated directory, so a stamp under the
#: old name claims a generation for artefacts that generation never built --
#: it cannot be read as attribution, and a volume carrying one is exactly the
#: volume that needs re-deciding.
_OWNER_STAMP = ".tkv-generation"

#: The superseded stamp, read by nothing. Listed below so that a slot holding
#: only it still counts as empty: it is a claim, not a build product.
_SUPERSEDED_OWNER_STAMP = ".tkv-gen"

#: Entries that do not make a flat slot populated: the stamps, and torch's
#: own FileBaton lock, which an interrupted build leaves behind and which
#: says nothing about what was compiled.
_NON_ARTEFACT_ENTRIES = frozenset({_OWNER_STAMP, _SUPERSEDED_OWNER_STAMP, "lock"})

#: Flat slots already reported as passed over, so the warning is one line per
#: directory rather than one per dispatch.
_passed_over_slots: set[str] = set()


def _slot_holds_artefacts(directory: str) -> bool:
    "Return whether ``directory`` contains build artifacts."
    try:
        return any(name not in _NON_ARTEFACT_ENTRIES for name in os.listdir(directory))
    except FileNotFoundError:
        return False
    except OSError:
        # Cannot tell what is in it, so cannot claim it.
        return True


def _warn_passed_over(flat: str, generation: str) -> None:
    "Warn about a populated flat slot that this revision skips."
    if flat in _passed_over_slots:
        return
    _passed_over_slots.add(flat)
    logger.warning(
        "tkv: %s holds a build that cannot be attributed to the present "
        "kernel sources; building under %s/%s instead. Delete it once no "
        "older deployment reads this cache.",
        flat,
        _GENERATION_DIR_NAME,
        generation,
    )


def _ext_root() -> str:
    """The directory torch builds extensions under, per torch's own rule."""
    from torch.utils.cpp_extension import _get_build_directory

    return os.path.dirname(_get_build_directory(_GENERATION_DIR_NAME, verbose=False))


def _resolve_build_dir(module_name: str) -> tuple[str, bool]:
    "Return the build path and whether it uses the flat slot."
    root = _ext_root()
    flat = os.path.join(root, module_name)
    generation = tree_generation()
    try:
        with open(os.path.join(flat, _OWNER_STAMP)) as fh:
            owner = fh.read().strip()
    except OSError:
        owner = ""
    if owner == generation:
        return flat, True
    if not owner:
        if not _slot_holds_artefacts(flat):
            return flat, True
        _warn_passed_over(flat, generation)
    return os.path.join(root, _GENERATION_DIR_NAME, generation, module_name), False


def build_dir(module_name: str) -> str:
    "Create and return the build directory for ``module_name``."
    directory, is_flat = _resolve_build_dir(module_name)
    os.makedirs(directory, exist_ok=True)
    if is_flat:
        # Claim the flat slot for this generation, which _resolve_build_dir
        # only ever returns when the claim is true of its contents. A stamp
        # is therefore attribution, and a later run may read it as such.
        # Best-effort: a peer at another generation may win the race, and it
        # then simply builds in its own tree.
        try:
            stamp = os.path.join(directory, _OWNER_STAMP)
            if not os.path.isfile(stamp):
                with open(stamp, "w") as fh:
                    fh.write(tree_generation())
        except OSError:
            pass
    return directory


#: Per-module index of "what this artefact was built from", so a later run
#: can tell whether THIS extension's inputs moved rather than whether any
#: file in the tree did.
#: ``_v2`` since build directories became content-keyed: a record from before
#: can name a shared directory another build has since rebuilt in, so none of
#: them is read.
_CLOSURE_DIR_NAME = "_tkv_closure_v2"

#: The directory :func:`plan_build` last named for each module in this
#: process, which is where it was built or found. :func:`artifact_id` and
#: :func:`on_disk` look there first.
_PLANNED_DIRS: dict[str, str] = {}

#: Generation (toolchain identity) each planned module was keyed under, for
#: ``commit_build`` to stamp on the record it writes.
_PLANNED_GENERATIONS: dict[str, str] = {}

#: Every build :func:`plan_build` named in this process, as
#: ``<generation>/<name>-<content key>-<arch tag>``: the path of its published
#: directory under ``_tkv_gen``. The bake manifest is this set for the served
#: selector (tkv/kernels/bake_manifest.py).
PLANNED_BUILDS: set[str] = set()

#: Records kept per module. A record is one (closure, sources, flags) state
#: with the directory that holds its artefact; more than a handful means the
#: sources are churning and the oldest are dead weight.
_CLOSURE_RECORDS_MAX = 4


@functools.cache
def _file_digest(path: str) -> str | None:
    "Return a file's content digest, or ``None`` if unreadable."
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:16]
    except OSError:
        return None


def _text_digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _ninja_recorded_deps(directory: str) -> list[str] | None:
    "Return the absolute paths in ninja's recorded dependency closure, or ``None`` if unknown."
    import subprocess

    try:
        out = subprocess.run(
            ["ninja", "-t", "deps"],
            cwd=directory,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    deps: list[str] = []
    saw_header = False
    for line in out.stdout.splitlines():
        if not line.startswith(" "):
            # "<output>: #deps N, deps mtime M (VALID|STALE)"
            if ": #deps" not in line:
                continue
            if "(VALID)" not in line:
                # A STALE entry describes a build that ninja itself distrusts.
                return None
            saw_header = True
            continue
        dep = line.strip()
        if dep:
            deps.append(dep)
    if not saw_header:
        return None
    return deps


def _closure_index_path(module_name: str) -> str:
    root = os.path.join(_ext_root(), _CLOSURE_DIR_NAME)
    os.makedirs(root, exist_ok=True)
    return os.path.join(root, f"{module_name}.json")


def _load_records(module_name: str) -> list[dict]:
    try:
        with open(_closure_index_path(module_name)) as fh:
            records = json.load(fh)
    except (OSError, ValueError):
        return []
    return records if isinstance(records, list) else []


def _record_matches(
    record: dict, sources: dict[str, str], cflags: list[str], generation: str
) -> bool:
    "Return whether the recorded build inputs still match."
    try:
        if record.get("generation") != generation:
            return False
        if list(record.get("cflags", [])) != list(cflags):
            return False
        if record.get("sources") != {k: _text_digest(v) for k, v in sources.items()}:
            return False
        directory = record.get("dir")
        if not directory or not os.path.isdir(directory):
            return False
        roots = list(record.get("roots", []))
        for root in roots:
            if not os.path.isdir(root):
                return False
        closure = record.get("closure")
        if not isinstance(closure, list):
            return False
        # An EMPTY closure is a real state, not a failure: a module that
        # includes nothing from our tree (a launcher that composes its whole
        # .cu in python) legitimately has one, and its inputs are then the
        # generated sources and flags already checked above. The failure case
        # is distinguished earlier -- _ninja_recorded_deps returns None, and
        # commit_build then records nothing at all.
        for entry in closure:
            src_dir, rel, recorded = entry
            if _file_digest(os.path.join(src_dir, rel)) != recorded:
                return False
            # The roots are what nvcc will read, so they must still hold the
            # closure, not merely exist. A cache copied file by file between
            # hosts (the kv-ablation ladder's kernel-cache share) carries a
            # directory it could not read as an EMPTY directory, and the
            # record that names it as a valid one. Read uncached: a root's
            # bytes are immutable, but whether they are still there is not.
            if not any(_file_digest.__wrapped__(os.path.join(r, rel)) == recorded for r in roots):
                return False
    except Exception:  # noqa: BLE001 -- an unreadable record is a rebuild
        return False
    return True


def _mark_used(directory: str) -> None:
    "Mark a build directory as used, best-effort."
    try:
        os.utime(directory, None)
    except OSError:
        pass


def plan_build(
    module_name: str,
    *,
    src_dirs: list[str],
    sources: dict[str, str],
    cflags: list[str],
    generation: str | None = None,
    baked_generations=None,
) -> tuple[str, list[str]]:
    "Return the build directory and include paths for this module."
    from tkv.kernels import _jit_publish as publish

    # A device-only module (tkv/kernels/_devmod.py) passes its own generation,
    # which digests nvcc and not torch, and how to find its baked generations.
    generation = generation or kernel_generation()
    _PLANNED_GENERATIONS[module_name] = generation
    key = publish.content_key(
        generation=generation, sources=sources, cflags=cflags, src_dirs=src_dirs
    )
    archs = publish.arch_set(cflags)
    PLANNED_BUILDS.add(f"{generation}/{module_name}-{key}-{publish._arch_tag(archs)}")

    # The image's baked root first. It is read-only and outside the writable
    # extension dir, so a cache volume mounted over that dir -- the usual way
    # to keep caches across container runs -- cannot hide the bake, and a
    # build found here is imported as it is (tkv/kernels/_jit_publish.py).
    def key_for(gen: str) -> str:
        return publish.content_key(
            generation=gen, sources=sources, cflags=cflags, src_dirs=src_dirs
        )

    baked = publish.baked_dir(module_name, archs, key_for, generations=baked_generations)
    from tkv.kernels import kernel_tiers

    if baked is not None:
        kernel_tiers.record("baked", module_name)
        _PLANNED_DIRS[module_name] = baked
        return baked, stable_include_paths(src_dirs)
    for record in _load_records(module_name):
        if _record_matches(record, sources, cflags, generation):
            directory = record["dir"]
            os.makedirs(directory, exist_ok=True)
            if publish.published(directory, module_name):
                kernel_tiers.record("local", module_name)
                _offer_local_hit(
                    directory, module_name, key, generation, archs, sources, cflags, src_dirs
                )
            _mark_used(directory)
            _PLANNED_DIRS[module_name] = directory
            return directory, list(record["roots"])
    # Keyed on every input compiled into the module (tkv/kernels/_jit_publish.py),
    # so builds that differ in anything -- the binding stub, a define, a flag,
    # an included header -- never share a directory.
    parent = os.path.join(_ext_root(), _GENERATION_DIR_NAME, generation)
    directory = publish.keyed_dir(parent, module_name, key, archs)
    os.makedirs(directory, exist_ok=True)
    _mark_used(directory)
    _PLANNED_DIRS[module_name] = directory
    include_paths = stable_include_paths(src_dirs)
    # The fleet share (TKV_KERNEL_SHARE_DIR), consulted only for a module this
    # cache has not built: an entry is copied into `directory` after its
    # provenance checks, and anything less is a miss that builds here
    # (tkv/kernels/_jit_share.py). The plan is kept so a build here can be
    # re-keyed and offered back afterwards.
    from tkv.kernels import _jit_share as share

    plan = share.Plan(
        module_name=module_name,
        key=key,
        generation=generation,
        archs=archs,
        sources=dict(sources),
        cflags=tuple(cflags),
        include_paths=tuple(include_paths),
        n_src_dirs=len(src_dirs),
    )
    share.remember(directory, plan)
    if publish.published(directory, module_name):
        kernel_tiers.record("local", module_name)
        # Built by an earlier process, which may have had no share to publish
        # to: offered now, off the load path (tkv/kernels/_jit_share_local.py).
        from tkv.kernels import _jit_share_local

        _jit_share_local.offer_local_hit(directory, plan)
    elif not share.fetch(directory, plan):
        # Then the kernel object store (TKV_KERNEL_STORE_URL), by key, checked
        # against a signed release manifest (tkv/kernels/_kernel_store.py).
        # It may answer from another generation it accepts, in that one's slot.
        from tkv.kernels import _kernel_store as store

        found = store.fetch(directory, plan, key_for=key_for)
        if found is not None and found != directory:
            _PLANNED_DIRS[module_name] = found
            directory = found
    return directory, include_paths


def _offer_local_hit(directory, module_name, key, generation, archs, sources, cflags, src_dirs):
    """Offer a closure-record hit to the share, keyed as plan_build keys it.

    The include roots are the checkout's, so the offer's re-key reads what the
    key was just computed from.
    """
    from tkv.kernels import _jit_share as share
    from tkv.kernels import _jit_share_local

    _jit_share_local.offer_local_hit(
        directory,
        share.Plan(
            module_name=module_name,
            key=key,
            generation=generation,
            archs=archs,
            sources=dict(sources),
            cflags=tuple(cflags),
            include_paths=tuple(src_dirs),
            n_src_dirs=len(src_dirs),
        ),
    )


def commit_build(
    module_name: str,
    directory: str,
    include_paths: list[str],
    *,
    src_dirs: list[str],
    sources: dict[str, str],
    cflags: list[str],
) -> None:
    "Record the build's dependencies and inputs for future reuse."
    try:
        deps = _ninja_recorded_deps(directory)
        if not deps:
            return
        # Map each dep back to the checkout it came from. A snapshot root and
        # its source dir hold the same relative tree, so the digest is taken
        # from the CHECKOUT -- the thing that will move next time -- not from
        # the immutable copy nvcc actually read.
        pairs = list(zip(include_paths, src_dirs, strict=False))
        closure: list[list[str]] = []
        for dep in deps:
            for root, src_dir in pairs:
                if dep.startswith(root + os.sep):
                    rel = os.path.relpath(dep, root)
                    digest = _file_digest(os.path.join(src_dir, rel))
                    if digest is None:
                        # In the snapshot but not the checkout: the mapping is
                        # not sound, so record nothing and stay conservative.
                        return
                    closure.append([src_dir, rel, digest])
                    break
        record = {
            "dir": directory,
            "generation": _PLANNED_GENERATIONS.get(module_name) or kernel_generation(),
            "roots": list(include_paths),
            "closure": closure,
            "sources": {k: _text_digest(v) for k, v in sources.items()},
            "cflags": list(cflags),
        }
        records = [r for r in _load_records(module_name) if r.get("dir") != directory]
        records.insert(0, record)
        del records[_CLOSURE_RECORDS_MAX:]
        path = _closure_index_path(module_name)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w") as fh:
            json.dump(records, fh)
        os.replace(tmp, path)
    except Exception:  # noqa: BLE001 -- recording is an optimisation
        logger.debug("tkv: could not record the include closure for %s", module_name)


def _parse_arch_env(arch_env: str) -> list[str]:
    "Parse a CUDA architecture-list string into digit strings."
    return [
        a.strip().split("+")[0].replace(".", "")
        for a in arch_env.replace(";", " ").split()
        if a.strip()
    ]


def resolve_archs() -> list[str]:
    "Return target SM architectures as digit strings."
    import torch

    # Explicit build-arch override always wins (single- or multi-arch).
    from tkv.config import tkv_flags

    build_arch = tkv_flags().build_arch
    if build_arch:
        return _parse_arch_env(build_arch)

    # Runtime with a live GPU: narrow to the running device capability and
    # IGNORE any inherited multi-arch TORCH_CUDA_ARCH_LIST. Only one local
    # GPU ever runs these kernels — extra -gencode targets are wasted nvcc.
    try:
        if torch.cuda.is_available():
            cap = torch.cuda.get_device_capability()
            return [f"{cap[0]}{cap[1]}"]
    except Exception:
        pass

    # Device-less image-build path: honour the env arch-list so a
    # multi-arch fat binary can be baked with no GPU present.
    arch_env = os.environ.get("TORCH_CUDA_ARCH_LIST", "").strip()
    if arch_env:
        return _parse_arch_env(arch_env)

    # Last resort (no GPU, no env): let torch raise its own clear error.
    cap = torch.cuda.get_device_capability()
    return [f"{cap[0]}{cap[1]}"]


def gencode_flags() -> list[str]:
    "Return nvcc ``-gencode`` flags for the resolved architectures."
    flags: list[str] = []
    for arch in resolve_archs():
        flags += ["-gencode", f"arch=compute_{arch},code=sm_{arch}"]
    return flags


def on_disk(cache_name: str, directory: str | None = None) -> bool:
    "Return whether the module artifact exists in its build directory."
    if directory is None:
        directory = _PLANNED_DIRS.get(cache_name)
    if directory is None:
        try:
            directory = build_dir(cache_name)
        except Exception:
            return False
    if not os.path.isdir(directory):
        return False
    from tkv.kernels import _jit_publish as publish

    return publish.artifact(directory, cache_name) is not None


def _elf_section(data: bytes, want: str) -> bytes | None:
    """Return one section's bytes from a 64-bit little-endian ELF."""
    import struct

    if data[:5] != b"\x7fELF\x02":
        return None
    (e_shoff,) = struct.unpack_from("<Q", data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 0x3A)

    def hdr(i):
        off = e_shoff + i * e_shentsize
        name, _t, _f, _a, s_off, s_size = struct.unpack_from("<IIQQQQ", data, off)
        return name, s_off, s_size

    _, stroff, _ = hdr(e_shstrndx)
    for i in range(e_shnum):
        nm, s_off, s_size = hdr(i)
        end = data.index(b"\0", stroff + nm)
        if data[stroff + nm : end].decode() == want:
            return data[s_off : s_off + s_size]
    return None


def artifact_id(cache_name: str) -> str | None:
    "Return the identity of a built kernel module's CUDA machine code, or ``None`` if unavailable."
    try:
        name = built_module_name(cache_name)
        so = os.path.join(_PLANNED_DIRS.get(name) or build_dir(name), f"{name}.so")
        fatbin = _elf_section(open(so, "rb").read(), ".nv_fatbin")
        if not fatbin:
            return None
        import hashlib

        return hashlib.sha256(fatbin).hexdigest()[:16]
    except Exception:
        return None


def _append_line(path: str, line: str) -> None:
    "Append one line to a file using a single append write, best-effort."
    try:
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)
        try:
            os.write(fd, (line + "\n").encode())
        finally:
            os.close(fd)
    except OSError:
        logger.debug("tkv: could not append to %s", path, exc_info=True)


#: ``cache_name`` -> ``(kernel_label, params_repr)`` of the latest guard call.
_BUILD_LABELS: dict[str, tuple[str, str]] = {}


def _note_build(name: str, kind: str) -> None:
    from tkv.kernels.jit_events import note_jit_build

    label, params = _BUILD_LABELS.get(name, (name, ""))
    note_jit_build(name, label, params, kind=kind)


def require_jit_or_precompiled(
    cache_name: str,
    kernel_label: str,
    params_repr: str,
    *,
    directory: str,
) -> None:
    "Raise if JIT is disabled and the kernel is not pre-built."
    flags = tkv_flags()
    hit = on_disk(cache_name, directory)
    # Named for the build event the compile that may follow reports
    # (tkv/kernels/jit_events.py); load_extension knows only the module name.
    _BUILD_LABELS[cache_name] = (kernel_label, params_repr)
    if flags.jit_request_log:
        _append_line(flags.jit_request_log, cache_name)
    if not flags.no_jit or hit:
        return
    if flags.jit_miss_log:
        _append_line(flags.jit_miss_log, f"{cache_name}\t{kernel_label}\t{params_repr}")
        return
    from tkv.kernels import _kernel_store as store

    stored = store.miss_reason(directory) if store.configured() else None
    from tkv.kernels import kernel_tiers

    kernel_tiers.record("refused", cache_name)
    # The refusal leads: the store is only the last source before a compile,
    # and its miss is why that source did not cover the module, not why the
    # boot stopped.
    raise RuntimeError(
        f"TKV_NO_JIT=1 set but {kernel_label} not pre-cached: "
        f"{params_repr} (cache_name={cache_name}). The precompile bake "
        f"for THIS serving config (TKV_BITS / calibration bundle "
        f"allocation, TP, spec-tokens, recent ring) never ran against this "
        f"kernel cache — if the cache volume persists across deployments, an "
        f"older config's precompile marker may have satisfied "
        f"precompile-entrypoint.sh. Re-run `python -m "
        f"tkv.kernels.precompile --model <model>` with this config's "
        f"env, or set TKV_NO_JIT=0 to JIT on demand."
        + (f" Kernel store: {stored}." if stored else "")
    )


#: ``TKV_JIT_LINEINFO`` snapshot. Module-scope like the launchers'
#: ``_PREFETCH_ENABLED`` / ``_VEC_DEQUANT_ENABLED``: a per-call
#: ``tkv_flags()`` costs a full registry re-parse and every kernel
#: dispatch reaches ``compile_kernel`` before its cache hit.
_JIT_LINEINFO: bool = tkv_flags().jit_lineinfo


def built_module_name(cache_name: str) -> str:
    "Return the on-disk module name for the current JIT flags."
    return f"{cache_name}_li" if _JIT_LINEINFO else cache_name


def require_nvcc_header_deps() -> None:
    "Raise if nvcc header dependency generation is disabled."
    if os.environ.get("TORCH_EXTENSION_SKIP_NVCC_GEN_DEPENDENCIES", "0") == "1":
        raise RuntimeError(
            "TORCH_EXTENSION_SKIP_NVCC_GEN_DEPENDENCIES=1 disables ninja "
            "header-dependency tracking for tkv CUDA kernels: an edit to a "
            "included .cuh would silently reuse the previously built .so. "
            "Unset it, or wipe TORCH_EXTENSIONS_DIR between edits."
        )


@functools.cache
def _split_compile_cflags() -> tuple[str, ...]:
    """Return ``--split-compile=0`` when the active nvcc is CUDA 12.8+."""
    from tkv.config import tkv_flags

    env = tkv_flags().nvcc_split_compile.lower()
    if env in ("0", "false", "no", "off"):
        return ()
    from tkv.kernels import _devmod, _nvcc_release

    try:
        rel = _devmod.device_toolchain()
    except Exception:
        return ()
    if not _nvcc_release.supports_split_compile(rel):
        return ()
    threads = env if env.isdigit() else "0"
    return (f"--split-compile={threads}",)


def kernel_cflags(
    defines: dict, derived_defines: dict | None = None, *, torch_extension: bool = False
) -> tuple[list[str], list[str]]:
    "Return compiler flags for identifying and building a kernel variant."
    from tkv.kernels._smem_budget import gencode_archs, smem_optin_cflags

    gencode = gencode_flags()
    extra_cuda_cflags = ["-O3", "--use_fast_math", *NVCC_DIAGNOSTIC_FLAGS, *gencode]
    # The SMEM tier is a compile-time constant of the shape code the host and
    # the kernel share, so it follows the -gencode archs into the flags.
    extra_cuda_cflags += smem_optin_cflags(gencode_archs(gencode))
    standard = TORCH_CUDA_CXX_FLAG if torch_extension else "-std=c++17"
    extra_cuda_cflags += [standard, *BINDING_CFLAGS]
    if _JIT_LINEINFO:
        extra_cuda_cflags.append("-lineinfo")
    for k, v in defines.items():
        if isinstance(v, bool):
            v = int(v)
        extra_cuda_cflags.append(f"-D{k}={v}")
    key_cflags = list(extra_cuda_cflags)
    build_cflags = [*extra_cuda_cflags, *_split_compile_cflags()]
    for k, (rule, value) in (derived_defines or {}).items():
        key_cflags.append(f"-D{k}=@{rule}")
        if value is None:
            build_cflags.append(f"-D{k}=@{rule}")
        elif int(value) > 0:
            build_cflags.append(f"-D{k}={int(value)}")
    return key_cflags, build_cflags


def unresolved_derived(cflags: list[str]) -> list[str]:

    return [f[2:].split("=", 1)[0] for f in cflags if f.startswith("-D") and "=@" in f]


def refuse_unresolved(module_name: str, cflags: list[str]) -> None:
    "Raise if ``module_name`` has unresolved derived defines."
    missing = unresolved_derived(cflags)
    if missing:
        raise RuntimeError(
            f"tkv: refusing to compile {module_name}: derived define(s) {missing} have no "
            "value here (a ring build's hint needs its ring-free sibling's binary). "
            "Its key names the define by rule, so a build without the value would "
            "publish different bytes under the same key."
        )


_MODULE_CACHE_LOCK = threading.RLock()


def compile_kernel(
    *,
    cu_path: str,
    cpp_header: str,
    exported_functions: list,
    cache_name: str,
    defines: dict,
    cache_dict: dict,
    key,
    kernel_label: str,
    params_repr: str,
    extra_include_paths: list[str] | None = None,
    derived_defines: dict | None = None,
    device_variant=None,
):
    "Compile or retrieve a tkv CUDA kernel module."

    # `-lineinfo` is codegen-neutral but changes the .so, so the cache name
    # (and the in-memory key) must diverge or a plain build is served for a
    # lineinfo request and ncu reports "No source files were imported".
    # Read at import, NOT here: `tkv_flags()` re-parses the whole registry
    # from os.environ, and this function is on the per-dispatch path ahead
    # of the in-memory cache hit.
    lineinfo = _JIT_LINEINFO
    variant_name = cache_name
    cache_name = built_module_name(cache_name)
    if lineinfo:
        key = (*key, "li") if isinstance(key, tuple) else (key, "li")

    if device_variant is not None:
        # Its own entry: the in-process build of the same request is another
        # module (suffixed, as the lineinfo build's key is).
        key = (*key, "devmod") if isinstance(key, tuple) else (key, "devmod")
    with _MODULE_CACHE_LOCK:
        if key in cache_dict:
            return cache_dict[key]

    if device_variant is not None:
        from tkv.kernels import _devmod

        path = _devmod.compile_device_kernel(
            cu_path=cu_path,
            cpp_header=cpp_header,
            exported_functions=list(exported_functions),
            cache_name=variant_name,
            defines=defines,
            kernel_label=kernel_label,
            params_repr=params_repr,
            extra_include_paths=extra_include_paths,
            derived_defines=derived_defines,
        )
        if not os.path.isfile(path):
            # A planned build compiled nothing here (a bake plan, another
            # shard's module): the empty stand-in load_inline's stub returns,
            # with no file for anything to read a binary off.
            import types

            return types.SimpleNamespace()
        mod = device_variant(path)
        with _MODULE_CACHE_LOCK:
            cache_dict[key] = mod
        return mod

    require_nvcc_header_deps()

    from tkv.kernels._jit_baton import install_bounded_jit_baton

    with open(cu_path) as f:
        cuda_source = f.read()

    key_cflags, build_cflags = kernel_cflags(defines, derived_defines, torch_extension=True)

    # Include roots must be content-addressed, never the checkout; see
    # stable_include_root.
    src_dirs = [os.path.dirname(cu_path)]
    if extra_include_paths:
        src_dirs.extend(extra_include_paths)
    src_dirs = list(dict.fromkeys(src_dirs))

    # Where to build and what to compile against. `plan_build` hands back the
    # directory and include roots a previous build of THIS module used, when
    # every file it actually read is byte-identical; otherwise the whole-tree
    # answer. See plan_build.
    # `functions` is an input too: load_inline composes main.cpp from
    # cpp_sources PLUS generated pybind11 bindings for it, so a change there
    # moves the compiled text while cpp_header does not.
    sources = {
        "cuda.cu": cuda_source,
        "main.cpp": cpp_header,
        "functions": repr(list(exported_functions)),
    }
    directory, include_paths = plan_build(
        cache_name, src_dirs=src_dirs, sources=sources, cflags=key_cflags
    )
    require_jit_or_precompiled(cache_name, kernel_label, params_repr, directory=directory)
    install_bounded_jit_baton()

    with build_lock(directory):
        mod = load_extension(
            name=cache_name,
            cpp_sources=[cpp_header],
            cuda_sources=[cuda_source],
            functions=exported_functions,
            extra_include_paths=include_paths,
            extra_cuda_cflags=build_cflags,
            build_directory=directory,
            verbose=False,
        )
        with _MODULE_CACHE_LOCK:
            cache_dict[key] = mod
        commit_build(
            cache_name,
            directory,
            include_paths,
            src_dirs=src_dirs,
            sources=sources,
            cflags=key_cflags,
        )
    from tkv.kernels._jit_recipe import record_kernel

    record_kernel(
        cu_path=cu_path,
        cpp_header=cpp_header,
        exported_functions=list(exported_functions),
        cache_name=variant_name,
        defines=defines,
        kernel_label=kernel_label,
        params_repr=params_repr,
        extra_include_paths=extra_include_paths,
        derived_defines=derived_defines,
        in_process=True,
    )
    return mod
