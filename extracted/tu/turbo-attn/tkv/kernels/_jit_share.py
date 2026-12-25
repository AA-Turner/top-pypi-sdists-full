# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"A shared cache for built kernel modules."

from __future__ import annotations

import contextlib
import errno
import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import threading
from dataclasses import dataclass

from tkv.config import tkv_flags

logger = logging.getLogger(__name__)

#: The content key an entry was built under. Same name and meaning as the
#: sidecar arbi-serve's int8 extension share writes, so the fleet's two shares
#: describe their entries in one vocabulary.
SOURCES_SIDECAR = ".sources.sha256"

#: The sha256 of the entry's ``.so`` bytes: what tells a complete copy from a
#: truncated or overwritten one.
BINARY_SIDECAR = ".so.sha256"

#: The preprocessed key an entry's binary was compiled from
#: (tkv/kernels/_jit_pp.py), when the builder computed one.
PP_SIDECAR = ".pp.sha256"

#: Beside a local build whose inputs moved while it compiled (:func:`offer`):
#: the key it was re-derived at. Such a build is never offered from the
#: local cache (tkv/kernels/_jit_share_local.py).
REFUSED_SIDECAR = ".share-refused"

#: Subdirectory of the share holding the generations; the same name the local
#: cache and the baked root use.
_GEN_DIR = "_tkv_gen"

#: Subdirectory of the share indexing entries by preprocessed key:
#: ``_tkv_pp/<schema>/<generation>/<name>-<pp key>-<arch tag>`` holds the
#: directory name of an entry under ``_tkv_gen/<generation>/`` built from
#: that text, and ``.../by-key/<name>-<content key>-<arch tag>`` the
#: preprocessed key of a content key.
_PP_DIR = "_tkv_pp"


def _pp_root(root: str, generation: str) -> str:
    "Return the preprocessed-key index directory for a generation."
    from tkv.kernels._jit_pp import PP_SCHEMA

    return os.path.join(root, _PP_DIR, PP_SCHEMA.replace("/", "-"), generation)


@dataclass(frozen=True)
class Plan:
    """What :func:`tkv.kernels._jit_common.plan_build` keyed one build on."""

    module_name: str
    key: str
    generation: str
    archs: tuple[int, ...]
    sources: dict[str, str]
    cflags: tuple[str, ...]
    #: The include roots handed to nvcc, in ``src_dirs`` order.
    include_paths: tuple[str, ...]
    #: ``len(src_dirs)``: a de-duplicated root list cannot be re-keyed.
    n_src_dirs: int


_LOCK = threading.Lock()
_PLANS: dict[str, Plan] = {}
#: Preprocessed key of the module planned in each local directory, once known.
_PP_KEYS: dict[str, str] = {}
#: Local directories this process filled from the share, so a module that
#: then fails to import is rebuilt rather than raised (:func:`fetched`).
_FETCHED: set[str] = set()
#: :func:`entry_id` of every build this process found on, or published to,
#: the share. ``jit_prebuild replay --emit-shared`` writes it.
SHARED: set[str] = set()
#: Share roots this process found it cannot write (a read-only mount, or a
#: uid without write access): warned about once, then never published to.
_READ_ONLY: set[str] = set()
#: Share roots that did not answer within ``TKV_KERNEL_SHARE_TIMEOUT_S``
#: (:func:`_bounded`): never touched again by this process.
_HUNG: set[str] = set()
#: Why the last look-up of a build directory did not copy it from the share, by directory:
#: what :func:`note_build` writes beside the compile, so a hole in the share names its cause.
_FETCH_OUTCOME: dict[str, str] = {}
#: errnos that mean "this share is not writable from here", not a fault in one entry.
_NOT_WRITABLE = (errno.EROFS, errno.EACCES, errno.EPERM)


#: The reason :func:`_stage_from_share` found no usable entry, read back by :func:`fetch`.
_STAGE_REASON: dict[str, str] = {}


