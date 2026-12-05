# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Content-keyed build directories and atomic publication of compiled builds."

from __future__ import annotations

import functools
import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import time

logger = logging.getLogger(__name__)

#: Characters of the content key kept in a directory name.
_KEY_LEN = 16


@functools.cache
def _tree_digest(src_dir: str) -> str:
    "Digest includable files under a source directory."
    from tkv.kernels._jit_common import _content_digest, _includable_files

    return _content_digest(_includable_files(src_dir))


# One ``#include`` directive: a quoted name, an angle name, or anything else
# (a macro, ``include_next``), which cannot be resolved without preprocessing.
_INCLUDE_RE = re.compile(
    rb'^[ \t]*#[ \t]*include(?:[ \t]*"([^"\n]+)"|[ \t]*<([^>\n]+)>|(.*))', re.M
)

#: ``(realpath, mtime_ns, size, ino) -> (sha256 of the bytes, include directives)``.
_SCANNED: dict[tuple, tuple[str, list[tuple[str, str]]]] = {}


class _Unresolvable(Exception):
    """An include the scan cannot name, or one that leaves every ``-I`` root."""


def _directives(text: bytes) -> list[tuple[str, str]]:
    """``(kind, name)`` per ``#include`` in ``text``; kind ``"`` or ``<``."""
    out: list[tuple[str, str]] = []
    for quoted, angled, other in _INCLUDE_RE.findall(text):
        if quoted:
            out.append(('"', quoted.decode(errors="surrogateescape").strip()))
        elif angled:
            out.append(("<", angled.decode(errors="surrogateescape").strip()))
        else:
            raise _Unresolvable(other.decode(errors="replace").strip() or "#include")
    return out


def _scan(path: str, fresh: bool = False) -> tuple[str, list[tuple[str, str]]]:
    st = os.stat(path)
    memo = (path, st.st_mtime_ns, st.st_size, st.st_ino)
    hit = None if fresh else _SCANNED.get(memo)
    if hit is None:
        with open(path, "rb") as fh:
            blob = fh.read()
        hit = (hashlib.sha256(blob).hexdigest(), _directives(blob))
        _SCANNED[memo] = hit
    return hit


def _include_closure(
    texts: list[str], forced: list[str], src_dirs: list[str], fresh: bool = False
) -> str:
    "Digest files reachable through source include directives."
    roots = [os.path.realpath(d) for d in src_dirs]

    def locate(path: str, via: int | None = None) -> tuple[int, str] | None:
        real = os.path.realpath(path)
        if not os.path.isfile(real):
            return None
        if via is not None and real.startswith(roots[via] + os.sep):
            return via, os.path.relpath(real, roots[via])
        for i, root in enumerate(roots):
            if real.startswith(root + os.sep):
                return i, os.path.relpath(real, root)
        raise _Unresolvable(path)

    def resolve(kind: str, name: str, beside: tuple[str, int] | None) -> tuple[int, str] | None:
        if os.path.isabs(name):
            return locate(name) if any(name.startswith(r + os.sep) for r in roots) else None
        candidates = (
            [(os.path.join(beside[0], name), beside[1])] if (kind == '"' and beside) else []
        )
        candidates += [(os.path.join(root, name), i) for i, root in enumerate(roots)]
        for cand, via in candidates:
            found = locate(cand, via)
            if found is not None:
                return found
        return None

    seen: set[tuple[int, str]] = set()
    external: set[str] = set()
    pending: list[tuple[str, str, tuple[str, int] | None]] = []
    for text in texts:
        pending += [(k, n, None) for k, n in _directives(text.encode(errors="surrogateescape"))]
    pending += [('"', name, None) for name in forced]
    files: dict[tuple[int, str], str] = {}
    while pending:
        kind, name, beside = pending.pop()
        found = resolve(kind, name, beside)
        if found is None:
            external.add(f"{kind}{name}")
            continue
        if found in seen:
            continue
        seen.add(found)
        path = os.path.join(roots[found[0]], found[1])
        sha, directives = _scan(path, fresh)
        files[found] = sha
        pending += [(k, n, (os.path.dirname(path), found[0])) for k, n in directives]
    digest = hashlib.sha256()
    for (i, rel), sha in sorted(files.items()):
        digest.update(f"{i}\0{rel}\0{sha}\0".encode())
    for name in sorted(external):
        digest.update(f"ext\0{name}\0".encode())
    return digest.hexdigest()


