# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Fetch built kernels from the object store by key."

from __future__ import annotations

import dataclasses
import logging
import os
import shutil
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from tkv._config_jit import PUBLIC_KERNEL_STORE_URL
from tkv.config import tkv_flags
from tkv.kernels import _store_manifest as sm
from tkv.kernels import _store_reader as reader
from tkv.kernels import _store_s3 as s3
from tkv.kernels import kernel_tiers
from tkv.version import get as get_version

logger = logging.getLogger(__name__)

#: The public store, used when ``TKV_KERNEL_STORE_URL`` is unset. Anonymous
#: reads, virtual-hosted (OVH answers anonymous reads only on that form).
PUBLIC_STORE_URL = PUBLIC_KERNEL_STORE_URL

#: Consecutive transport failures after which the store counts as down.
_DOWN_AFTER = reader.DOWN_AFTER

_LOCK = threading.Lock()
_STATE: dict = {}
#: Why the last lookup for a local directory missed, for the TKV_NO_JIT error.
_MISSES: dict[str, str] = {}


def reset() -> None:
    "Reset cached store state."
    with _LOCK:
        _STATE.clear()
        _MISSES.clear()


def store_url() -> str:
    """The store's URL, or ``""`` when ``TKV_KERNEL_STORE_URL`` is ``off`` or empty."""
    return reader.effective_url(tkv_flags().kernel_store_url)


def configured() -> bool:
    return bool(store_url())


def _release() -> str:
    return get_version()


def _index_archs() -> list[str]:
    """The arch tags whose key indexes this process reads: its device's
    (``_jit_common.resolve_archs``), or none when that cannot be told."""
    try:
        from tkv.kernels._jit_common import resolve_archs

        return sm.device_arch_tags(resolve_archs())
    except Exception:  # noqa: BLE001 -- no arch known: release manifests only
        logger.debug("tkv kernel store: no device arch; key indexes not read", exc_info=True)
        return []


def _reader() -> reader.StoreReader:
    url = store_url()
    with _LOCK:
        r = _STATE.get("reader")
        if r is None or r.url != url:
            _STATE.pop("index", None)
            _STATE.pop("accepted", None)
            flags = tkv_flags()
            access = flags.kernel_store_access_key
            secret = flags.kernel_store_secret_key
            r = reader.StoreReader(
                url,
                sm.PREFIX,
                directory=_release(),
                manifests=flags.kernel_store_manifest,
                index_archs=_index_archs(),
                index_newest=flags.kernel_store_index_newest,
                keys=sm.trusted_keys(flags.kernel_store_pubkey),
                timeout=flags.kernel_store_timeout_s,
                creds=s3.Credentials(access, secret) if access and secret else None,
                region=flags.kernel_store_region or None,
                label="tkv kernel store",
            )
            _STATE["reader"] = r
        return r


def _down() -> str | None:
    return _reader().down


def _index() -> dict:
    "Build an index of objects from trusted manifests."
    r = _reader()
    with _LOCK:
        if "index" in _STATE:
            return _STATE["index"]
    index: dict = {}
    for obj, (sha, size) in r.objects().items():
        parts = sm.parse_object_key(obj)
        archs = sm.parse_arch_tag(parts["arch"])
        if archs is None:
            continue
        index.setdefault((parts["gen"], parts["name"], parts["key"]), []).append(
            (archs, obj, sha, size)
        )
    with _LOCK:
        _STATE.setdefault("index", index)
        return _STATE["index"]


def lookup(generation: str, name: str, key: str, archs) -> tuple[str, str, int] | None:
    """``(object key, sha256, size)`` of the narrowest object covering ``archs``."""
    want = set(archs)
    best = None
    for have, obj, sha, size in _index().get((generation, name, key), ()):
        rank = sm.coverage_rank(have, want)
        if sm.arch_set_covers(have, want) and (best is None or rank < best[0]):
            best = (rank, obj, sha, size)
    return None if best is None else best[1:]