def _note_outcome(directory: str, reason: str) -> None:
    with _LOCK:
        _FETCH_OUTCOME[directory] = reason


def entry_id(plan: Plan) -> str:
    """Return the build plan entry's identifier."""
    return f"{plan.generation}/{plan.module_name}-{plan.key}"


def _live_root() -> str | None:
    "Return the configured share root unless unavailable."
    root = tkv_flags().kernel_share_dir
    if not root:
        return None
    with _LOCK:
        if root in _HUNG:
            return None
    return root


def _bounded(root: str, what: str, fn, *, discard=None):
    "Run a share operation with a deadline, discarding late results."
    timeout = tkv_flags().kernel_share_timeout_s
    if timeout <= 0:
        return True, fn()
    box: dict[str, object] = {}
    gate = threading.Lock()

    def run() -> None:
        try:
            value: object = fn()
            failed = False
        except BaseException as exc:  # noqa: BLE001 -- re-raised on the caller's thread
            value, failed = exc, True
        with gate:
            if box.get("abandoned"):
                if discard is not None and not failed:
                    with contextlib.suppress(Exception):
                        discard(value)
                return
            box["value"], box["failed"] = value, failed

    worker = threading.Thread(target=run, name=f"tkv-share-{what}", daemon=True)
    worker.start()
    worker.join(timeout)
    with gate:
        if "value" in box:
            if box["failed"]:
                raise box["value"]  # type: ignore[misc]
            return True, box["value"]
        box["abandoned"] = True
    with _LOCK:
        first = root not in _HUNG
        _HUNG.add(root)
    if first:
        logger.warning(
            "tkv kernel share: %s did not answer within %.0f s (%s). This process "
            "stops using it: every later module comes from the local cache or is "
            "built here, and nothing more is published. A hard-mounted share whose "
            "server is away blocks until it returns (TKV_KERNEL_SHARE_TIMEOUT_S).",
            root,
            timeout,
            what,
        )
    return False, None


def share_root() -> str | None:
    "Return the share root if it is available and a directory."
    root = _live_root()
    if root is None:
        return None
    done, is_dir = _bounded(root, "mount check", lambda: os.path.isdir(root))
    return root if done and is_dir else None


def remember(directory: str, plan: Plan) -> None:
    with _LOCK:
        _PLANS[directory] = plan


