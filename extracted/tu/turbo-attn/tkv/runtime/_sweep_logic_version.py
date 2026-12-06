# SPDX-License-Identifier: Apache-2.0
"Defines the sweep-logic version and reviewed files."

from __future__ import annotations

#: Sweep-domain modules, whose bytes the review trip-wire hashes.
#:
#: Lives HERE, in the stdlib-only leaf, so there is exactly one copy.
#: ``_autotune_cache`` re-exports it for the fingerprint,
#: ``tests/test_sweep_domain_logic_version.py`` reads it, and
#: ``scripts/record_sweep_domain_digest.py`` loads this file directly (it
#: runs outside a torch env, so it cannot import the package). One copy is
#: what keeps the recorded digest and the hashed set over the same files, so
#: the trip-wire can always be satisfied by running the tool it names.
#:
#: ``_autotune_sweep`` owns the cell grid and ``_autotune_ladder`` the
#: single-token candidate ladder (split out of it),
#: ``_autotune_timing`` owns the ranking method, and ``_autotune_collapse``
#: REWRITES the winner of every cell it covers — so all three change which
#: config a table stores.
_SWEEP_DOMAIN_FILES = (
    "_autotune_sweep.py",
    "_autotune_ladder.py",
    "_autotune_timing.py",
    "_autotune_collapse.py",
    # The candidate cells themselves live below the runtime; an edit there moves the ladder.
    "../kernels/decode_cells.py",
)

# Bump ONLY when an edit to a file in ``_SWEEP_DOMAIN_FILES``
# (``_autotune_sweep.py`` / ``_autotune_timing.py``) actually changes SWEEP
# BEHAVIOUR: which candidates are tried (a ladder/grid constant, e.g.
# ``_MTP_AUTOTUNE_BATCHES``), what order they run in, or the
# timing/stopping methodology (iters, repeats, prune/confirm ratios, timing
# windows). Anything that cannot move which config wins — a print, a
# comment, a docstring, a rename — must NOT bump this: bumping it
# re-invalidates every persisted splits-table fleet-wide. Sibling of
# ``_AUTOTUNE_TABLE_VERSION`` in ``_autotune_cache.py``, but for the SWEEP
# LOGIC identity rather than the on-disk table schema.
#
# Changing the DEFAULT of a flag the sweep branches on is a bump when, and
# only when, nothing else can reach the stale table. A collapse the sweep
# stops applying leaves cells that still hold the collapsed answer; served
# to a boot that now expects each cell's own measured pick, that is not
# wrong, it is silently slower — and where the price of the collapse is the
# reason the default moved, silently keeping it defeats the change. A
# setting that moves ``_kernel_domain_id`` (see ``_autotune_cache``) needs
# no bump: its two states already land on different fingerprints, which
# separates them without invalidating either. Both collapses are opt-in
# (``TKV_DECODE_BATCH_INVARIANT``, ``TKV_TILE_WIDTH_INVARIANT``); the
# tile-width one needs no version of its own because it moves
# ``mtp_tile_tokens_for_shape``, and so ``_kernel_domain_id``, so its two
# states already key different tables.
# 16: the SIMT cells timed beside the tensor-core body are pruned per shape
# (_autotune_ladder._SIMT_KEEPERS), so a v15 table can name a cell no bake
# builds any more.
# 17: exclude the known-spilling sm_120 D=256 bypass one-warp MMA cell from
# that device's ladder, so stale sm_120 tables cannot continue to select it.
# 18: a full-attention codec cell at batch > 1 is timed walking the
# length-balanced work list (tkv.runtime.decode_plan), as served, with its
# planned reduce (none at one split).
_SWEEP_LOGIC_VERSION = 18

# sha256 of the reviewed sweep-domain files' bytes, recorded at the last
# commit that deliberately looked at them. Not read by ``_sweep_domain_id``
# — it exists so ``test_sweep_domain_files_reviewed`` (see
# tests/test_sweep_domain_logic_version.py) can force a conscious
# bump-or-not decision on every edit to either file: it fails whenever the
# live sha256 drifts, until a human reruns
# ``scripts/record_sweep_domain_digest.py`` to refresh it.
_SWEEP_DOMAIN_FILES_DIGEST = "a54ec4355fcaf1b5ece177b00a87638819ec800f765b4f8f26c9f49e535c11e2"