def accepted_generations(local: str) -> list[str]:
    "Return generations that may serve a build, with the local generation first."
    from tkv.kernels import _jit_publish as publish

    with _LOCK:
        cached = _STATE.get("accepted", {}).get(local)
    if cached is not None:
        return cached
    records: dict[str, set[str]] = {}
    for doc in _reader().manifests():
        gens = doc.get("generations")
        for gen, rec in (gens if isinstance(gens, dict) else {}).items():
            line = rec.get("line") if isinstance(rec, dict) else None
            if isinstance(line, str) and line:
                records.setdefault(gen, set()).add(line)
    found = [local]
    device = local.startswith("dev-")
    for gen in sorted(records):
        if gen == local or gen.startswith("dev-") != device:
            continue
        line = next((x for x in sorted(records[gen]) if publish.loadable_generation(gen, x)), None)
        if line is not None:
            found.append(gen)
            with _LOCK:
                _STATE.setdefault("lines", {})[gen] = line
    with _LOCK:
        _STATE.setdefault("accepted", {})[local] = found
    return found


def _record_line(parent: str, generation: str) -> None:
    "Record the toolchain line for a foreign-generation build."
    from tkv.kernels import _devmod
    from tkv.kernels import _jit_publish as publish

    with _LOCK:
        line = _STATE.get("lines", {}).get(generation)
    fname = (
        _devmod.DEVICE_TOOLCHAIN_FILE if generation.startswith("dev-") else publish.TOOLCHAIN_FILE
    )
    path = os.path.join(parent, fname)
    if line is None or os.path.isfile(path):
        return
    try:
        fd, tmp = tempfile.mkstemp(prefix=f"{fname}.", dir=parent)
        with os.fdopen(fd, "w") as fh:
            fh.write(line + "\n")
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except OSError:
        logger.debug(
            "tkv kernel store: could not record the toolchain in %s", parent, exc_info=True
        )


def object_key_for(plan, ext: str = "so") -> str:
    from tkv.kernels import _jit_publish as publish

    return sm.object_key(
        plan.generation, publish._arch_tag(tuple(plan.archs)), plan.module_name, plan.key, ext
    )


def miss_reason(directory: str) -> str | None:
    with _LOCK:
        return _MISSES.get(directory)


def _miss(directory: str, why: str) -> None:
    with _LOCK:
        _MISSES[directory] = why