def _sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _read(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


def verify_entry(entry: str, module_name: str, key: str) -> str | None:
    "Return a reason if the entry is not a complete build of the key."
    from tkv.kernels import _jit_publish as publish

    so = publish.artifact(entry, module_name)
    if so is None:
        return "no artifact (.so or .fatbin)"
    stated = _read(os.path.join(entry, module_name + SOURCES_SIDECAR))
    if stated is None:
        return f"no {module_name}{SOURCES_SIDECAR} (a partial entry)"
    if stated != key:
        return (
            f"it is filed under content key {key} but records being built from {stated}; "
            "the entry does not describe its own binary"
        )
    recorded = _read(os.path.join(entry, module_name + BINARY_SIDECAR))
    if recorded is None:
        return f"no {module_name}{BINARY_SIDECAR} (a partial entry)"
    try:
        actual = _sha256_file(so)
    except OSError as exc:
        return f"its artifact cannot be read ({exc})"
    if actual != recorded:
        return f"its artifact hashes to {actual[:16]}, not the {recorded[:16]} it records (truncated or overwritten)"
    return None


def _entry_dir(root: str, plan: Plan) -> str:
    from tkv.kernels import _jit_publish as publish

    parent = os.path.join(root, _GEN_DIR, plan.generation)
    return publish.keyed_dir(parent, plan.module_name, plan.key, plan.archs)


def _stage_from_share(root: str, parent: str, directory: str, plan: Plan) -> tuple[str, str] | None:
    "Stage and verify a share entry, or return None on a miss."
    from tkv.kernels import _jit_publish as publish

    name = plan.module_name
    if not os.path.isdir(root):
        _STAGE_REASON[directory] = f"share root {root} is not a directory"
        return None
    entry = _entry_dir(root, plan)
    if not publish.published(entry, name):
        logger.info("tkv kernel share MISS: %s (key %s) under %s", name, plan.key, root)
        _STAGE_REASON[directory] = "not on the share"
        return None
    # Copied first and the copy verified: an intact copy proves the entry was
    # intact when read, so each hit reads the share's binary once, not twice
    # (once to verify the entry, once to copy it). Only a copy that fails is
    # traced back to the entry, to tell a bad entry from a short read.
    tmp = tempfile.mkdtemp(prefix=f".{os.path.basename(directory)}.fetching-", dir=parent)
    try:
        binary = publish.artifact(entry, name)
        sidecars = (
            os.path.join(entry, name + SOURCES_SIDECAR),
            os.path.join(entry, name + BINARY_SIDECAR),
        )
        try:
            if binary is None:
                raise FileNotFoundError(entry)
            for src in (binary, *sidecars):
                shutil.copyfile(src, os.path.join(tmp, os.path.basename(src)))
            why = verify_entry(tmp, name, plan.key)
        except FileNotFoundError:
            why = "a file of the entry is missing"
        if why is not None:
            shutil.rmtree(tmp, ignore_errors=True)
            bad = verify_entry(entry, name, plan.key)
            if bad is not None:
                logger.warning(
                    "tkv kernel share: REFUSING %s at %s: %s. Building instead; this "
                    "costs one compile, never a binary built from other sources.",
                    name,
                    entry,
                    bad,
                )
                _STAGE_REASON[directory] = f"refused: {bad}"
                return None
            # The NFS read cut short must not leave a truncated module in the local cache.
            logger.warning(
                "tkv kernel share: the copy of %s from %s is not intact (%s); building instead",
                name,
                entry,
                why,
            )
            _STAGE_REASON[directory] = f"copy not intact: {why}"
            return None
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    if not _read_only(root):
        with contextlib.suppress(OSError):
            # Marks the entry used, for the share's age-based prune.
            os.utime(entry, None)
    return tmp, entry


def _discard_staged(staged: tuple[str, str] | None) -> None:
    if staged is not None:
        shutil.rmtree(staged[0], ignore_errors=True)


def fetch(directory: str, plan: Plan) -> bool:
    "Fill the local directory from the share; return whether successful."
    root = _live_root()
    if root is None:
        with _LOCK:
            _FETCH_OUTCOME[directory] = (
                "share abandoned: an earlier look-up did not answer in time"
                if tkv_flags().kernel_share_dir
                else "no share configured"
            )
        return False
    from tkv.kernels import _jit_publish as publish

    name = plan.module_name
    try:
        parent = os.path.dirname(directory.rstrip(os.sep))
        os.makedirs(parent, exist_ok=True)
        done, staged = _bounded(
            root,
            f"fetch {name}",
            lambda: _stage_from_share(root, parent, directory, plan),
            discard=_discard_staged,
        )
        if not done:
            _note_outcome(
                directory,
                f"look-up did not answer within {tkv_flags().kernel_share_timeout_s:.0f} s",
            )
            return False
        if staged is None:
            _note_outcome(directory, _STAGE_REASON.pop(directory, "not on the share"))
            return False
        tmp, entry = staged
        try:
            publish._publish(tmp, directory, name)
        finally:
            if os.path.isdir(tmp):
                shutil.rmtree(tmp, ignore_errors=True)
        if not publish.published(directory, name):
            return False
        with _LOCK:
            _FETCHED.add(directory)
            SHARED.add(entry_id(plan))
        logger.info("tkv kernel share HIT: %s (key %s) from %s", name, plan.key, entry)
        note_hit(name, plan)
        return True
    except Exception as exc:  # noqa: BLE001 -- a share fault is a miss, never an outage
        logger.warning("tkv kernel share: could not fetch %s (%s); building instead", name, exc)
        _note_outcome(directory, f"fetch raised {type(exc).__name__}: {exc}")
        return False


def fetched(directory: str) -> bool:
    """Whether this process filled ``directory`` from the share."""
    with _LOCK:
        return directory in _FETCHED


def forget_fetched(directory: str) -> None:
    with _LOCK:
        _FETCHED.discard(directory)


def rekey(plan: Plan) -> str | None:
    "Recompute the plan's content key from its current inputs."
    from tkv.kernels import _jit_common as jc
    from tkv.kernels import _jit_publish as publish

    if len(plan.include_paths) != plan.n_src_dirs:
        return None
    try:
        # The toolchain is read once per process, so the generation cannot
        # have moved under this build; it is re-checked all the same.
        if plan.generation.startswith("dev-"):
            # A device-only module (tkv/kernels/_devmod.py): nvcc's generation.
            from tkv.kernels import _devmod

            generation = _devmod.device_generation()
        else:
            generation = jc.kernel_generation()
        if generation != plan.generation:
            return None
        return publish.content_key(
            generation=generation,
            sources=dict(plan.sources),
            cflags=list(plan.cflags),
            src_dirs=list(plan.include_paths),
            fresh=True,
        )
    except Exception:  # noqa: BLE001 -- unknown identity is not a match
        return None


def _widen(path: str, mode: int) -> None:
    "Set permissions on a path without raising errors."
    with contextlib.suppress(OSError):
        os.chmod(path, mode)


def _staging_dir(parent: str, entry_name: str) -> str:
    """A private directory beside the entry, renamed onto it once complete."""
    return tempfile.mkdtemp(prefix=f".{entry_name}.staging-", dir=parent)


def offer(directory: str, module_name: str) -> None:
    """Publish the module just built in ``directory`` to the share. Never raises.

    Bounded like :func:`fetch`: a share that does not take the publish in
    time is left behind, and the build stands. The re-key runs with no share
    too, so a build of no nameable key is marked (:data:`REFUSED_SIDECAR`) and
    a later process never offers it from the local cache.
    """
    with _LOCK:
        plan = _PLANS.get(directory)
    if plan is None or plan.module_name != module_name:
        return

    from tkv.kernels import _jit_publish as publish

    so = publish.artifact(directory, module_name)
    if so is None:
        return
    root = _live_root()
    writable = root is not None and not _read_only(root)
    verified = rekey(plan)
    if verified is None:
        if writable:
            logger.info(
                "tkv kernel share: not publishing %s; its key could not be re-derived after the build",
                module_name,
            )
        return
    if verified != plan.key:
        with contextlib.suppress(OSError):
            with open(os.path.join(directory, module_name + REFUSED_SIDECAR), "w") as fh:
                fh.write(verified + "\n")
        logger.log(
            logging.WARNING if writable else logging.INFO,
            "tkv kernel share: REFUSING to publish %s. Its key was computed before the "
            "compile (%s) and its inputs hash to %s after it, so the sources moved while "
            "nvcc read them and this binary belongs to neither. Nothing was published; "
            "the next builder of %s compiles it. See arbi-serve#2701.",
            module_name,
            plan.key,
            verified,
            plan.key,
        )
        return
    if writable:
        _install_bounded(root, plan, directory, module_name, so)


def install_verified(directory: str, plan: Plan) -> None:
    "Publish a module whose provenance was verified elsewhere."
    root = _live_root()
    if root is None or _read_only(root):
        return
    from tkv.kernels import _jit_publish as publish

    so = publish.artifact(directory, plan.module_name)
    if so is None:
        return
    _install_bounded(root, plan, directory, plan.module_name, so)


def _install_bounded(root: str, plan: Plan, directory: str, module_name: str, so: str) -> None:
    "Run the share installation within its deadline without raising."
    with contextlib.suppress(Exception):
        _bounded(
            root, f"publish {module_name}", lambda: _install(root, plan, directory, module_name, so)
        )


def _install(root: str, plan: Plan, directory: str, module_name: str, so: str) -> None:
    """Publish ``so`` (built in ``directory`` under ``plan``) to the share. Never raises."""
    from tkv.kernels import _jit_publish as publish

    if _read_only(root):
        return
    try:
        if not os.path.isdir(root):
            return
        gen_dir = os.path.join(root, _GEN_DIR)
        parent = os.path.join(gen_dir, plan.generation)
        for d in (gen_dir, parent):
            if not os.path.isdir(d):
                os.makedirs(d, exist_ok=True)
                _widen(d, 0o777)
        target = os.path.join(
            parent, f"{module_name}-{plan.key}-{publish._arch_tag(tuple(plan.archs))}"
        )
        if publish.published(target, module_name):
            with _LOCK:
                SHARED.add(entry_id(plan))
            _index_pp(root, plan, directory, os.path.basename(target))
            return
        staging = _staging_dir(parent, os.path.basename(target))
        try:
            dest = os.path.join(staging, os.path.basename(so))
            shutil.copyfile(so, dest)
            binary = _sha256_file(dest)
            with open(os.path.join(staging, module_name + SOURCES_SIDECAR), "w") as fh:
                fh.write(plan.key + "\n")
            with open(os.path.join(staging, module_name + BINARY_SIDECAR), "w") as fh:
                fh.write(binary + "\n")
            with _LOCK:
                ppk = _PP_KEYS.get(directory)
            if ppk:
                with open(os.path.join(staging, module_name + PP_SIDECAR), "w") as fh:
                    fh.write(ppk + "\n")
            for f in os.listdir(staging):
                _widen(os.path.join(staging, f), 0o644)
            _widen(staging, 0o755)
            # A directory whose .so is absent is the remains of an interrupted
            # publish; it never held an importable build.
            if os.path.isdir(target) and not publish.published(target, module_name):
                shutil.rmtree(target, ignore_errors=True)
            try:
                os.rename(staging, target)
            except OSError:
                # Another builder of this key published first; its entry is
                # the same inputs, so either is correct.
                if not publish.published(target, module_name):
                    raise
        finally:
            if os.path.isdir(staging):
                shutil.rmtree(staging, ignore_errors=True)
        _record_toolchain(parent)
        with _LOCK:
            SHARED.add(entry_id(plan))
        logger.info("tkv kernel share PUBLISH: %s (key %s) to %s", module_name, plan.key, target)
        _index_pp(root, plan, directory, os.path.basename(target))
    except OSError as exc:
        if exc.errno not in _NOT_WRITABLE:
            _publish_failed(root, module_name)
            return
        with _LOCK:
            first = root not in _READ_ONLY
            _READ_ONLY.add(root)
        if first:
            logger.warning(
                "tkv kernel share: %s is not writable as uid %s on this host (%s); this "
                "process publishes nothing more to it (one warning, not one per module) and "
                "still reads hits from it. Every module it builds stays local: build where "
                "the share is mounted read-write to fill it.",
                root,
                os.getuid(),
                exc.strerror or exc,
            )
    except Exception:  # noqa: BLE001 -- an unwritable share must not fail a build
        _publish_failed(root, module_name)


def _read_only(root: str) -> bool:
    """Whether nothing may be written to ``root`` (``TKV_KERNEL_SHARE_READONLY``, or unwritable)."""
    if tkv_flags().kernel_share_readonly:
        return True
    with _LOCK:
        return root in _READ_ONLY


def _publish_failed(root: str, module_name: str) -> None:
    "Warn when publishing fails for a reason other than permissions."
    logger.warning(
        "tkv kernel share: could not publish %s under %s as uid %s; every later "
        "builder compiles it again. Check the share is writable by every uid that builds.",
        module_name,
        root,
        os.getuid(),
        exc_info=True,
    )


def _record_toolchain(parent: str) -> None:
    "Record the toolchain identity beside the generation."
    from tkv.kernels import _jit_common as jc
    from tkv.kernels._jit_publish import TOOLCHAIN_FILE

    path = os.path.join(parent, TOOLCHAIN_FILE)
    if os.path.isfile(path) or os.path.basename(parent).startswith("dev-"):
        return
    with contextlib.suppress(OSError):
        fd, tmp = tempfile.mkstemp(prefix=f"{TOOLCHAIN_FILE}.", dir=parent)
        with os.fdopen(fd, "w") as fh:
            fh.write(jc._toolchain_identity() + "\n")
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)


