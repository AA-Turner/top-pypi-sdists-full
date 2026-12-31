# SPDX-License-Identifier: Apache-2.0
"Provides fingerprinting and disk I/O for autotune tables."

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import logging
import threading
import uuid
from pathlib import Path

import torch

from tkv.config import cache_dir, tkv_flags
from tkv.kernels.turbo_attn_decode import (
    _RANGE_FULL,
    _RANGE_SWA,
    codec_decode_shape,
)
from tkv.kernels.turbo_attn_decode import (
    decode_artifact_id as _decode_artifact_id_for,
)
from tkv.kernels.turbo_attn_decode import (
    decode_variant_id as _decode_variant_id_for,
)
from tkv.runtime._autotune_io import (
    _atomic_write_text as _atomic_write_text,
)
from tkv.runtime._autotune_io import (
    _fingerprint_sha8 as _fingerprint_sha8,
)
from tkv.runtime._layout_domain import _layout_domain_id
from tkv.runtime._sweep_logic_version import (
    _SWEEP_DOMAIN_FILES as _SWEEP_DOMAIN_FILES,
)
from tkv.runtime._sweep_logic_version import (
    _SWEEP_DOMAIN_FILES_DIGEST as _SWEEP_DOMAIN_FILES_DIGEST,
)
from tkv.runtime._sweep_logic_version import (
    _SWEEP_LOGIC_VERSION as _SWEEP_LOGIC_VERSION,
)
from tkv.runtime.core_features import score_mod_fingerprint_fields

# The two lowest-level cache-file primitives (fingerprint digest + atomic
# write) live in their own stdlib-only leaf module; re-exported so
# `from tkv.runtime.autotune import _fingerprint_sha8` (etc.) and the
# characterization tests resolve them from here.
from tkv.version import get as get_version

logger = logging.getLogger(__name__)


def _stream_capturing() -> bool:
    "Check whether the current CUDA stream is being captured."
    if not torch.cuda.is_available():
        return False
    return torch.cuda.is_current_stream_capturing()


# Variant kinds the dispatcher can pick. Each maps to one kernel:
#   "splitk"      → wrapper._splitk_fn       (full-attn split-K)
#   "swa_splitk"  → wrapper._swa_splitk_fn   (SWA-aware split-K, sw>0)
_VARIANT_SPLITK = "splitk"
_VARIANT_SWA_SPLITK = "swa_splitk"

# Bump on any schema change: older cache JSONs deserialise to None and
# re-sweep. The table is keyed per ``(batch, seq_len_bucket)`` with
# values ``(kind, splits, tile_tokens, min_blocks_per_sm, hpw)``;
# TILE_TOKENS is an autotune dimension whose optimum is seq-len
# dependent, so the joint pick is bucket-driven. Older rows load with the
# axes they predate appended at the value they were timed under: v7 lacks
# the minBlocks hint, v7-v9 lack ``hpw`` (one query head per warp).
_AUTOTUNE_TABLE_VERSION = 10
_AUTOTUNE_TABLE_VERSION_V9 = 9
_AUTOTUNE_TABLE_VERSION_V8 = 8
_AUTOTUNE_TABLE_VERSION_V7 = 7

# Index of ``_build_id`` inside the fingerprint tuple built by
# :func:`_autotune_fingerprint`. Warm start matches a prior table on every
# OTHER field: same device, shape, codec, page size and loader, different
# compiled kernel. Hard-coded rather than searched because a mis-identified
# index would silently cross-match two different shapes' tables.
_BUILD_ID_INDEX = 9

# A HELD cell's pick is inherited rather than re-measured, so without a
# ceiling it could ride an unbounded number of kernel changes having been
# contested exactly once. A generation counts one INHERITANCE HOP (a
# distinct ``_build_id``), not one boot, so this bounds a held pick's age
# in kernel-identity changes rather than in time. The ceiling is set for
# STALENESS, not for sweep cost: it has to be small enough that a pick is
# re-contested within a handful of decode-kernel changes, and large enough
# that a burst of edits in one working day still inherits, which is when
# boot-to-boot stability matters most. Re-contesting a held cell costs one
# cell-sweep, amortised over that many generations.
_RECONTEST_GENERATIONS = 4

