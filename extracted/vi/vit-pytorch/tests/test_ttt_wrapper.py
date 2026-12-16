import pytest
import torch
import torch.nn.functional as F

from vit_pytorch.vit import ViT
from vit_pytorch.simple_vit import SimpleViT
from vit_pytorch.vit_3d import ViT as ViT3D
from vit_pytorch.simple_vit_3d import SimpleViT as SimpleViT3D
from vit_pytorch.vit_nd import ViTND
from vit_pytorch.vggt import VGGT, VGGTOutput
from vit_pytorch.ttt_wrapper import TTTWrapper


@pytest.mark.parametrize('ttt_use_muon', (False, True))
@pytest.mark.parametrize('use_low_rank', (False, True))
def test_ttt_wrapper_simple_vit_e2e(ttt_use_muon, use_low_rank):
    vit = SimpleViT(
        image_size = 32,
        patch_size = 8,
        num_classes = 8,
        dim = 32,
        depth = 4,
        heads = 4,
        dim_head = 8,
        mlp_dim = 64
    )

    # penultimate two feedforwards (auto-expands each FeedForward -> w1, w2 Linears)
    penultimate_ffs = [ff for _, ff in vit.transformer.layers[-3:-1]]

    ttt_kw = (
        dict(ttt_low_rank_modules = ((vit.transformer.layers[-2][1].net[3], 8),))
        if use_low_rank else
        dict(ttt_modules = penultimate_ffs)
    )

    model = TTTWrapper(
        vit,
        ttt_lr = 0.2,
        ttt_wd = 0.01,
        ttt_use_muon = ttt_use_muon,
        ttt_muon_lr = 0.05,
        tbptt_steps = 2,
        **ttt_kw
    )

    if not use_low_rank:
        assert len(model.ttt_wrappers) == 4 # 2 feedforwards x (w1, w2)

    video = torch.randn(2, 4, 3, 32, 32)
    logits = model(video)
    assert logits.shape == (2, 4, 8)

    logits.pow(2).mean().backward()
    assert model.ttt_latent_loss.predictor[-1].weight.grad is not None
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None

    # online step-by-step streaming and memory effect

    model.eval()
    other_frame0 = torch.randn_like(video[:1, 0])

    model.init_memory(1)
    _ = model.step(video[:1, 0])
    out_a = model.step(video[:1, 1], update = False)

    model.init_memory(1)
    _ = model.step(other_frame0)
    out_b = model.step(video[:1, 1], update = False)

    assert not torch.allclose(out_a, out_b)

    model.reset()
    for mod in model.ttt_wrappers:
        assert mod.batch_params is None
        assert mod.init_batch_params is None


def test_ttt_wrapper_vit_with_dropout():
    vit = ViT(
        image_size = 32,
        patch_size = 8,
        num_classes = 8,
        dim = 32,
        depth = 4,
        heads = 4,
        dim_head = 8,
        mlp_dim = 64,
        dropout = 0.1
    )

    model = TTTWrapper(
        vit,
        ttt_modules = [ff for _, ff in vit.transformer.layers[-3:-1]],
        ttt_lr = 0.2
    )
    assert len(model.ttt_wrappers) == 4

    video = torch.randn(2, 4, 3, 32, 32)
    logits = model(video)
    assert logits.shape == (2, 4, 8)
    logits.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)


@pytest.mark.parametrize('cls', (SimpleViT3D, ViT3D))
def test_ttt_wrapper_3d_vit(cls):
    vit3d = cls(
        image_size = 16,
        image_patch_size = 8,
        frames = 4,
        frame_patch_size = 2,
        num_classes = 8,
        dim = 32,
        depth = 4,
        heads = 4,
        dim_head = 8,
        mlp_dim = 64
    )

    # 3D ViT is channels-first (b c T h w) -> chunk along seq_dim = 2
    model = TTTWrapper(
        vit3d,
        ttt_modules = [ff for _, ff in vit3d.transformer.layers[-3:-1]],
        seq_dim = 2,
        chunk_size = 4,
        ttt_lr = 0.2
    )
    assert len(model.ttt_wrappers) == 4

    video = torch.randn(2, 3, 12, 16, 16) # 3 chunks of 4 frames
    logits = model(video)
    assert logits.shape == (2, 3, 8)
    logits.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None