def _pp_record(root: str, plan: Plan, ppk: str) -> str:
    from tkv.kernels import _jit_publish as publish

    return os.path.join(
        _pp_root(root, plan.generation),
        f"{plan.module_name}-{ppk}-{publish._arch_tag(tuple(plan.archs))}",
    )


def _index_pp(root: str, plan: Plan, directory: str, entry_name: str) -> None:
    "Index an entry under the module's preprocessed key."
    with _LOCK:
        ppk = _PP_KEYS.get(directory)
    if not ppk or _read_only(root):
        return
    path = _pp_record(root, plan, ppk)
    if os.path.isfile(path):
        return
    try:
        parent = os.path.dirname(path)
        for d in (os.path.dirname(os.path.dirname(parent)), os.path.dirname(parent), parent):
            if not os.path.isdir(d):
                os.makedirs(d, exist_ok=True)
                _widen(d, 0o777)
        fd, tmp = tempfile.mkstemp(prefix=".pp-", dir=parent)
        with os.fdopen(fd, "w") as fh:
            fh.write(entry_name + "\n")
        _widen(tmp, 0o644)
        os.replace(tmp, path)
    except OSError:
        logger.info("tkv kernel share: could not index %s by preprocessed key", plan.module_name)


def _plan_pp_key(root: str, plan: Plan, compute) -> str | None:
    "Get the module's preprocessed key from the share's memo, or ``compute()`` it and memoise it."
    from tkv.kernels import _jit_publish as publish

    memo = os.path.join(
        _pp_root(root, plan.generation),
        "by-key",
        f"{plan.module_name}-{plan.key}-{publish._arch_tag(tuple(plan.archs))}",
    )
    known = _read(memo)
    if known and re.fullmatch(r"[0-9a-f]{16}", known):
        return known
    ppk = compute()
    if ppk and not _read_only(root):
        try:
            parent = os.path.dirname(memo)
            for d in (
                os.path.dirname(os.path.dirname(os.path.dirname(parent))),
                os.path.dirname(os.path.dirname(parent)),
                os.path.dirname(parent),
                parent,
            ):
                if not os.path.isdir(d):
                    os.makedirs(d, exist_ok=True)
                    _widen(d, 0o777)
            fd, tmp = tempfile.mkstemp(prefix=".pp-", dir=parent)
            with os.fdopen(fd, "w") as fh:
                fh.write(ppk + "\n")
            _widen(tmp, 0o644)
            os.replace(tmp, memo)
        except OSError:
            pass
    return ppk