# minBlocks hint appended to v7 rows (which predate the axis) and pinned
# for SWA rows — the SWA kernel's lbmb response is un-audited, so the
# sweep keeps this fixed .so for them.
_LEGACY_MIN_BLOCKS_PER_SM = 3

# Heads per warp appended to rows written before the axis existed (v7-v9):
# every one of them was timed on the one-head-per-warp build.
_LEGACY_HPW = 1


# In-memory autotune tables, keyed by ``_autotune_fingerprint``. The lazy
# per-first-decode path and the eager warm-tune path BOTH read/write these,
# so they live in the base module that everything imports. Re-exported from
# ``autotune`` so ``from tkv.runtime.autotune import _AUTOTUNE_TABLES`` keeps
# resolving.
#
# Single-token table type: maps ``(batch, seq_len_bucket)`` →
# ``(kind, splits, tile_tokens, min_blocks_per_sm, hpw)``. Buckets are
# log2-ish spaced covering production prefill range, see
# ``_AUTOTUNE_SEQ_LEN_BUCKETS``.
class _LockedDict(dict):
    """Thread-safe dict subclass for free-threaded Python (cp314t / PYTHON_GIL=0)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._lock = threading.RLock()

    def __getitem__(self, key):
        with self._lock:
            return super().__getitem__(key)

    def __setitem__(self, key, value):
        with self._lock:
            super().__setitem__(key, value)

    def __delitem__(self, key):
        with self._lock:
            super().__delitem__(key)

    def __contains__(self, key):
        with self._lock:
            return super().__contains__(key)

    def get(self, key, default=None):
        with self._lock:
            return super().get(key, default)

    def setdefault(self, key, default=None):
        with self._lock:
            return super().setdefault(key, default)

    def pop(self, *args):
        with self._lock:
            return super().pop(*args)

    def clear(self):
        with self._lock:
            super().clear()

    def update(self, *args, **kwargs):
        with self._lock:
            super().update(*args, **kwargs)


_AUTOTUNE_TABLES: dict[tuple, dict[tuple[int, int], tuple[str, int, int, int, int]]] = _LockedDict()
# MTP split-K table type: maps fingerprint →
# ``{(num_seqs, seq_len_bucket): best_splits}``.
_MTP_AUTOTUNE_TABLES: dict[tuple, dict[tuple[int, int], int]] = _LockedDict()


def _default_cache_dir() -> Path:
    """User-cache base for TKV (see :func:`tkv.config.cache_dir`)."""
    return cache_dir()


def _default_tune_dir() -> Path:
    "Return the directory for autotune split tables."
    env = tkv_flags().tune_dir
    if env:
        return Path(env)
    return _default_cache_dir() / "splits-tune"


_AUTOTUNE_DISK_DIR = _default_tune_dir()

# The image's baked, read-only tables (see that module); imported here so
# every loader reaches them through this owning module.
from tkv.runtime._autotune_baked import (  # noqa: E402
    _baked_tune_dir,
    _is_writable_table,
    _readable_table_path,
)

# Decode-loader axis of the autotune fingerprint. The kernel is shared;
# the loader determines how many bytes a CTA pulls per token, which is
# what the splits/tile-tokens optimum tracks.
_DECODE_LOADER_TKV = "tkv"
_DECODE_LOADER_BYPASS = "bypass"


# ── tuning-surface identity ──────────────────────────────────────────────────
#
# The table is a MEASUREMENT, and its key must name everything that decides
# what the measurement SAYS. Two things do:
#
#   1. the COMPILED KERNEL — the thing measured. Keyed on the machine code
#      actually built, so identical code keeps hitting (a comment, a
#      docstring, an unrelated kernel) and changed codegen never does. A
#      toolchain or flag change that moves codegen from identical source is
#      caught too, which no source-level key can see.
#   2. the SWEEP DOMAIN — the candidate ladders, the (batch, bucket) cell
#      grid and the ranking method the winner was chosen from. Widening a
#      ladder retroactively makes every recorded winner the winner of a
#      smaller contest.
#
# ``/etc/tkv_build_id`` keyed neither: it moves only when the IMAGE is
# rebuilt, while the standing workflow bind-mounts a checkout over a pinned
# image.
#
# Sweep-domain modules, as a NAMED list beside this file rather than a
# package walk. ``_autotune_sweep`` owns every candidate ladder
# (``_AUTOTUNE_SPLITS`` / ``_AUTOTUNE_TILE_TOKENS`` / the MTP pair), the
# cell grid (``_AUTOTUNE_SEQ_LEN_BUCKETS``, ``_batch_grid``) and the
# ranking method (timing iters/repeats, prune ratio, probe floor) — BOTH
# halves of the sweep, so either file changing COULD invalidate a table.
#
# NOT byte-hashed, though: these are the sweep's *orchestration* code
# (``_run_autotune`` / ``_time_decode_call``), not pure resolvers on a
# fixed probe grid like ``_kernel_domain_id`` / ``_layout_domain_id``
# below — a purely cosmetic edit (e.g. a progress print) lands as a real
# statement inside a real function there, indistinguishable by hash from
# an actual candidate/timing change. Only a human can make that call, so
# this is keyed on ``_SWEEP_LOGIC_VERSION`` instead (manually maintained;
# see ``tkv.runtime._sweep_logic_version``, split out to keep this module
# under the line ceiling). This list stays the reviewed surface for that
# bump decision, and existence-gates the digest below.
# ``_SWEEP_DOMAIN_FILES`` is imported from ``_sweep_logic_version`` (the
# stdlib-only leaf) so the recorder script, which runs outside a torch env,
# reads the SAME tuple this does.

# The REST of the domain lives in ``tkv.kernels.turbo_attn_decode``, but that
# module is NOT file-hashed: it is a large, frequently-edited dispatch module
# and keying on its bytes would invalidate every table on a comment or on an
# unrelated function — a full re-sweep for nothing.
#
# Key on BEHAVIOUR instead. Four resolvers are the whole contribution:
# ``mtp_tile_tokens_for_shape`` and ``mtp_reduce_nwarps_for_shape`` are the
# picks a table-miss falls back to, ``_tq_pick_num_splits`` is the static
# splits formula, and ``accept_invariant_pins`` is what OVERRIDES the table's
# answer at launch. Digesting their OUTPUT over a fixed grid moves the
# identity when — and only when — an answer changes, which also catches the
# constants they read (``_MTP_SPILL_BUDGET``, ``_MTP_TT_CAP``,
# ``ACCEPT_INVARIANT_TILE_TOKENS``) that no source hash of the functions
# alone would see.
#
# ``mtp_tile_tokens_candidates`` is not probed separately: both ladders it
# can return are already visible through ``mtp_tile_tokens_for_shape``, which
# resolves the preference off the same arithmetic and snaps onto
# ``SHARED_TILE_TOKENS`` under ``TKV_TILE_WIDTH_INVARIANT``. That also makes
# the identity flag-aware: a table swept under one tile-width rule lands on a
# different fingerprint than one swept under the other, so neither is ever
# served as if it were the other.
# block_m is ``1 + num_speculative_tokens`` (vllm attention_impl), so this
# spans MTP off through the ``mtp_block_m_ceiling()`` of 12 — MTP11. A grid
# that stopped at 8 would leave the deep-MTP end unkeyed, and that is where
# the spill budget (``_MTP_SPILL_BUDGET // block_m``) clamps hardest.
_DOMAIN_PROBE_VECS = (4, 8)
_DOMAIN_PROBE_GQA = tuple(range(1, 17))
_DOMAIN_PROBE_BLOCK_M = tuple(range(1, 13))
_DOMAIN_PROBE_SMS = 128


def _kernel_domain_id() -> str | None:
    "Return a digest of kernel-side resolver outputs."
    try:
        from tkv.kernels.turbo_attn_decode import (
            _tq_pick_num_splits,
            accept_invariant_pins,
            mtp_reduce_nwarps_for_shape,
            mtp_tile_tokens_domain_key,
        )

        h = hashlib.sha256()
        for vec in _DOMAIN_PROBE_VECS:
            for gqa in _DOMAIN_PROBE_GQA:
                for bm in _DOMAIN_PROBE_BLOCK_M:
                    tt = mtp_tile_tokens_domain_key(bm, gqa, vec)
                    nw = int(mtp_reduce_nwarps_for_shape(bm, bm, gqa, _DOMAIN_PROBE_SMS))
                    h.update(f"{vec},{gqa},{bm},{tt},{nw};".encode())
        for batch in (1, 8, 64):
            for kv in (1, 2, 8):
                for seq in (2048, 16384, 262144):
                    sp = int(_tq_pick_num_splits(batch, kv, seq, _DOMAIN_PROBE_SMS))
                    h.update(f"{batch},{kv},{seq},{sp};".encode())
        # ``TKV_ACCEPT_INVARIANT`` does not move any resolver above: it
        # OVERRIDES the launcher's ``num_splits`` and ``tile_tokens`` after
        # the table has answered (``accept_invariant_pins``). So the sweep
        # re-times ONE configuration under every label in its ladder while
        # the winner it persists names axes the pin will not honour — and
        # unkeyed, the pinned and unpinned regimes land on the same key, each
        # able to read a table measured for the other. Keyed on what the pin
        # ANSWERS, field by field, for the reason the resolvers above are:
        # a new pinned axis moves the identity by existing, with nothing to
        # remember here.
        #
        # Appended ONLY when the pin is on, so a default-off deployment's
        # key does not move and no cached table fleet-wide is invalidated by
        # this axis existing — the same containment
        # ``_autotune_fingerprint`` gives the non-default decode loader.
        #
        # A misconfigured pin (``TKV_ACCEPT_INVARIANT_SPLITS != 1``) raises
        # out of this probe into the ``except`` below, so the domain reports
        # ``None`` and refuses the disk in both directions — while the
        # launcher still fails loud at the first decode. It never quietly
        # keys a configuration that cannot run.
        pins = accept_invariant_pins()
        if pins is not None:
            h.update(b"accept-invariant\0")
            for field in dataclasses.fields(pins):
                h.update(f"{field.name}={getattr(pins, field.name)};".encode())
        # ``TKV_DECODE_HPW`` pins the heads-per-warp axis the sweep would
        # otherwise contest, so a pinned table ranks a different ladder and
        # labels its rows with the pinned value. Appended only when set, for
        # the same containment as the pin above.
        from tkv.kernels.turbo_attn_decode import decode_hpw_override, decode_mma_allowed

        if decode_hpw_override():
            h.update(f"decode-hpw={decode_hpw_override()};".encode())
        if not decode_mma_allowed():  # TKV_DECODE_MMA=0 ranks a ladder without hpw 8
            h.update(b"decode-mma=0;")
        return h.hexdigest()[:16]
    except Exception:
        return None


# The PACKED KV BYTE LAYOUT's identity (:func:`_layout_domain_id`, imported
# above, keyed on what ``fused_cs_layout`` answers over a fixed probe grid,
# same rationale as ``_kernel_domain_id`` above) lives in
# ``tkv.runtime._layout_domain`` — split out purely to keep this module
# under the repo's per-file line ceiling; re-exported so every existing
# import of it from here keeps working.

# Marks a fingerprint whose kernel identity could not be established. The
# suffix is process-unique so it can never collide with another process's,
# and :func:`_fp_identified` refuses the disk for it in both directions.
_UNIDENTIFIED_PREFIX = "unidentified-"
_UNIDENTIFIED_ID = f"{_UNIDENTIFIED_PREFIX}{uuid.uuid4().hex}"


def _sweep_domain_id() -> str | None:
    "Return a digest of the sweep, kernel, and layout domains."
    try:
        here = Path(__file__).resolve().parent
        for name in _SWEEP_DOMAIN_FILES:
            if not (here / name).is_file():
                return None
        h = hashlib.sha256()
        h.update(f"sweep-logic-v{_SWEEP_LOGIC_VERSION}".encode())
        kern = _kernel_domain_id()
        if kern is None:
            return None
        h.update(b"kernel\0")
        h.update(kern.encode())
        layout_id = _layout_domain_id()
        if layout_id is None:
            return None
        h.update(b"layout\0")
        h.update(layout_id.encode())
        return h.hexdigest()[:16]
    except Exception:
        return None


# Computed once at import; the modules do not change under a live process.
_SWEEP_DOMAIN_ID = _sweep_domain_id()

# Machine-code ids memoised per serving shape.
_ARTIFACT_IDS: dict[tuple, str] = {}
_ARTIFACT_FATBIN: dict[tuple, str] = {}


def _decode_artifact_id(wrapper) -> str | None:
    "Return the identity of the decode kernel for ``wrapper``."
    try:
        core = wrapper._core
        # The codec build's lane width, and an exact head's own width.
        vec, logical = codec_decode_shape(int(core._head_size))
        shape = (
            int(core._num_heads) // int(core._num_kv_heads),
            vec,
            int(core._k_bw),
            int(core._v_bw),
            _RANGE_SWA if int(getattr(core, "_sliding_window", 0) or 0) else _RANGE_FULL,
            bool(getattr(core, "_fuse_q_rot", False)),
            bool(getattr(core, "_fuse_oscar", False)),
            bool(getattr(core, "_fuse_oscar", False) and not core._o_proj_folded),
            bool(getattr(wrapper, "_vq_mode_k", False)),
            bool(getattr(wrapper, "_vq_mode_v", False)),
            *(() if logical is None else (logical,)),
        )
    except Exception:
        return None
    hit = _ARTIFACT_IDS.get(shape)
    if hit is not None:
        return hit
    # Key on the COMPILE INPUTS, not the built binary. The table lookup runs
    # ahead of the compile on the lazy first-decode path, so a fatbin digest is
    # None exactly when identity is needed, and the caller then degrades to a
    # per-process token that can never match the disk, so the arm re-sweeps and
    # discards its whole table on every boot. The inputs
    # (cache name + kernel source + toolchain + arch) determine the codegen, and
    # unlike the fatbin they are stable across the unbuilt -> built transition,
    # so one boot's table is found by the next.
    ident = dict(
        range_policy=shape[4],
        fuse_q_rot=shape[5],
        fuse_oscar_q=shape[6],
        fuse_oscar_out=shape[7],
        vq_mode_k=shape[8],
        vq_mode_v=shape[9],
        logical_head_dim=(shape[10:] or (None,))[0],
    )
    found = _decode_variant_id_for(*shape[:4], **ident)
    if found is None:
        return None
    # Once the variant IS built, the fatbin must agree with what the key
    # claimed. It is a proxy; this is what stops it drifting unnoticed.
    built = _decode_artifact_id_for(*shape[:4], **ident)
    if built is not None:
        seen = _ARTIFACT_FATBIN.get(shape)
        if seen is None:
            _ARTIFACT_FATBIN[shape] = built
        elif seen != built:
            logger.warning(
                "decode kernel fatbin CHANGED under a stable variant id for shape %r "
                "(%s -> %s); the tuned table is keyed on inputs that no longer "
                "determine the codegen. Refusing the disk cache for this shape.",
                shape,
                seen,
                built,
            )
            return None
    _ARTIFACT_IDS[shape] = found
    return found


def _fp_identified(fp: tuple) -> bool:
    "Return whether ``fp`` has an identified cache identity."
    return not any(str(x).startswith(_UNIDENTIFIED_PREFIX) for x in fp)


def tuning_source_label() -> str:
    """Provenance token for boot logs: the sweep domain a cached table was
    measured under, or a loud marker when that cannot be stated."""
    if _SWEEP_DOMAIN_ID is None:
        return "UNIDENTIFIED (disk cache disabled)"
    return _SWEEP_DOMAIN_ID


def table_picks(table) -> dict[str, list[int]]:
    "Return the distinct resolved autotune picks in ``table``."
    splits: set[int] = set()
    tile_tokens: set[int] = set()
    lbmb: set[int] = set()
    hpw: set[int] = set()
    for v in (table or {}).values():
        try:
            splits.add(int(v[1]))
            tile_tokens.add(int(v[2]))
            lbmb.add(int(v[3]))
            hpw.add(int(v[4]) if len(v) > 4 else _LEGACY_HPW)
        except (IndexError, TypeError, ValueError):
            continue
    return {
        "num_splits": sorted(splits),
        "tile_tokens": sorted(tile_tokens),
        "min_blocks_per_sm": sorted(lbmb),
        "decode_hpw": sorted(hpw),
    }


#: Prefix the bench harness greps for. matrix_core.sh's ``_autotune_evidence``
#: and matrix_persist.py's ``RE_AUTOTUNE`` parse the fields below by name, so
#: this is a contract with those two files, not a free-form log line.
PROVENANCE_MARKER = "[TKV autotune-provenance]"


def provenance_line(fp: tuple, regime: str, table, resolution: dict | None = None) -> str:
    "Format a machine-parseable provenance line for the autotune table."
    picks = table_picks(table)

    def csv(key: str) -> str:
        return ",".join(map(str, picks[key])) or "none"

    res = resolution or {}
    held = sum(1 for v in res.values() if not v.get("resolved", True))
    inherited = sum(1 for v in res.values() if v.get("inherited"))
    return (
        f"{PROVENANCE_MARKER} fp={fingerprint_token(fp)} regime={regime} "
        f"cells={len(table or {})} sweep_src={tuning_source_label()} "
        f"tile_tokens={csv('tile_tokens')} num_splits={csv('num_splits')} "
        f"min_blocks_per_sm={csv('min_blocks_per_sm')} "
        f"resolved={len(res) - held} held={held} inherited={inherited} "
        f"decode_hpw={csv('decode_hpw')}"
    )


#: Fingerprints already announced by :func:`emit_provenance` under ``once``.
_PROVENANCE_EMITTED: set[tuple] = set()


def emit_provenance(fp: tuple, regime: str, table, resolution=None, *, once: bool = False) -> bool:
    "Emit table provenance and return whether it was logged."
    if once:
        key = fp
        if key in _PROVENANCE_EMITTED:
            return False
        _PROVENANCE_EMITTED.add(key)
    logger.info(provenance_line(fp, regime, table, resolution=resolution))
    return True


def fingerprint_token(fp: tuple) -> str:
    "Return a short token for ``fp`` or its unidentified marker."
    if not _fp_identified(fp):
        return _UNIDENTIFIED_ID
    return _fingerprint_sha8(fp)


def _build_id(wrapper=None) -> str:
    "Return the tuning-surface identity, or an unidentified token."
    art = _decode_artifact_id(wrapper) if wrapper is not None else None
    if art is None or _SWEEP_DOMAIN_ID is None:
        return _UNIDENTIFIED_ID
    return f"art{art}+swp{_SWEEP_DOMAIN_ID}"


def _capability(device) -> tuple[int, int] | None:
    """The device's compute capability; None off CUDA."""
    if not torch.cuda.is_available():
        return None
    return tuple(torch.cuda.get_device_capability(device))


