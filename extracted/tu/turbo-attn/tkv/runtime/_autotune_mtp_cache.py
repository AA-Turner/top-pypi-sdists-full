# SPDX-License-Identifier: Apache-2.0
"MTP split-K autotune table fingerprinting and disk I/O."

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
from pathlib import Path

from tkv.config import tkv_flags

# THE flag set that keys every MTP tuning record — shipped artifact and
# node-local table alike. Imported, never mirrored (see
# :data:`_MTP_DISPATCH_FLAGS`).
from tkv.kernels.decode_tune import FINGERPRINT_FLAGS as _FINGERPRINT_FLAGS
from tkv.runtime import _autotune_cache
from tkv.runtime._autotune_cache import (
    _DOMAIN_PROBE_BLOCK_M,
    _DOMAIN_PROBE_GQA,
    _DOMAIN_PROBE_VECS,
    _UNIDENTIFIED_ID,
    _autotune_fingerprint,
    _fp_identified,
    _tkv_version,
)
from tkv.runtime._autotune_io import _atomic_write_text, _fingerprint_sha8

logger = logging.getLogger(__name__)


# MTP split-K table schema. Keys are ``"num_seqs:seq_len_bucket"``, values
# are ``[splits, tile_tokens]``, and the payload carries ``flag_names``:
# the NAMES of the dispatch flags the table was keyed on. The fingerprint
# tuple already carries their VALUES, so a value change misses on its own;
# the names catch the other half — a build that GAINS or LOSES a knob,
# which nothing derived from the build's own flag list can see.
#
# Any other version is refused outright rather than widened: a payload
# written under a narrower key was measured with the missing axes pinned,
# so there is no value to recover for the axes it does not carry, and
# loading one would let a table claim to be measured over a grid it was
# never swept on.
_MTP_AUTOTUNE_TABLE_VERSION = 4

# Config that decides what the MTP decode kernel IS and how it is
# LAUNCHED, and therefore what a timing of it means. Named explicitly
# rather than derived, because the set is a claim about the kernel that a
# reader must be able to check. Absent names are recorded as ``absent``:
# a knob this build does not have is a different tuning surface from one
# that has it, so the two never share a table.
#
#   reduce_nwarps / reduce_wave_threshold — phase-2 reduce width, whose
#     cost scales with the partial count and so with num_splits itself;
#   min_blocks_per_sm / target_blocks / smem_half — the register cap and
#     shared-memory carveout that set resident CTAs/SM. Residency moves
#     the split optimum — more resident CTAs saturate the device at a
#     different split count — and neither
#     the register count nor the carveout reaches ``_build_id``: the
#     carveout is a runtime ``cudaFuncSetAttribute`` and changes no
#     codegen at all. Without these, a table swept at one residency is
#     served unchanged after residency flips, under a provenance line
#     claiming it was measured.
#   row_tile — multiplies the MTP grid by the row-group count, so a
#     num_splits picked under one setting names a different CTA count
#     under the other, AND it is a COMPILE key
#     (``MtpUnifiedSplitKCompileArgs.row_tile``).
#
# NOT enumerated here. The set is :data:`decode_tune.FINGERPRINT_FLAGS`,
# imported rather than mirrored: a duplicated list drifts, and a knob that
# keys one reader's table but not the other's leaves a cached table
# outliving the change it was measured without. One list, two readers, no
# drift.
_MTP_DISPATCH_FLAGS = _FINGERPRINT_FLAGS


#: The last digest taken, and what it was taken of. A boot asks for it once for every launch it binds.
_ROW_TILE_DIGEST: list = [None, ""]


def _mtp_row_tile_behaviour_id() -> str:
    "Digest of MTP row-tile behavior over a fixed grid."
    try:
        from tkv.kernels import turbo_attn_decode as decode

        resolver = decode.mtp_row_tile_for_shape
        # Everything the resolver answers by besides its arguments.
        of = (tkv_flags(), resolver, decode._VERIFY_MMA, decode.verify_mma_smem_budget())
        if _ROW_TILE_DIGEST[0] == of:
            return _ROW_TILE_DIGEST[1]
        h = hashlib.sha256()
        for vec in _DOMAIN_PROBE_VECS:
            for gqa in _DOMAIN_PROBE_GQA:
                for bm in _DOMAIN_PROBE_BLOCK_M:
                    for tt in (gqa, 2 * gqa):
                        h.update(f"{resolver(bm, gqa, vec, tt)};".encode())
        _ROW_TILE_DIGEST[:] = of, h.hexdigest()[:8]
        return _ROW_TILE_DIGEST[1]
    except Exception:
        # Unknowable is not "unchanged": a key that cannot name the
        # resolver must not collide with one that can.
        return _UNIDENTIFIED_ID


