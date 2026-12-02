# SPDX-License-Identifier: BSD-3-Clause
#
# Owned hard-fork of Dao-AILab/flash-attention's CuTeDSL forward pass
# (``flash_attn.cute``, FlashAttention-4 era), SM80-class only (Ampere, Ada
# sm_89, Blackwell GeForce sm_120 — all share the SM80
# mma.sync.aligned.m16n8k16 mainloop). The Hopper SM90 WGMMA path, the
# Blackwell SM100 tcgen05 path, and the entire backward pass are NOT forked.
#
# This is a FORK, not a pristine vendor snapshot: three files carry local
# patches (head-dim predicate profile in ``pack_gqa``, cutlass-DSL
# cross-version shims in ``utils`` and ``softmax``). Per-file provenance —
# upstream source path, pinned commit, and a verbatim-vs-patched flag — is
# tracked in ``UPSTREAM.md``; that is what makes a future upstream sync
# mechanical. BSD-3-Clause: see ``LICENSE``.
#
# Import through the owned seam :mod:`tkv.kernels.cute`, not this package
# directly. The Arbi native mainline (``ArbiAttentionForward`` /
# ``ArbiAttentionForwardBypass`` / ``ArbiAttentionForwardHybrid``) is the
# only consumer; no forward-pass class lives here — the kernels own their
# mainloop, epilogue and base class.
#
# What lives here:
#   mask softmax seqlen_info block_info pack_gqa named_barrier block_sparsity
#   tile_scheduler utils ampere_helpers cute_dsl_utils fast_math
#
# Import contract: modules here import each other with plain relative
# imports (``from . import utils``) and must NEVER import the parent seam
# ``tkv.kernels.cute`` (would cycle). This ``__init__`` stays import-light.