def _autotune_fingerprint(wrapper, kv_cache) -> tuple:
    "Return the fingerprint identifying the autotune table configuration."
    sw = int(getattr(wrapper._core, "_sliding_window", 0) or 0)
    fp = (
        torch.cuda.get_device_name(kv_cache.device),
        int(wrapper._core._num_kv_heads),
        int(wrapper._core._head_size),
        int(wrapper._core._d_pad),
        int(wrapper._num_sms),
        int(wrapper._core._k_bw),
        int(wrapper._core._v_bw),
        int(kv_cache.shape[1]),
        sw,
        _build_id(wrapper),
    )
    loader = str(getattr(wrapper._core, "_decode_loader", _DECODE_LOADER_TKV))
    if loader != _DECODE_LOADER_TKV:
        fp = fp + (loader,)
    # The ring build (its own kernel) keys apart only when on: ring-free keys stay.
    from tkv.runtime._autotune_ring import ring_fingerprint_fields, ring_window
    from tkv.runtime._autotune_table_grid import table_grid_fingerprint_fields
    from tkv.runtime.decode_plan import balance_fingerprint_fields

    swa_direct: tuple = ()
    if sw and loader == _DECODE_LOADER_TKV:
        from tkv.kernels.turbo_attn_decode_swa import swa_direct_fingerprint_fields

        swa_direct = swa_direct_fingerprint_fields(
            wrapper,
            _capability(kv_cache.device),
            ring_window=ring_window(wrapper._core) or 0,
        )

    return (
        fp
        + balance_fingerprint_fields()
        + ring_fingerprint_fields(wrapper._core)
        + table_grid_fingerprint_fields(wrapper._core)
        + swa_direct
        + score_mod_fingerprint_fields(wrapper._core, getattr(wrapper, "_impl", None))
    )