def _forced_includes(cflags: list[str]) -> list[str]:
    """The files ``-include`` / ``--pre-include`` make nvcc read first."""
    out: list[str] = []
    take = False
    for flag in cflags:
        if take:
            out.append(flag)
            take = False
        elif flag in ("-include", "--pre-include"):
            take = True
        elif flag.startswith(("-include=", "--pre-include=")):
            out.append(flag.split("=", 1)[1])
    return out


def _without_arch(cflags: list[str]) -> list[str]:
    """``cflags`` minus the target-arch flags (see the module docstring)."""
    out: list[str] = []
    skip = False
    for flag in cflags:
        if skip:
            skip = False
            continue
        if flag in ("-gencode", "--generate-code", "-arch", "--gpu-architecture"):
            skip = True
            continue
        if flag.startswith(("-gencode=", "--generate-code=", "-arch=", "--gpu-architecture=")):
            continue
        out.append(flag)
    return out


def content_key(
    *,
    generation: str,
    sources: dict[str, str],
    cflags: list[str],
    src_dirs: list[str],
    fresh: bool = False,
) -> str:
    "Compute the content key for a build."
    try:
        headers: dict[str, object] = {
            "include_closure": _include_closure(
                [sources[k] for k in sorted(sources)],
                _forced_includes(list(cflags)),
                src_dirs,
                fresh,
            )
        }
    except (_Unresolvable, OSError) as exc:
        logger.debug("tkv: include closure not statically resolvable (%s); keying the tree", exc)
        tree = _tree_digest.__wrapped__ if fresh else _tree_digest
        headers = {"include_trees": [tree(d) for d in src_dirs]}
    digest = hashlib.sha256()
    payload = {
        "generation": generation,
        "sources": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in sorted(sources.items())},
        "cflags": _without_arch(list(cflags)),
        **headers,
    }
    digest.update(json.dumps(payload, sort_keys=True).encode())
    return digest.hexdigest()[:_KEY_LEN]


def arch_set(cflags: list[str]) -> tuple[int, ...]:
    """The SM archs ``cflags`` compiles machine code for, ascending."""
    import re

    archs = set()
    for flag in cflags:
        for m in re.finditer(r"(?:code|arch)=\[?sm_(\d+)", flag):
            archs.add(int(m.group(1)))
    return tuple(sorted(archs))


def _arch_tag(archs: tuple[int, ...]) -> str:
    return "sm" + "_".join(str(a) for a in archs) if archs else "noarch"


def _parse_arch_tag(tag: str) -> set[int] | None:
    if tag == "noarch":
        return set()
    if not tag.startswith("sm"):
        return None
    try:
        return {int(a) for a in tag[2:].split("_")}
    except ValueError:
        return None


#: A generation directory listing this long is reused for up to
#: :data:`_LISTING_TTL_S` even when the directory changed. The fleet share's
#: device generation holds ~144k modules: one NFS listing took ~2 s, a cold
#: served-kernel-compile shard listed it on every miss, and that was most of
#: its 3 h (2026-12-04). Only a slot of another arch set is ever looked up in
#: a listing (the exact one is a stat), so a stale one costs at most a build
#: that a peer published moments ago. A shorter listing is reused only while
#: the directory's mtime is unchanged, so it always shows what is there.
_LARGE_LISTING = 4096
_LISTING_TTL_S = 120.0
#: A listing taken this soon after the directory's mtime may have missed an
#: entry made in the same clock tick (the mtime does not move again for it), so
#: it is not trusted on an unchanged mtime (git's "racy" index rule).
_RACY_S = 1.0
#: ``parent -> (mtime_ns, listed at (monotonic), listed at (wall), entry count,
#: {"<module>-<key>-": [names]})``.
_LISTINGS: dict[str, tuple[int, float, float, int, dict[str, list[str]]]] = {}
_LISTINGS_LOCK = threading.Lock()