def fetch(directory: str, plan, key_for=None) -> str | None:
    "Fetch a module from the store into the local cache, if available."
    if not configured():
        return None
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    name = plan.module_name
    want = object_key_for(plan)
    down = _down()
    if down is not None:
        return _miss(directory, f"the store is unreachable ({down})")
    found = None
    gens = [plan.generation]
    try:
        gens = [plan.generation] if key_for is None else accepted_generations(plan.generation)
        for gen in gens:
            key = plan.key if gen == plan.generation else key_for(gen)
            found = lookup(gen, name, key, plan.archs)
            if found is not None:
                break
    except Exception as exc:  # noqa: BLE001
        return _miss(directory, f"could not read the manifests ({exc})")
    if found is None:
        logger.info("tkv kernel store MISS: %s is in no trusted manifest", want)
        return _miss(
            directory,
            f"{want} (or a build covering its archs"
            + (f", or one under accepted generations {', '.join(gens[1:])}" if gens[1:] else "")
            + f") is in no trusted manifest ({_reader().describe()})",
        )
    obj, sha, size = found
    ext = sm.parse_object_key(obj)["ext"]
    local = directory
    foreign = gen != plan.generation
    if foreign:
        plan = dataclasses.replace(plan, generation=gen, key=key)
        gen_root = os.path.dirname(os.path.dirname(local.rstrip(os.sep)))
        directory = publish.keyed_dir(os.path.join(gen_root, gen), name, key, plan.archs)
        if publish.published(directory, name):
            with _LOCK:
                _MISSES.pop(local, None)
            return directory
    parent = os.path.dirname(directory.rstrip(os.sep))
    try:
        os.makedirs(parent, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix=f".{os.path.basename(directory)}.store-", dir=parent)
    except OSError as exc:
        return _miss(local, f"cannot stage into {parent} ({exc})")
    started = time.monotonic()
    try:
        why = _reader().download(obj, os.path.join(tmp, f"{name}.{ext}"), sha, size)
        if why is not None:
            if why.startswith(obj):
                return _miss(local, why)
            return _miss(local, f"{obj} was refused: {why}")
        for suffix, text in ((share.SOURCES_SIDECAR, plan.key), (share.BINARY_SIDECAR, sha)):
            with open(os.path.join(tmp, name + suffix), "w") as fh:
                fh.write(text + "\n")
        why = share.verify_entry(tmp, name, plan.key)
        if why is not None:
            return _miss(local, f"{obj} does not form a complete entry here ({why})")
        publish._publish(tmp, directory, name)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not publish.published(directory, name):
        return _miss(local, f"{obj} could not be installed into {directory}")
    with share._LOCK:
        share._FETCHED.add(directory)
        if not foreign:
            share.SHARED.add(share.entry_id(plan))
    with _LOCK:
        _MISSES.pop(local, None)
    seconds = time.monotonic() - started
    kernel_tiers.record("store", name, nbytes=size, seconds=seconds)
    logger.info(
        "tkv kernel store HIT: %s (key %s) from %s, %d bytes in %.2f s",
        name,
        plan.key,
        obj,
        size,
        seconds,
    )
    share.note_hit(name, plan, via=f"store:{obj}")
    if foreign:
        # The share would record this process's toolchain beside it, not its builder's.
        _record_line(parent, gen)
    else:
        # Fleet L2: the next node copies it from the share instead of the store.
        share.install_verified(directory, plan)
    return directory


def _plan_of(entry: str):
    """A share plan for a bake-manifest line ``<generation>/<name>-<key>-<arch tag>``."""
    from tkv.kernels import _jit_share as share

    generation, rest = entry.split("/", 1)
    name, key, tag = rest.rsplit("-", 2)
    archs = sm.parse_arch_tag(tag)
    if archs is None:
        raise ValueError(f"bad arch tag in {entry!r}")
    return share.Plan(
        module_name=name,
        key=key,
        generation=generation,
        archs=tuple(sorted(archs)),
        sources={},
        cflags=(),
        include_paths=(),
        n_src_dirs=0,
    )


def _resolve_one(entry: str, ext_root: str, baked: str) -> tuple[str, str]:
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    plan = _plan_of(entry)
    name = plan.module_name
    if baked:
        found = publish.keyed_dir(
            os.path.join(baked, "_tkv_gen", plan.generation), name, plan.key, plan.archs
        )
        if publish.published(found, name):
            kernel_tiers.record("baked", name)
            return entry, "baked"
    directory = os.path.join(ext_root, "_tkv_gen", entry)
    if publish.published(directory, name):
        kernel_tiers.record("local", name)
        return entry, "local"
    if share.fetch(directory, plan):
        return entry, "share"
    if fetch(directory, plan):
        return entry, "store"
    return entry, "miss: " + (miss_reason(directory) or "the store is not configured")


def prefetch(entries: list[str], ext_root: str, jobs: int = 0) -> dict[str, str]:
    "Resolve bake-manifest entries into the extension root in parallel."
    jobs = jobs or tkv_flags().kernel_store_jobs
    baked = tkv_flags().baked_kernel_dir
    out: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:

        def one(entry: str) -> tuple[str, str]:
            try:
                return _resolve_one(entry, ext_root, baked)
            except Exception as exc:  # noqa: BLE001 -- one bad entry is one miss
                return entry, f"miss: {exc}"

        for entry, outcome in pool.map(one, entries):
            out[entry] = outcome
    missing = sum(1 for o in out.values() if o.startswith("miss"))
    kernel_tiers.log_summary(f"tkv kernels: resolved {len(out)}, {missing} left to compile")
    return out