def _autotune_cache_path(fp: tuple) -> Path:
    """Disk path that backs the cached splits table for ``fp``."""
    return _AUTOTUNE_DISK_DIR / f"splits-{_fingerprint_sha8(fp)}.json"


def warm_start_incumbents(fp: tuple, legal: set) -> tuple[dict, dict, int]:
    "Return eligible prior picks as incumbents for a fresh sweep."
    found = _find_prior_table(fp)
    if found is None:
        return {}, {}, 0
    table, resolution, gen = found
    incumbents: dict = {}
    meta: dict = {}
    dropped_illegal: list = []
    dropped_stale = 0
    for cell, cfg in table.items():
        if cfg not in legal:
            dropped_illegal.append((cell, cfg))
            continue
        res = resolution.get(cell) or {}
        held_since = int(res.get("held_since_generation", gen))
        if not res.get("resolved", True) and (gen - held_since) >= _RECONTEST_GENERATIONS:
            dropped_stale += 1
            continue
        incumbents[cell] = cfg
        meta[cell] = {"held_since_generation": held_since, "prior_resolved": res.get("resolved")}
    if dropped_illegal:
        head = ", ".join(f"{c}->{g}" for c, g in dropped_illegal[:4])
        logger.warning(
            "TKV warm start: %d inherited pick(s) are not candidates in the live "
            "ladder and will be cold-swept (%s%s). This is expected when the sweep "
            "domain changed; it is a BUG if the ladder is unchanged.",
            len(dropped_illegal),
            head,
            "..." if len(dropped_illegal) > 4 else "",
        )
    if dropped_stale:
        logger.info(
            "TKV warm start: %d held cell(s) hit the %d-generation re-contest "
            "ceiling and will be measured fresh.",
            dropped_stale,
            _RECONTEST_GENERATIONS,
        )
    return incumbents, meta, gen