def _entry_key(entry_name: str) -> str:
    """The content key in ``<name>-<key>-<arch tag>``."""
    return entry_name.rsplit("-", 2)[1]


def _pp_twin(root: str, plan: Plan, ppk: str) -> str | None:
    """The share entry built from the preprocessed text ``ppk`` names, verified, or ``None``."""
    module_name = plan.module_name
    entry_name = _read(_pp_record(root, plan, ppk))
    if not entry_name:
        logger.info("tkv kernel share PP MISS: %s (pp key %s)", module_name, ppk)
        return None
    entry = os.path.join(root, _GEN_DIR, plan.generation, os.path.basename(entry_name))
    why = verify_entry(entry, module_name, _entry_key(os.path.basename(entry)))
    recorded = _read(os.path.join(entry, module_name + PP_SIDECAR))
    if why is None and recorded is not None and recorded != ppk:
        why = f"it records preprocessed key {recorded}, not {ppk}"
    if why is not None:
        logger.warning(
            "tkv kernel share: REFUSING the preprocessed-key match %s for %s: %s. Building.",
            entry,
            module_name,
            why,
        )
        return None
    return entry


def pp_copy(directory: str, module_name: str, compute, dest: str) -> bool:
    """Copy the share's build of the same preprocessed text to ``dest`` instead of compiling it.

    For a device-only module (tkv/kernels/_devmod.py) about to be compiled for ``directory``:
    ``compute()`` returns its preprocessed key (``_jit_pp.device_pp_key``), memoised on the share
    by content key. The key is kept for the publish either way, so the build that follows a miss
    is indexed under it. A hit leaves a verified copy of the twin's binary at ``dest``; the caller
    publishes it as its own build, under its own content key.
    """
    root = share_root()
    if root is None or not tkv_flags().kernel_share_pp:
        return False
    with _LOCK:
        plan = _PLANS.get(directory)
    if plan is None or plan.module_name != module_name:
        return False
    try:
        ppk = _plan_pp_key(root, plan, compute)
        if not ppk:
            return False
        with _LOCK:
            _PP_KEYS[directory] = ppk
        entry = _pp_twin(root, plan, ppk)
        if entry is None:
            return False
        from tkv.kernels import _jit_publish as publish

        shutil.copyfile(publish.artifact(entry, module_name), dest)
        if _sha256_file(dest) != _read(os.path.join(entry, module_name + BINARY_SIDECAR)):
            logger.warning("tkv kernel share: the copy of %s is not intact; building", entry)
            os.unlink(dest)
            return False
        if not _read_only(root):
            with contextlib.suppress(OSError):
                os.utime(entry, None)
        logger.info(
            "tkv kernel share PP HIT: %s (key %s) is the preprocessed text of %s",
            module_name,
            plan.key,
            entry,
        )
        note_hit(module_name, plan, via=f"pp:{ppk}")
        return True
    except Exception as exc:  # noqa: BLE001 -- a share fault is a miss, never an outage
        logger.warning("tkv kernel share: preprocessed lookup of %s failed (%s)", module_name, exc)
        with contextlib.suppress(OSError):
            os.unlink(dest)
        return False