def _mtp_dispatch_id() -> str:
    "Readable digest of MTP dispatch and residency configuration."
    flags = tkv_flags()
    named = ",".join(f"{name}={getattr(flags, name, 'absent')}" for name in _MTP_DISPATCH_FLAGS)
    return f"{named},row_tile_fn={_mtp_row_tile_behaviour_id()}"


def _mtp_autotune_fingerprint(wrapper, kv_cache, mtp_block_m: int) -> tuple:
    "Fingerprint for the MTP split-K table, extending the base fingerprint with MTP shape and dispatch identity."
    base = _autotune_fingerprint(wrapper, kv_cache)
    return base + ("mtp", int(mtp_block_m), _mtp_dispatch_id())


def _mtp_cache_path(fp: tuple) -> Path:
    "Return the disk path for the MTP split-K table keyed by `fp`."
    return _autotune_cache._AUTOTUNE_DISK_DIR / f"mtp-splits-{_fingerprint_sha8(fp)}.json"


def _load_cached_mtp_table(fp: tuple) -> dict[tuple[int, int], tuple[int, int]] | None:
    "Read a cached MTP table, returning `None` on a miss or mismatch."
    if not _fp_identified(fp):
        return None
    path = _autotune_cache._readable_table_path(_mtp_cache_path(fp))
    if path is None:
        return None
    try:
        raw = json.loads(path.read_text())
        if int(raw.get("version", 0)) != _MTP_AUTOTUNE_TABLE_VERSION:
            return None
        stored_names = list(raw.get("flag_names") or [])
        if stored_names != list(_MTP_DISPATCH_FLAGS):
            logger.warning(
                "TKV mtp-autotune cache %s was keyed on flags %s but this build "
                "keys on %s — refusing it and re-sweeping. A tuning record whose "
                "key-set differs from the build's is unmatchable, not merely stale.",
                path,
                stored_names,
                list(_MTP_DISPATCH_FLAGS),
            )
            return None
        if raw.get("fingerprint") != list(map(str, fp)):
            return None
        out: dict[tuple[int, int], tuple[int, int]] = {}
        for k, v in raw["table"].items():
            if not isinstance(k, str) or ":" not in k:
                return None
            if not isinstance(v, (list, tuple)) or len(v) != 2:
                return None
            seqs_s, bucket_s = k.split(":", 1)
            out[(int(seqs_s), int(bucket_s))] = (int(v[0]), int(v[1]))
        return out
    except json.JSONDecodeError as e:
        logger.warning("TKV mtp-autotune cache corrupt (%s): %s — removing", path, e)
        if _autotune_cache._is_writable_table(path):
            with contextlib.suppress(FileNotFoundError):
                path.unlink()
        return None
    except Exception as e:
        logger.warning("TKV mtp-autotune cache read failed (%s): %s", path, e)
        return None


def _save_cached_mtp_table(fp: tuple, table: dict[tuple[int, int], tuple[int, int]]) -> None:
    "Persist the MTP autotune table for `fp` to disk."
    if not _fp_identified(fp):
        return
    path = _mtp_cache_path(fp)
    try:
        payload = json.dumps(
            {
                "version": _MTP_AUTOTUNE_TABLE_VERSION,
                "fingerprint": list(map(str, fp)),
                "flag_names": list(_MTP_DISPATCH_FLAGS),
                "tkv_version": _tkv_version(),
                "table": {
                    f"{int(k[0])}:{int(k[1])}": [int(v[0]), int(v[1])] for k, v in table.items()
                },
            },
            indent=2,
        )
        _atomic_write_text(path, payload)
    except Exception as e:
        logger.warning("TKV mtp-autotune cache write failed (%s): %s", path, e)