def _tkv_version() -> str:
    """Package version, recorded on a saved table as provenance."""
    try:
        return get_version()
    except Exception:
        return "unknown"


def _sweep_domain_of(build_id: str) -> str | None:
    "Return the sweep-domain portion of ``build_id``, if present."
    marker = "+swp"
    at = build_id.find(marker)
    if at < 0:
        return None
    return build_id[at + len(marker) :]


def _same_surface(a: list[str], b: tuple) -> bool:
    "Return whether fingerprints describe the same surface under different kernels."
    b_s = list(map(str, b))
    if len(a) != len(b_s) or len(b_s) <= _BUILD_ID_INDEX:
        return False
    if a[_BUILD_ID_INDEX] == b_s[_BUILD_ID_INDEX]:
        return False  # same kernel — that is an exact hit, not a warm start
    # An unidentified build id has no sweep domain, so it can neither offer nor
    # accept a prior — the same refusal :func:`_fp_identified` applies to the
    # exact cache, which this path had been reading around.
    prior_domain = _sweep_domain_of(a[_BUILD_ID_INDEX])
    live_domain = _sweep_domain_of(b_s[_BUILD_ID_INDEX])
    if prior_domain is None or live_domain is None or prior_domain != live_domain:
        return False
    return all(x == y for i, (x, y) in enumerate(zip(a, b_s, strict=True)) if i != _BUILD_ID_INDEX)