def pp_fetch(directory: str, module_name: str, kwargs: dict) -> bool:
    "Fetch a build with matching preprocessed text from the share."
    root = share_root()
    if root is None or not tkv_flags().kernel_share_pp:
        return False
    with _LOCK:
        plan = _PLANS.get(directory)
    if plan is None or plan.module_name != module_name:
        return False
    from tkv.kernels import _jit_pp
    from tkv.kernels import _jit_publish as publish

    ppk = _plan_pp_key(root, plan, lambda: _jit_pp.memo_pp_key(kwargs, plan.generation, plan.key))
    if not ppk:
        return False
    with _LOCK:
        _PP_KEYS[directory] = ppk
    try:
        entry = _pp_twin(root, plan, ppk)
        if entry is None:
            return False
        parent = os.path.dirname(directory.rstrip(os.sep))
        os.makedirs(parent, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix=f".{os.path.basename(directory)}.pp-", dir=parent)
        try:
            src = publish.artifact(entry, module_name)
            so = os.path.join(tmp, os.path.basename(src))
            shutil.copyfile(src, so)
            binary = _sha256_file(so)
            if binary != _read(os.path.join(entry, module_name + BINARY_SIDECAR)):
                logger.warning("tkv kernel share: the copy of %s is not intact; building", entry)
                return False
            for suffix, text in (
                (SOURCES_SIDECAR, plan.key),
                (BINARY_SIDECAR, binary),
                (PP_SIDECAR, ppk),
                (".aliased-from", f"{plan.generation}/{os.path.basename(entry)}"),
            ):
                with open(os.path.join(tmp, module_name + suffix), "w") as fh:
                    fh.write(text + "\n")
            publish._publish(tmp, directory, module_name)
        finally:
            if os.path.isdir(tmp):
                shutil.rmtree(tmp, ignore_errors=True)
        if not publish.published(directory, module_name):
            return False
        if not _read_only(root):
            with contextlib.suppress(OSError):
                os.utime(entry, None)
        with _LOCK:
            _FETCHED.add(directory)
            SHARED.add(entry_id(plan))
        logger.info(
            "tkv kernel share PP HIT: %s (key %s) is the preprocessed text of %s",
            module_name,
            plan.key,
            entry,
        )
        note_hit(module_name, plan, via=f"pp:{ppk}")
        # Filed under its own content key on the share too, so the next
        # consumer of this key copies it without preprocessing.
        offer(directory, module_name)
        return True
    except Exception as exc:  # noqa: BLE001 -- a share fault is a miss, never an outage
        logger.warning("tkv kernel share: preprocessed lookup of %s failed (%s)", module_name, exc)
        return False