def _slot_names(parent: str, prefix: str) -> list[str]:
    """The entries of ``parent`` named ``<prefix><arch tag>``, from an indexed listing."""
    try:
        mtime = os.stat(parent).st_mtime_ns
    except OSError:
        return []
    # One lister per process at a time: concurrent look-ups of a cold parent
    # wait for that listing rather than each reading the whole directory.
    with _LISTINGS_LOCK:
        hit = _LISTINGS.get(parent)
        now = time.monotonic()
        if hit is None or not (
            (hit[0] == mtime and hit[2] - mtime / 1e9 > _RACY_S)
            or (hit[3] >= _LARGE_LISTING and now - hit[1] < _LISTING_TTL_S)
        ):
            try:
                names = os.listdir(parent)
            except OSError:
                names = []
            index: dict[str, list[str]] = {}
            for name in names:
                head, sep, _tag = name.rpartition("-")
                if sep:
                    index.setdefault(head + sep, []).append(name)
            hit = (mtime, now, time.time(), len(names), index)
            _LISTINGS[parent] = hit
    return list(hit[4].get(prefix, ()))


def keyed_dir(parent: str, module_name: str, key: str, archs: tuple[int, ...] = ()) -> str:
    """Where a build of ``key`` for ``archs`` lives: a published build of the
    key whose arch set covers ``archs`` if there is one, else its own slot."""
    from tkv.kernels._store_manifest import arch_set_covers, coverage_rank

    prefix = f"{module_name}-{key}-"
    # A published build of exactly ``archs`` ranks first (coverage_rank), so
    # it is the answer without a listing. On the fleet share ``parent`` holds
    # every module of a generation; listing it over NFS for every lookup was
    # most of a bake shard's wall time.
    exact = os.path.join(parent, prefix + _arch_tag(archs))
    if published(exact, module_name):
        return exact
    best: tuple[tuple[int, int], str] | None = None
    for name in _slot_names(parent, prefix):
        have = _parse_arch_tag(name[len(prefix) :])
        path = os.path.join(parent, name)
        if have is None or not arch_set_covers(have, archs) or not published(path, module_name):
            continue
        # The narrowest build that covers: an exact match over a fat one, and
        # a build naming the device's own arch over one it only runs.
        rank = coverage_rank(have, archs)
        if best is None or rank < best[0]:
            best = (rank, path)
    if best is not None:
        return best[1]
    return os.path.join(parent, prefix + _arch_tag(archs))


def baked_dir(module_name: str, archs: tuple[int, ...], key_for, generations=None) -> str | None:
    "Find a published baked build covering the requested architectures."
    from tkv.config import tkv_flags

    root = tkv_flags().baked_kernel_dir
    if not root:
        return None
    for generation in (generations or _baked_generations)(root):
        parent = os.path.join(root, "_tkv_gen", generation)
        found = keyed_dir(parent, module_name, key_for(generation), archs)
        if published(found, module_name):
            return found
    return None


#: Written into each ``_tkv_gen/<generation>/`` by the first build published
#: there: the toolchain identity that generation was computed with.
TOOLCHAIN_FILE = ".tkv-toolchain"

_BAKED_GENERATIONS: dict[tuple[str, str], list[str]] = {}


def _baked_generations(root: str) -> list[str]:
    "List generations in the baked root that this process can load."
    from tkv.kernels import _jit_common as jc

    local = jc.kernel_generation()
    cached = _BAKED_GENERATIONS.get((root, local))
    if cached is not None:
        return cached
    here = jc._toolchain_identity()
    gen_root = os.path.join(root, "_tkv_gen")
    try:
        names = sorted(os.listdir(gen_root))
    except OSError:
        names = []
    found = [local]
    for name in names:
        if name == local:
            continue
        try:
            with open(os.path.join(gen_root, name, TOOLCHAIN_FILE)) as fh:
                recorded = fh.read().strip()
        except OSError:
            continue
        if loadable_generation(name, recorded):
            found.append(name)
            logger.info(
                "tkv: baked kernels in %s were built by %r; this process's toolchain is %r",
                os.path.join(gen_root, name),
                recorded,
                here,
            )
    if names and len(found) == 1 and local not in names:
        logger.warning(
            "tkv: the baked root %s holds generations %s, none built from this kernel "
            "tree and torch (%r); every kernel it would serve is built instead",
            gen_root,
            names,
            here,
        )
    _BAKED_GENERATIONS[(root, local)] = found
    return found


