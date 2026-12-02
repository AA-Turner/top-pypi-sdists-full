"""Whether the CuTeDSL codec fill stages its scalar codebooks in shared memory.

The synchronous codec fills gather one centroid per element. A CTA-resident
copy turns those gathers into LDS; without one they are LDG through L1, where a
codebook of a few hundred floats stays resident. The copy costs shared memory
beside the K/V/Q tiles, and the head-dim-128 codec tiles leave room for two CTAs
per SM on an sm_89 with a table of up to :data:`SMEM_MAX_ENTRIES` fp32 entries
per side, not with the 128- or 256-entry tables of 7- and 8-bit codes: staging
those drops the kernel to one CTA per SM, which costs far more than the gathers
save. Group-2 VQ tables keep their own fp16 staging.
"""

from __future__ import annotations

#: Largest scalar codebook (entries per side) the fill stages in shared memory.
SMEM_MAX_ENTRIES = 64


def stages_codebook(k_bit_width: int, v_bit_width: int, vq_mode_k: bool, vq_mode_v: bool) -> bool:
    """Whether every scalar side's codebook is small enough to stage (a VQ side
    always stages, at fp16)."""
    return all(
        vq or (1 << int(bw)) <= SMEM_MAX_ENTRIES
        for bw, vq in ((k_bit_width, vq_mode_k), (v_bit_width, vq_mode_v))
    )