#: The resolver of docs/kernel-store.md ("Boot resolution"): baked, local,
#: share, store, by key; what misses every tier is left for the boot to
#: compile, that module alone.
resolve = prefetch


def _publish_objects(entries: list[str], ext_root: str) -> tuple[dict[str, dict], dict, list[str]]:
    """``(objects, generations, problems)`` for bake-manifest ``entries`` built
    under ``ext_root``: each artifact's object key, path, sha256 and size."""
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _store_publish as sp

    objects: dict[str, dict] = {}
    generations: dict[str, dict] = {}
    problems: list[str] = []
    for entry in entries:
        try:
            plan = _plan_of(entry)
        except ValueError as exc:
            problems.append(f"{entry}: {exc}")
            continue
        directory = os.path.join(ext_root, "_tkv_gen", entry)
        path = publish.artifact(directory, plan.module_name)
        if path is None:
            problems.append(f"{entry}: no artifact in {directory}")
            continue
        obj = object_key_for(plan, ext=os.path.splitext(path)[1])
        objects[obj] = {"path": path, "sha256": sp.sha256_file(path), "size": os.path.getsize(path)}
        gen_dir = os.path.join(ext_root, "_tkv_gen", plan.generation)
        for fname in (publish.TOOLCHAIN_FILE, ".tkv-device-toolchain"):
            line_path = os.path.join(gen_dir, fname)
            if plan.generation not in generations and os.path.isfile(line_path):
                with open(line_path) as fh:
                    line = fh.read().strip()
                if line:
                    generations[plan.generation] = {"file": fname, "line": line}
    return objects, generations, problems


def compiled_entries() -> list[str]:
    """Bake-manifest entries of the modules this process compiled."""
    from tkv.kernels import _jit_share as share

    return share.compiled_entries()


def publish_back(entries: list[str] | None = None, ext_root: str | None = None) -> str:
    "Publish locally compiled modules to the kernel store."
    from tkv.kernels import _jit_common as jc
    from tkv.kernels import _store_publish as sp

    entries = compiled_entries() if entries is None else list(entries)
    if not entries:
        return "tkv kernel store publish-back: nothing was compiled"
    flags = tkv_flags()
    client, missing = sp.write_client()
    signing_key = sp.signing_key()
    if not flags.kernel_store_publish or client is None or not signing_key:
        why = []
        if not flags.kernel_store_publish:
            why.append("TKV_KERNEL_STORE_PUBLISH is off")
        why += [f"{m} unset" for m in missing]
        if not signing_key:
            why.append("TKV_KERNEL_MANIFEST_SIGNING_KEY unset")
        msg = (
            f"tkv kernel store publish-back: {len(entries)} module(s) kept local "
            f"(local cache and fleet share only): not a trusted publisher ({'; '.join(why)})"
        )
        logger.info(msg)
        return msg
    tags = sm.device_arch_tags(jc.resolve_archs())
    if not tags:
        return "tkv kernel store publish-back: no device arch known; nothing published"
    objects, generations, problems = _publish_objects(entries, ext_root or jc._ext_root())
    for p in problems:
        logger.warning("tkv kernel store publish-back: skipping %s", p)
    if not objects:
        return "tkv kernel store publish-back: no module could be read; nothing published"
    started = time.monotonic()
    counts, ikey, state = sp.publish_index(
        client,
        objects,
        arch_tag=tags[0],
        source=f"publish-back@{_release()}",
        signing_key=signing_key,
        keys=sm.trusted_keys(flags.kernel_store_pubkey),
        generations=generations,
        merge_newest=True,
        acl=sp.acl(),
    )
    msg = (
        f"tkv kernel store publish-back: {counts['uploaded']} uploaded, "
        f"{counts['present']} already present, "
        f"{sum(v['size'] for v in objects.values()) / 1e6:.1f} MB in "
        f"{time.monotonic() - started:.1f} s; key index {ikey} ({state})"
    )
    logger.info(msg)
    return msg