def pp_backfill(directory: str, module_name: str, kwargs: dict) -> None:
    "Index an existing published module by its preprocessed key."
    root = share_root()
    if root is None or not tkv_flags().kernel_share_pp_backfill or _read_only(root):
        return
    try:
        with _LOCK:
            plan = _PLANS.get(directory)
        if plan is None or plan.module_name != module_name:
            return
        entry = _entry_dir(root, plan)
        if verify_entry(entry, module_name, plan.key) is not None:
            return
        from tkv.kernels import _jit_pp

        ppk = _plan_pp_key(
            root, plan, lambda: _jit_pp.memo_pp_key(kwargs, plan.generation, plan.key)
        )
        if not ppk:
            return
        recorded = _read(os.path.join(entry, module_name + PP_SIDECAR))
        if recorded is not None and recorded != ppk:
            return
        with _LOCK:
            _PP_KEYS[directory] = ppk
        _index_pp(root, plan, directory, os.path.basename(entry))
    except Exception:  # noqa: BLE001 -- the index is an optimisation
        logger.info("tkv kernel share: backfill of %s skipped", module_name, exc_info=True)


#: Build directories this process compiled, for publish-back
#: (tkv/kernels/_kernel_store.py ``publish_back``).
_COMPILED: list[str] = []


def compiled_entries() -> list[str]:
    "Return entry identifiers for modules compiled in this process."
    marker = os.sep + "_tkv_gen" + os.sep
    with _LOCK:
        dirs = list(_COMPILED)
    out = []
    for d in dirs:
        d = d.rstrip(os.sep)
        if marker in d:
            entry = d.rsplit(marker, 1)[1]
            if entry not in out:
                out.append(entry)
    return out


