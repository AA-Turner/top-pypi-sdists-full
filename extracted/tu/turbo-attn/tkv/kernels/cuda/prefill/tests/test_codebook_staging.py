"""The CuTeDSL codec fill stages a scalar codebook in shared memory only while it
is narrow enough to keep two head-dim-128 CTAs per SM."""

import pytest

from tkv.kernels.cuda.prefill.codebook_staging import SMEM_MAX_ENTRIES, stages_codebook


@pytest.mark.parametrize("bw", [2, 3, 4, 5, 6])
def test_narrow_scalar_codebooks_stage(bw):
    assert stages_codebook(bw, bw, False, False)


@pytest.mark.parametrize("bw", [7, 8])
def test_wide_scalar_codebooks_read_through_l1(bw):
    assert not stages_codebook(bw, bw, False, False)
    # One wide side is enough: the two tables share the CTA's budget.
    assert not stages_codebook(4, bw, False, False)
    assert not stages_codebook(bw, 4, False, False)


def test_vq_sides_keep_their_staging():
    assert stages_codebook(4, 4, True, True)
    assert stages_codebook(4, 3, True, False)


def test_the_bound_is_the_six_bit_table():
    assert SMEM_MAX_ENTRIES == 1 << 6