def loadable_generation(name: str, recorded: str) -> bool:
    "Check whether a build from another generation is loadable."
    if name.startswith("dev-"):
        from tkv.kernels import _devmod

        return _devmod.generation_for(recorded) == name
    from tkv.kernels import _jit_common as jc

    here = jc._toolchain_identity()
    if recorded.rpartition("|")[2] != here.rpartition("|")[2]:
        return False
    return jc.generation_for_toolchain(recorded) == name


def record_toolchain(directory: str) -> None:
    """Record the toolchain beside a build published into a generation dir."""
    parent = os.path.dirname(directory.rstrip(os.sep))
    if os.path.basename(os.path.dirname(parent)) != "_tkv_gen":
        return
    path = os.path.join(parent, TOOLCHAIN_FILE)
    if os.path.isfile(path):
        return
    # A device-only generation records nvcc alone (tkv/kernels/_devmod.py).
    if os.path.basename(parent).startswith("dev-"):
        return
    from tkv.kernels import _jit_common as jc

    try:
        fd, tmp = tempfile.mkstemp(prefix=f"{TOOLCHAIN_FILE}.", dir=parent)
        with os.fdopen(fd, "w") as fh:
            fh.write(jc._toolchain_identity() + "\n")
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except OSError:
        logger.debug("tkv: could not record the toolchain in %s", parent, exc_info=True)


#: What a published build directory holds: a torch extension (``.so``,
#: imported) or a device-only kernel module (``.fatbin``, loaded with the CUDA
#: driver API by tkv/kernels/_devmod.py). Everything that keys, publishes,
#: shares or verifies a build treats the artifact as opaque bytes.
ARTIFACT_SUFFIXES = (".so", ".fatbin")


def artifact(directory: str, module_name: str) -> str | None:
    """The build's artifact in ``directory``, or ``None`` when it holds none."""
    for suffix in ARTIFACT_SUFFIXES:
        path = os.path.join(directory, module_name + suffix)
        if os.path.isfile(path):
            return path
    return None


def published(directory: str, module_name: str) -> bool:
    return artifact(directory, module_name) is not None


def import_published(module_name: str, directory: str, is_python_module: bool = True):
    """Import a published build without asking ninja about it."""
    # Resolved per call, so a stub (the bake manifest's, a test's) is seen.
    import torch.utils.cpp_extension as cpp_extension

    return cpp_extension._import_module_from_library(module_name, directory, is_python_module)


def build_and_publish(build, directory: str, module_name: str):
    "Build privately and publish the completed directory."
    parent = os.path.dirname(directory.rstrip(os.sep))
    os.makedirs(parent, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=f".{os.path.basename(directory)}.building-", dir=parent)
    # The rename publishes the directory with its mode, and mkdtemp's 0700
    # makes a published build unreadable to every other uid that copies or
    # serves the cache (tkv/kernels/_jit_common.py, stable_include_root).
    os.chmod(tmp, 0o755)
    try:
        module = build(tmp)
        if published(tmp, module_name):
            _publish(tmp, directory, module_name)
            record_toolchain(directory)
            # The module was imported from the private directory, which no
            # longer exists under that name. The file the key now holds is the
            # same file (a directory rename moves no inode), or an identical
            # build of the same inputs, so that is the truthful __file__.
            try:
                module.__file__ = artifact(directory, module_name)
            except (AttributeError, TypeError):
                pass
        return module
    finally:
        if os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)


def _publish(tmp: str, directory: str, module_name: str) -> None:
    try:
        # Replaces an absent or EMPTY directory atomically. plan_build creates
        # the key's directory empty, so this is the common case.
        os.rename(tmp, directory)
        return
    except OSError:
        pass
    if published(directory, module_name):
        return  # another builder of this key got there first
    # A key directory holding no .so holds no build: the remains of an
    # interrupted one. It never held anything a reader could import.
    shutil.rmtree(directory, ignore_errors=True)
    try:
        os.rename(tmp, directory)
    except OSError:
        pass  # lost a second race to a complete build of the same key