def _find_prior_table(fp: tuple) -> tuple[dict, dict, int] | None:
    "Return the best prior table for ``fp``, or ``None``."
    # Same refusal the exact cache applies in both directions
    # (:func:`_fp_identified`): a table whose kernel cannot be named is worse
    # than no table. This path reads the disk too, and had no such guard.
    if not _fp_identified(fp):
        return None
    best: tuple[int, float, dict, dict] | None = None
    try:
        paths = sorted(_AUTOTUNE_DISK_DIR.glob("splits-*.json"))
        baked = _baked_tune_dir()
        if baked is not None and baked.is_dir():
            paths += sorted(baked.glob("splits-*.json"))
    except Exception:
        return None
    for path in paths:
        try:
            raw = json.loads(path.read_text())
        except Exception:
            continue
        if not isinstance(raw.get("fingerprint"), list) or not _same_surface(
            raw["fingerprint"], fp
        ):
            continue
        if int(raw.get("version", 0)) != _AUTOTUNE_TABLE_VERSION:
            # A prior from an older schema was swept over a narrower ladder
            # (v9 has no ``hpw``) and older still carry no generation, so
            # none can state what its picks were contested against.
            continue
        table: dict[tuple[int, int], tuple[str, int, int, int, int]] = {}
        for k, v in (raw.get("table") or {}).items():
            if isinstance(k, str) and ":" in k and len(v) == 5:
                bs, ks = k.split(":", 1)
                table[(int(bs), int(ks))] = (str(v[0]), *(int(x) for x in v[1:5]))
        if not table:
            continue
        res = {}
        for k, v in (raw.get("resolution") or {}).items():
            if isinstance(k, str) and ":" in k:
                bs, ks = k.split(":", 1)
                res[(int(bs), int(ks))] = v
        gen = int(raw.get("generation", 0))
        try:
            mtime = path.stat().st_mtime
        except Exception:
            mtime = 0.0
        if best is None or (gen, mtime) > (best[0], best[1]):
            best = (gen, mtime, table, res)
    if best is None:
        return None
    return best[2], best[3], best[0]