def note_hit(module_name: str, plan: Plan, via: str = "") -> None:
    "Record a module copied from the share in the hit log."
    if not via.startswith("store:"):
        from tkv.kernels import kernel_tiers

        kernel_tiers.record("share", module_name)
    path = tkv_flags().jit_hit_log
    if not path:
        return
    row = {"name": module_name, "entry": entry_id(plan), "pid": os.getpid()}
    if via:
        row["via"] = via
    line = json.dumps(row, sort_keys=True)
    from tkv.kernels._jit_common import _append_line

    _append_line(path, line)


def note_build(module_name: str, directory: str, seconds: float) -> None:
    """Append one compiled module to ``TKV_JIT_BUILD_LOG``. Best-effort."""
    from tkv.kernels import kernel_tiers

    kernel_tiers.record("compiled", module_name, seconds=seconds)
    with _LOCK:
        _COMPILED.append(directory)
    path = tkv_flags().jit_build_log
    if not path:
        return
    with _LOCK:
        plan = _PLANS.get(directory)
        why = _FETCH_OUTCOME.get(directory, "")
    line = json.dumps(
        {
            "name": module_name,
            "entry": entry_id(plan) if plan else "",
            "seconds": round(seconds, 1),
            "pid": os.getpid(),
            "share": why,
        },
        sort_keys=True,
    )
    from tkv.kernels._jit_common import _append_line

    _append_line(path, line)