def test_ttt_wrapper_nd_vit():
    vit_nd = ViTND(
        ndim = 4,
        input_shape = (4, 8, 8, 8),
        patch_size = (2, 4, 4, 4),
        num_classes = 10,
        dim = 32,
        depth = 4,
        heads = 4,
        dim_head = 8,
        mlp_dim = 64,
        causal_dims = (0,)
    )

    # 4D spatiotemporal tensor (b c T x y z) -> chunk along time seq_dim = 2
    model = TTTWrapper(
        vit_nd,
        ttt_modules = [ff for _, ff in vit_nd.transformer.layers[-3:-1]],
        seq_dim = 2,
        chunk_size = 4,
        ttt_lr = 0.2
    )
    assert len(model.ttt_wrappers) == 4

    vol_stream = torch.randn(2, 3, 12, 8, 8, 8) # 3 chunks of 4 timesteps
    logits = model(vol_stream)
    assert logits.shape == (2, 3, 10)
    logits.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None


@pytest.mark.parametrize('pin_first_frame', (False, True))
@pytest.mark.parametrize('chunk_overlap', (0, 1))
def test_ttt_wrapper_vggt_chunked_e2e(pin_first_frame, chunk_overlap):
    vggt = VGGT(
        patch_size = 8,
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

    # penultimate two global feedforwards (w1, w2)
    penultimate_ffs = [global_layer[3] for _, global_layer in vggt.aggregator.layers[-3:-1]]

    model = TTTWrapper(
        vggt,
        ttt_modules = penultimate_ffs,
        ttt_lr = 0.2,
        ttt_wd = 0.01,
        chunk_size = 3,
        chunk_overlap = chunk_overlap,
        pin_first_frame = pin_first_frame,
        tbptt_steps = 2
    )
    assert len(model.ttt_wrappers) == 4

    video = torch.randn(2, 7, 3, 16, 16)
    out = model(video)

    assert isinstance(out, VGGTOutput)
    assert out.pose_enc.shape == (2, 7, 9)
    assert out.depth.shape == (2, 7, 16, 16, 1)
    assert out.world_points.shape == (2, 7, 16, 16, 3)

    loss = out.pose_enc.pow(2).mean() + out.world_points.pow(2).mean()
    loss.backward()

    assert model.ttt_latent_loss.predictor[-1].weight.grad is not None
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None

    # batch-size independence

    model.eval()
    model.init_memory(2)
    out_batched = model.step(video[:, :3])

    outs_single = []
    for i in range(2):
        model.init_memory(1)
        outs_single.append(model.step(video[i:i + 1, :3]).pose_enc)

    assert torch.allclose(out_batched.pose_enc, torch.cat(outs_single, dim = 0), atol = 1e-4)

    # cross-chunk online memory effect

    other_c0 = torch.randn_like(video[:1, :3])

    model.init_memory(1)
    _ = model.step(video[:1, :3])
    out_a = model.step(video[:1, 3:6], update = False)

    model.init_memory(1)
    _ = model.step(other_c0)
    out_b = model.step(video[:1, 3:6], update = False)

    assert not torch.allclose(out_a.pose_enc, out_b.pose_enc)


def test_ttt_wrapper_vggt_overlap_inner_loss():
    vggt = VGGT(
        patch_size = 8,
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

    def overlap_pose_loss(out, chunk, prev_out):
        if prev_out is None:
            return None
        return F.smooth_l1_loss(out.pose_enc[:, :1], prev_out.pose_enc[:, -1:], reduction = 'none')

    model = TTTWrapper(
        vggt,
        ttt_modules = [global_layer[3] for _, global_layer in vggt.aggregator.layers[-3:-1]],
        ttt_lr = 0.2,
        inner_loss_fn = overlap_pose_loss,
        chunk_size = 3,
        chunk_overlap = 1,
        pin_first_frame = True
    )

    video = torch.randn(2, 7, 3, 16, 16)
    out = model(video)
    assert out.pose_enc.shape == (2, 7, 9)
    out.pose_enc.pow(2).mean().backward()
    assert model.ttt_gate.proj.weight.grad is not None


@pytest.mark.parametrize('selector', (
    'mod_names',
    'mod_glob',
    'param_names',
    'param_glob',
    'param_objs',
))
def test_ttt_wrapper_module_and_param_name_resolution(selector):
    vggt = VGGT(
        patch_size = 8,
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

    if selector == 'mod_names':
        ttt_modules = ('aggregator.layers.1.1.3', 'aggregator.layers.2.1.3')
    elif selector == 'mod_glob':
        ttt_modules = 'aggregator.layers.[12].1.3'
    elif selector == 'param_names':
        ttt_modules = (
            'aggregator.layers.1.1.3.1.weight', 'aggregator.layers.1.1.3.3.weight',
            'aggregator.layers.2.1.3.1.weight', 'aggregator.layers.2.1.3.3.weight',
        )
    elif selector == 'param_glob':
        ttt_modules = 'aggregator.layers.[12].1.3.*.weight'
    elif selector == 'param_objs':
        ttt_modules = (
            vggt.aggregator.layers[1][1][3][1].weight, vggt.aggregator.layers[1][1][3][3].weight,
            vggt.aggregator.layers[2][1][3][1].weight, vggt.aggregator.layers[2][1][3][3].weight,
        )

    model = TTTWrapper(vggt, ttt_modules = ttt_modules, chunk_size = 3)
    assert len(model.ttt_wrappers) == 4

    out = model(torch.randn(2, 6, 3, 16, 16))
    assert out.pose_enc.shape == (2, 6, 9)
    out.pose_enc.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)


@pytest.mark.parametrize('variant,target', (
    ('factorized_encoder', 'spatial_transformer.layers.*.1'),
    ('factorized_encoder', 'temporal_transformer.layers.*.1'),
    ('factorized_self_attention', 'factorized_transformer.layers.*.2'),
))
def test_ttt_wrapper_vivit_folded_batch(variant, target):
    from vit_pytorch.vivit import ViViT

    vivit = ViViT(
        image_size = 32,
        image_patch_size = 8,
        frames = 4,
        frame_patch_size = 2,
        num_classes = 8,
        dim = 32,
        spatial_depth = 2,
        temporal_depth = 2,
        heads = 4,
        dim_head = 8,
        mlp_dim = 64,
        variant = variant,
        use_flash_attn = False
    )

    model = TTTWrapper(
        vivit,
        ttt_modules = target,
        seq_dim = 2,
        chunk_size = 4,
        ttt_lr = 0.2
    )
    assert len(model.ttt_wrappers) == 4

    logits = model(torch.randn(2, 3, 8, 32, 32))
    assert logits.shape == (2, 2, 8)
    logits.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None


@pytest.mark.parametrize('ttt_use_muon', (False, True))
@pytest.mark.parametrize('use_low_rank', (False, True))
def test_ttt_wrapper_conv2d_ffn(ttt_use_muon, use_low_rank):
    from vit_pytorch.twins_svt import TwinsSVT

    twins = TwinsSVT(
        num_classes = 8,
        s1_emb_dim = 16, s1_patch_size = 4, s1_local_patch_size = 2, s1_global_k = 2, s1_depth = 1,
        s2_emb_dim = 16, s2_patch_size = 2, s2_local_patch_size = 2, s2_global_k = 2, s2_depth = 1,
        s3_emb_dim = 32, s3_patch_size = 2, s3_local_patch_size = 2, s3_global_k = 2, s3_depth = 2,
        s4_emb_dim = 32, s4_patch_size = 2, s4_local_patch_size = 2, s4_global_k = 2, s4_depth = 1
    )

    ttt_kw = (
        dict(ttt_low_rank_modules = (('layers.2.3.layers.1.3.fn', 8),))
        if use_low_rank else
        dict(ttt_modules = 'layers.2.3.layers.*.3.fn')
    )

    model = TTTWrapper(
        twins,
        ttt_lr = 0.2,
        ttt_use_muon = ttt_use_muon,
        ttt_muon_lr = 0.05,
        **ttt_kw
    )

    logits = model(torch.randn(2, 3, 3, 64, 64))
    assert logits.shape == (2, 3, 8)
    logits.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None


@pytest.mark.parametrize('use_low_rank', (False, True))
def test_ttt_wrapper_conv3d_ffn(use_low_rank):
    import torch.nn as nn

    class Conv3dNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.stem = nn.Conv3d(3, 16, 2, stride = 2)
            self.ff = nn.Sequential(nn.Conv3d(16, 32, 1), nn.GELU(), nn.Conv3d(32, 16, 1))
            self.head = nn.Linear(16, 8)

        def forward(self, x):
            h = self.stem(x)
            h = h + self.ff(h)
            return self.head(h.mean(dim = (-3, -2, -1)))

    ttt_kw = (
        dict(ttt_low_rank_modules = (('ff', 4),))
        if use_low_rank else
        dict(ttt_modules = 'ff')
    )

    model = TTTWrapper(
        Conv3dNet(),
        seq_dim = 2,
        chunk_size = 4,
        ttt_use_muon = True,
        **ttt_kw
    )
    assert len(model.ttt_wrappers) == 2

    logits = model(torch.randn(2, 3, 8, 8, 8))
    assert logits.shape == (2, 2, 8)
    logits.pow(2).mean().backward()
    assert all(w.log_lr_wd.grad is not None for w in model.ttt_wrappers)
    assert model.ttt_gate.proj.weight.grad is not None