def _parse_table_document(
    raw: dict,
) -> dict[tuple[int, int], tuple[str, int, int, int, int]] | None:
    """A split table's rows from its JSON document (any schema this tkv reads), or ``None``."""
    version = int(raw.get("version", 0))
    if version not in (
        _AUTOTUNE_TABLE_VERSION,
        _AUTOTUNE_TABLE_VERSION_V9,
        _AUTOTUNE_TABLE_VERSION_V8,
        _AUTOTUNE_TABLE_VERSION_V7,
    ):
        return None
    # Row width per schema, and what each older one is missing.
    width = {_AUTOTUNE_TABLE_VERSION_V7: 3, _AUTOTUNE_TABLE_VERSION: 5}.get(version, 4)
    out: dict[tuple[int, int], tuple[str, int, int, int, int]] = {}
    for k, v in raw["table"].items():
        # Schema: key = "batch:bucket"; value = [kind, splits,
        # tile_tokens, min_blocks_per_sm, hpw] (v10), without hpw
        # (v8/v9), or without minBlocks either (v7). Older schema
        # versions are rejected above.
        if not isinstance(k, str) or ":" not in k:
            return None
        batch_s, bucket_s = k.split(":", 1)
        if len(v) != width:
            return None
        if width == 3:
            v = [*v, _LEGACY_MIN_BLOCKS_PER_SM]
        if width <= 4:
            v = [*v, _LEGACY_HPW]
        kind, splits, tt, lbmb, hpw = v[0], int(v[1]), int(v[2]), int(v[3]), int(v[4])
        if kind not in (_VARIANT_SPLITK, _VARIANT_SWA_SPLITK):
            return None
        out[(int(batch_s), int(bucket_s))] = (str(kind), splits, tt, lbmb, hpw)
    return out


