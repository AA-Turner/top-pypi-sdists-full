import pytest
import torch

from vit_pytorch.vggt import VGGT, VGGTOutput
from vit_pytorch.ttt_wrapper import TTTWrapper


def make_small_vggt(**kwargs):
    defaults = dict(
        patch_size = 4,
        dim = 32,
        depth = 4,
        heads = 4,
        dim_head = 8,
        dense_dim = 16,
        camera_depth = 1,
        camera_iters = 2,
        num_scales = 2,
        enable_track = False
    )
    defaults.update(kwargs)
    return VGGT(**defaults)


@pytest.mark.parametrize('attn_res', (False, True))
def test_vggt_original_backwards_compat(attn_res):
    model = make_small_vggt(attn_res = attn_res, enable_track = True, track_dim = 16, track_depth = 1, track_iters = 2)
    images = torch.randn(2, 3, 3, 16, 16)
    queries = torch.rand(2, 5, 2) * 15.

    out = model(images, query_points = queries)
    assert isinstance(out, VGGTOutput)
    assert out.pose_enc.shape == (2, 3, 9)
    assert len(out.pose_enc_list) == 2
    assert out.depth.shape == (2, 3, 16, 16, 1)
    assert out.depth_conf.shape == (2, 3, 16, 16)
    assert out.world_points.shape == (2, 3, 16, 16, 3)
    assert out.world_points_conf.shape == (2, 3, 16, 16)
    assert out.tracks.shape == (2, 3, 5, 2)

    loss = out.pose_enc.pow(2).mean() + out.depth.mean() + out.world_points.pow(2).mean() + out.tracks.pow(2).mean()
    loss.backward()
    assert model.aggregator.camera_token.grad is not None


@pytest.mark.parametrize('attn_res', (False, True))
def test_permutation_equivariance_exact(attn_res):
    torch.manual_seed(0)
    images = torch.randn(2, 5, 3, 16, 16)
    perm = torch.tensor([3, 0, 4, 1, 2])
    inv_perm = torch.argsort(perm)

    model = make_small_vggt(permutation_equivariant = True, attn_res = attn_res).eval()

    with torch.no_grad():
        out_orig = model(images)
        out_perm = model(images[:, perm])

    assert torch.allclose(out_orig.pose_enc, out_perm.pose_enc[:, inv_perm], atol = 1e-5)
    assert torch.allclose(out_orig.depth, out_perm.depth[:, inv_perm], atol = 1e-5)
    assert torch.allclose(out_orig.depth_conf, out_perm.depth_conf[:, inv_perm], atol = 1e-5)
    assert torch.allclose(out_orig.world_points, out_perm.world_points[:, inv_perm], atol = 1e-5)
    assert torch.allclose(out_orig.world_points_conf, out_perm.world_points_conf[:, inv_perm], atol = 1e-5)


def test_original_vggt_breaks_permutation_equivariance():
    torch.manual_seed(0)
    images = torch.randn(1, 4, 3, 16, 16)
    perm = torch.tensor([2, 0, 3, 1])
    inv_perm = torch.argsort(perm)

    model = make_small_vggt(permutation_equivariant = False).eval()

    with torch.no_grad():
        out_orig = model(images)
        out_perm = model(images[:, perm])

    assert not torch.allclose(out_orig.pose_enc, out_perm.pose_enc[:, inv_perm], atol = 1e-3)


def test_permutation_equivariant_compatible_with_ttt_wrapper():
    vggt = make_small_vggt(permutation_equivariant = True)
    model = TTTWrapper(
        vggt,
        ttt_modules = [global_layer[3] for _, global_layer in vggt.aggregator.layers],
        ttt_lr = 0.2,
        chunk_size = 3,
        chunk_overlap = 1
    )

    video = torch.randn(2, 5, 3, 16, 16)
    out = model(video)
    assert out.pose_enc.shape == (2, 5, 9)
    assert out.world_points.shape == (2, 5, 16, 16, 3)

    (out.pose_enc.pow(2).mean() + out.world_points.pow(2).mean()).backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
