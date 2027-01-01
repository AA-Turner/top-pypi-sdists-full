"""Differential checks for streamed encoder weights and their shared workspace."""
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from parallax import _relative, esm3di


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required")
@pytest.mark.parametrize('group', (1, 32, 128))
def test_signed_codes_and_half_scales_round_once_on_a_side_stream(group):
    if not torch.cuda.is_bf16_supported():
        pytest.skip('CUDA bfloat16 unavailable')
    with torch.cuda.stream(torch.cuda.Stream()):
        codes = torch.arange(-128, 128, device='cuda', dtype=torch.int8)
        scales = torch.tensor([0., -0., 2**-24, 1+2**-10, 1+2**-8, 65504.],
                              dtype=torch.float16, device='cuda')
        codes = codes.expand(len(scales), -1).contiguous()
        scales = scales[:, None].expand(-1, 256//group).contiguous()
        packed = _relative._GroupProjection(codes, scales.view(torch.int16))
        packed.to(dtype=torch.bfloat16)
        want = (codes.reshape(-1, group).float() * scales.reshape(-1, 1).float()).bfloat16()
        got = packed.weight
        assert got.shape == codes.shape
        assert torch.equal(got.view(torch.int16), want.view_as(codes).view(torch.int16))


def test_float_head_scratch_does_not_alias_hidden_or_overrun_buffer():
    shape = (5, 7, 16)
    hidden = torch.randn(*shape).bfloat16()
    mask = torch.randint(0, 2, (shape[0], 1, shape[1]))
    arena = torch.ones(3*hidden.numel()+1, dtype=torch.bfloat16)
    block = SimpleNamespace(_pk_big_buf=arena)
    view, scratch = esm3di._head_storage(block, shape)
    view.copy_(hidden)
    with torch.no_grad():
        for head in (esm3di.MaskedProstT5CNN3DiHead(16), esm3di.MaskedResConvPSSMHead(16, 32)):
            head.eval()
            want = head(hidden, mask)
            assert torch.equal(head(view, mask, _scratch=scratch), want)
            assert torch.equal(view, hidden) and arena[-1] == 1
    block._pk_big_buf = arena[:-2]
    assert esm3di._head_storage(block, shape) == (None, None)
