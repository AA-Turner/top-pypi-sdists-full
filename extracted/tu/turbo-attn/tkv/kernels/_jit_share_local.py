# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Offer the fleet share a module the local cache already holds.

tkv/kernels/_jit_share.py publishes a module when this process compiles it. A
module found in the local cache was compiled by an earlier process, which may
have had no share mounted, or a share that was away; nothing else would ever
file it, and a box that only reads (``TKV_NO_JIT``) then refuses a kernel
another box holds. So a local hit is offered too: once per build directory
per process, on one background thread, so the load path never waits on the
share. The publish is :func:`tkv.kernels._jit_share._install_bounded`, the one
a fresh build goes through, with its sidecars, its deadline and its
read-only handling; a share that hangs or refuses writes is warned about once
there and never touched again by this process.

The binary was built by another process, so its provenance is what the local
cache records: its directory is named by the content key it was built under,
the key is re-derived from the sources now (:func:`tkv.kernels._jit_share.rekey`)
and must still be that one, and a build whose sources moved while it compiled
carries :data:`tkv.kernels._jit_share.REFUSED_SIDECAR` and is never offered.
"""

from __future__ import annotations

import dataclasses
import logging
import os
import queue
import threading

logger = logging.getLogger(__name__)

_LOCK = threading.Condition()
#: ``(share root, build directory)`` already offered by this process.
_SEEN: set[tuple[str, str]] = set()
_QUEUE: queue.SimpleQueue = queue.SimpleQueue()
_WORKER: threading.Thread | None = None
_PENDING = 0


def offer_local_hit(directory: str, plan) -> None:
    """Queue ``directory``'s published module for the share. Never raises or waits."""
    global _WORKER, _PENDING
    try:
        from tkv.kernels import _jit_publish as publish
        from tkv.kernels import _jit_share as share

        name = plan.module_name
        base = os.path.basename(directory.rstrip(os.sep))
        prefix = f"{name}-{plan.key}-"
        if not base.startswith(prefix):
            return  # not the slot of this key: nothing names what it was built from
        archs = publish._parse_arch_tag(base[len(prefix) :])
        if archs is None:
            return
        if os.path.exists(os.path.join(directory, name + share.REFUSED_SIDECAR)):
            return
        root = share._live_root()
        if root is None or share._read_only(root):
            return
        with _LOCK:
            if (root, directory) in _SEEN:
                return
            _SEEN.add((root, directory))
            _PENDING += 1
            if _WORKER is None or not _WORKER.is_alive():
                _WORKER = threading.Thread(target=_work, name="tkv-share-offer-local", daemon=True)
                _WORKER.start()
        # The arch set the binary was built for, from its own slot name, so the
        # share files it under what it covers rather than what this call asked.
        _QUEUE.put((root, directory, dataclasses.replace(plan, archs=tuple(sorted(archs)))))
    except Exception:  # noqa: BLE001 -- an offer is an optimisation, never a load failure
        logger.debug("tkv kernel share: could not queue %s for the share", directory, exc_info=True)


def drain(timeout: float) -> bool:
    """Wait until every queued offer has been handled; False on timeout."""
    with _LOCK:
        return _LOCK.wait_for(lambda: _PENDING == 0, timeout)


def _work() -> None:
    global _PENDING
    while True:
        root, directory, plan = _QUEUE.get()
        try:
            _offer(root, directory, plan)
        except Exception:  # noqa: BLE001 -- never let one entry stop the worker
            logger.debug("tkv kernel share: offer of %s failed", directory, exc_info=True)
        finally:
            with _LOCK:
                _PENDING -= 1
                _LOCK.notify_all()


def _on_share(root: str, plan) -> bool | None:
    """Whether the share holds a build of ``plan`` covering its archs; None when unmounted."""
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    if not os.path.isdir(root):
        return None
    return publish.published(share._entry_dir(root, plan), plan.module_name)


def _offer(root: str, directory: str, plan) -> None:
    from tkv.kernels import _jit_publish as publish
    from tkv.kernels import _jit_share as share

    # The share may have hung, refused a write, or been switched off since.
    if share._live_root() != root or share._read_only(root):
        return
    name = plan.module_name
    so = publish.artifact(directory, name)
    if so is None:
        return
    done, present = share._bounded(root, f"check {name}", lambda: _on_share(root, plan))
    if not done or present is not False:
        if done and present:
            with share._LOCK:
                share.SHARED.add(share.entry_id(plan))
        return
    if share.rekey(plan) != plan.key:
        logger.info(
            "tkv kernel share: not offering %s from the local cache; its sources no "
            "longer hash to the key %s it is filed under",
            name,
            plan.key,
        )
        return
    logger.info("tkv kernel share: offering %s (key %s), held only locally", name, plan.key)
    share._install_bounded(root, plan, directory, name, so)