def _load_cached_table(
    fp: tuple,
) -> dict[tuple[int, int], tuple[str, int, int, int, int]] | None:
    "Load the cached splits table for ``fp``, or return ``None``."
    if not _fp_identified(fp):
        return None
    path = _readable_table_path(_autotune_cache_path(fp))
    if path is None:
        return None
    try:
        raw = json.loads(path.read_text())
        if raw.get("fingerprint") != list(map(str, fp)):
            return None
        return _parse_table_document(raw)
    except json.JSONDecodeError as e:
        # Truncated / corrupt cache — delete so the next save lands a
        # clean copy rather than re-tripping this same warning forever.
        logger.warning("TKV autotune cache corrupt (%s): %s — removing", path, e)
        if _is_writable_table(path):
            with contextlib.suppress(FileNotFoundError):
                path.unlink()
        return None
    except Exception as e:
        logger.warning("TKV autotune cache read failed (%s): %s", path, e)
        return None


def _save_cached_table(
    fp: tuple,
    table: dict[tuple[int, int], tuple[str, int, int, int, int]],
    *,
    resolution: dict[tuple[int, int], dict] | None = None,
    generation: int = 0,
) -> None:
    "Save the autotune splits table for ``fp`` to disk."
    if not _fp_identified(fp):
        return
    path = _autotune_cache_path(fp)
    try:
        payload = json.dumps(
            {
                "version": _AUTOTUNE_TABLE_VERSION,
                "fingerprint": list(map(str, fp)),
                "generation": int(generation),
                "tkv_version": _tkv_version(),
                "table": {
                    f"{int(k[0])}:{int(k[1])}": [v[0], *(int(x) for x in v[1:5])]
                    for k, v in table.items()
                },
                "resolution": {
                    f"{int(k[0])}:{int(k[1])}": v for k, v in (resolution or {}).items()
                },
            },
            indent=2,
        )
        _atomic_write_text(path, payload)
    except Exception as e:
        logger.warning("TKV autotune cache write failed (%s): %s", path, e)
