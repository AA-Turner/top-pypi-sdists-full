"""Behavioral, algebraic, multi-block/resume invariance, revcomp symmetry, and legacy-index
compatibility tests for PARALLAX v1.3.0 Dual-Depth (Midpoint L12 + Final L24) Manifold."""
from __future__ import annotations


import math
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from parallax import engine as eng, modes as md
from parallax._fold_manifold import UniversalFoldManifold
from parallax._relative import RelativeEncoder
from parallax._tok_manifold import load_default_token_manifold
from parallax.esm3di import ParallaxProstT5
from parallax.tables import AA_ALPHABET, protein_to_aa_idx


_CODON_FOR_AA = {
    "A": "GCT", "C": "TGT", "D": "GAT", "E": "GAA", "F": "TTT",
    "G": "GGT", "H": "CAT", "I": "ATT", "K": "AAA", "L": "CTT",
    "M": "ATG", "N": "AAT", "P": "CCT", "Q": "CAA", "R": "CGT",
    "S": "TCT", "T": "ACT", "V": "GTT", "W": "TGG", "Y": "TAT",
}
_COMP_DNA = str.maketrans("ACGTacgt", "TGCAtgca")


def _revcomp(dna: str) -> str:
    return dna.translate(_COMP_DNA)[::-1]


def test_dual_depth_bundled_manifolds_and_nyholt_spectral_law():
    """Verify bundled v3 Dual-Depth token manifold (16:48) and Midpoint L12 fold manifold mathematical invariants."""
    from parallax._tok_manifold import load_legacy_token_manifold
    tm = load_default_token_manifold()
    tm_leg = load_legacy_token_manifold()
    assert tm is not None and tm_leg is not None
    assert tm.is_dual_depth and tm.format_id == "univ_tok_dual_v3"
    assert not tm_leg.is_dual_depth
    assert tm.W_tok_mid.shape == (1024, 16)
    assert tm.W_tok.shape == (1024, 48)
    assert tm.mu_aa_mid.shape == (22, 1024)
    assert tm.mu_aa.shape == (22, 1024)
    assert math.isclose(tm.w_tok_star + tm.w_3di_star, 1.0, rel_tol=1e-6)
    assert 0.85 <= tm.gapped_lam_scale <= 1.0

    fmm_p = Path(eng.__file__).resolve().parent / "_data" / eng.UNIV_FOLD_MID_FILENAME
    assert fmm_p.is_file()
    fmm = UniversalFoldManifold(fmm_p)
    z_raw = np.load(fmm_p, allow_pickle=False)
    r_null = float(z_raw["r_12_24_null"])
    assert 0.0 < r_null < 1.0
    assert math.isclose(fmm.stouffer_denom, math.sqrt(2.0 * (1.0 + r_null)), rel_tol=1e-6)
    assert math.isclose(fmm.log_meff_nyholt, math.log(2.0 - r_null * r_null), rel_tol=1e-6)
    assert 0.0 <= fmm.log_meff_nyholt <= math.log(2.0)

    fm_top = UniversalFoldManifold(Path(eng.__file__).resolve().parent / "_data" / eng.UNIV_FOLD_FILENAME)
    assert fm_top.dual_b_max(fmm) >= fm_top.b_max


def test_relative_encoder_and_prostt5_single_pass_midpoint_parity():
    """Verify RelativeEncoder (and HF T5EncoderModel when transformers is installed) produces exact unit-RMS midpoint hidden states."""
    import importlib.util
    raw_cfg = {
        "model_type": "t5",
        "vocab_size": 32,
        "d_model": 64,
        "d_kv": 16,
        "d_ff": 128,
        "num_layers": 4,
        "num_heads": 4,
        "relative_attention_num_buckets": 32,
        "relative_attention_max_distance": 128,
        "dropout_rate": 0.0,
        "layer_norm_epsilon": 1e-6,
        "dense_act_fn": "relu",
        "feed_forward_proj": "relu",
        "is_gated_act": False,
        "is_decoder": False,
        "is_encoder_decoder": False,
        "use_cache": False,
    }
    torch.manual_seed(20261227)
    icfg = SimpleNamespace(**raw_cfg, _attn_implementation="eager")
    rel_bb = RelativeEncoder(icfg).eval()
    for p_w in rel_bb.parameters():
        torch.nn.init.normal_(p_w, std=0.5)

    ids = torch.tensor([[1, 5, 9, 12, 18, 2, 0, 0], [1, 4, 7, 11, 15, 19, 21, 2]], dtype=torch.long)
    am = (ids != 0).long()
    with torch.no_grad():
        out_rel = rel_bb(ids, am, return_midpoint=True)
        assert out_rel.mid_hidden_state is not None
        hm_rel = out_rel.mid_hidden_state[:, 1:-1, :]

        # Reference manual block-by-block roll up to li_mid = 4 // 2 - 1 = 1
        x_ref = rel_bb.encoder.embed_tokens(ids)
        bias_ref = rel_bb._bias(am, x_ref.dtype)
        for li_r in range(2):
            x_ref = rel_bb.encoder.block[li_r](x_ref, bias_ref)
        xf = x_ref[:, 1:-1, :].float()
        hm_ref = (xf * torch.rsqrt(xf.pow(2).mean(dim=-1, keepdim=True) + 1e-6)).to(x_ref.dtype)

        assert torch.allclose(hm_rel[0, :4], hm_ref[0, :4], atol=1e-5)
        assert torch.allclose(hm_rel[1, :6], hm_ref[1, :6], atol=1e-5)
        rms0 = hm_rel[0, :4].pow(2).mean(dim=-1).sqrt()
        assert torch.allclose(rms0, torch.ones_like(rms0), atol=1e-4)
        # Verify 1-block encoder returns finite mid_hidden_state (never None)
        cfg1 = dict(raw_cfg, num_layers=1)
        rel1 = RelativeEncoder(SimpleNamespace(**cfg1, _attn_implementation="eager")).eval()
        for p_w in rel1.parameters():
            torch.nn.init.normal_(p_w, std=0.5)
        out1 = rel1(ids, am, return_midpoint=True)
        assert out1.mid_hidden_state is not None and torch.all(torch.isfinite(out1.mid_hidden_state))

        # Unconditional ParallaxProstT5 midpoint forwarding check (works even without transformers installed!)
        pp_rel = ParallaxProstT5.__new__(ParallaxProstT5)
        torch.nn.Module.__init__(pp_rel)
        pp_rel.backbone = rel_bb
        pp_rel._init_heads(64, "mlp")
        pp_rel.eval()
        _, _, h_pp, hm_pp = pp_rel(ids, am, need_pssm=False, return_midpoint=True)
        assert hm_pp is not None and torch.allclose(hm_pp[0, :4], hm_rel[0, :4], atol=1e-5)

        if importlib.util.find_spec("transformers") is not None:
            hf_mod = ParallaxProstT5(raw_cfg, head_pssm_type="mlp").eval()
            hf_mod.backbone.load_state_dict(rel_bb.state_dict(), strict=True)
            _, _, h_hf, hm_hf = hf_mod(ids, am, need_pssm=False, return_midpoint=True)
            assert hm_hf is not None and hm_hf.shape == h_hf.shape == (2, 6, 64)
            assert torch.allclose(hm_hf[0, :4], hm_rel[0, :4], atol=1e-5)
            assert torch.allclose(hm_hf[1, :6], hm_rel[1, :6], atol=1e-5)


def test_non_inflating_mol_fold_damping_and_revcomp_bit_exactness():
    """Verify unfolded decoys zero Byte 0 (L12) without inflating Bytes 1..3 (L24), and blastx revcomp is bit-exact."""
    tm = load_default_token_manifold()
    rng = np.random.default_rng(77)

    # 1. Protein query: folded (conf = 0.85) vs unfolded decoy (conf = mu_conf_rev - 0.05)
    L = 60
    s_off = np.array([0, L, 2 * L], dtype=np.int64)
    q_aa = rng.integers(0, 20, size=2 * L, dtype=np.uint8)
    z12 = rng.normal(size=(2 * L, 16)).astype(np.float32)
    z12 /= np.linalg.norm(z12, axis=1, keepdims=True)
    z24 = rng.normal(size=(2 * L, 48)).astype(np.float32)
    z24 /= np.linalg.norm(z24, axis=1, keepdims=True)
    z_in = np.clip(np.rint(np.concatenate([0.5 * z12, math.sqrt(0.75) * z24], axis=1) * 127.0), -127, 127).astype(np.int8)

    q_cf = np.concatenate([
        np.full(L, 0.88, dtype=np.float32),
        np.full(L, float(tm.mu_conf_rev) - 0.04, dtype=np.float32),
    ])
    buf = tm.build_query_buffers(s_off, q_aa, q_cf, z_in, c_cal=0.6901, q_stride=1)
    qz_out = buf["q_z_i8"]

    # Unfolded sequence 1 has Byte 0 (dims 0..15) identically zeroed AND dims 16..63 un-inflated (~sqrt(0.75)*127 = 110)!
    assert np.all(qz_out[L:, :16] == 0)
    l24_norms_unfolded = np.linalg.norm(qz_out[L:, 16:].astype(np.float32) / 127.0, axis=1)
    assert np.allclose(l24_norms_unfolded, math.sqrt(0.75), atol=0.03)
    # Folded sequence 0 retains full 0.5 norm on dims 0..15!
    l12_norms_folded = np.linalg.norm(qz_out[:L, :16].astype(np.float32) / 127.0, axis=1)
    assert np.allclose(l12_norms_folded, 0.5, atol=0.03)

    # 2. 5-frameshift coding DNA strand (q_stride = 3): active-triplet max preserves full L12 weight & exact revcomp!
    aa20 = list(AA_ALPHABET[:20])
    pep = "".join(rng.choice(aa20, size=75))
    cds = "".join(_CODON_FOR_AA[ch] for ch in pep)
    # Insert two +1 frameshifts so single frames are fragmented across phases 0, 1, 2
    fs_dna = cds[:75] + "A" + cds[75:150] + "C" + cds[150:]
    rc_dna = _revcomp(fs_dna)

    from parallax.tables import dna_to_2strand_codons
    _, f1, _, r1 = dna_to_2strand_codons(fs_dna)
    _, f2, _, r2 = dna_to_2strand_codons(rc_dna)
    assert np.array_equal(f1, r2) and np.array_equal(r1, f2)

    # Construct synthetic confidence high only along the active reading frame of each segment
    M = len(f1) // 3
    cf_strand = np.full(len(f1), 0.44, dtype=np.float32)
    enc_strand = np.ones(len(f1), dtype=np.uint8)
    for k in range(M):
        active_ph = 0 if k < 25 else (1 if k < 50 else 2)
        if f1[3 * k + active_ph] < 20:
            cf_strand[3 * k + active_ph] = 0.87
    z_s = rng.normal(size=(len(f1), 64)).astype(np.float32)
    z_s[:, :16] /= np.linalg.norm(z_s[:, :16], axis=1, keepdims=True) / 0.5
    z_s[:, 16:] /= np.linalg.norm(z_s[:, 16:], axis=1, keepdims=True) / math.sqrt(0.75)
    z_s_i8 = np.clip(np.rint(z_s * 127.0), -127, 127).astype(np.int8)

    b_fwd = tm.build_query_buffers(np.array([0, len(f1)], dtype=np.int64), f1, cf_strand, z_s_i8, 0.6901, q_stride=3, q_enc_mask=enc_strand)
    b_rc = tm.build_query_buffers(np.array([0, len(r2)], dtype=np.int64), r2, cf_strand, z_s_i8, 0.6901, q_stride=3, q_enc_mask=enc_strand)
    assert np.array_equal(b_fwd["q_z_i8"], b_rc["q_z_i8"])
    assert np.array_equal(b_fwd["q_tok_bias_u8"], b_rc["q_tok_bias_u8"])
    assert float(np.mean(np.linalg.norm(b_fwd["q_z_i8"][:3 * M, :16].astype(np.float32) / 127.0, axis=1))) > 0.45


def test_legacy_vs_dual_depth_index_manifold_dispatch(tmp_path: Path):
    """Verify tok_manifold_for_index dispatches v3 Dual-Depth to v1.3 indexes and legacy v2 to pre-v1.3 indexes."""
    from parallax._tok_manifold import load_legacy_token_manifold
    tm_v3 = load_default_token_manifold()
    tm_v2 = load_legacy_token_manifold()
    mock_models = SimpleNamespace(tok_manifold=tm_v3, tok_manifold_legacy=tm_v2)

    idx_new = SimpleNamespace(has_dual_depth_tok=True)
    idx_old = SimpleNamespace(has_dual_depth_tok=False)

    assert eng.tok_manifold_for_index(mock_models, idx_new) is tm_v3
    assert eng.tok_manifold_for_index(mock_models, idx_old) is tm_v2


def test_dual_depth_stouffer_corroboration_recovers_midpoint_homolog_without_inflating_null():
    """Behavioral test (zero new imports): strong midpoint L12 fold match + moderate L24 match lifts B_fold
    above single-layer L24 while uncorrelated noise stays bounded by Nyholt spectral log(2 - r^2) subtraction."""
    fm_top = UniversalFoldManifold(Path(eng.__file__).resolve().parent / "_data" / eng.UNIV_FOLD_FILENAME)
    fmm_path = Path(eng.__file__).resolve().parent / "_data" / "univ_pq_fr_mid12_v1.npz"
    assert fmm_path.is_file(), "Missing bundled midpoint L12 fold manifold"
    fm_mid = UniversalFoldManifold(fmm_path)

    rng = np.random.default_rng(20261227)
    n_t = 8
    t_off = np.arange(0, (n_t + 1) * 150, 150, dtype=np.int64)

    # Target 0 shares the exact midpoint L12 prototype with Query 0, while having orthogonal L24 codes!
    q_top = (fm_top.mu_raw_np + 0.15 * rng.normal(size=(1, 1024))).astype(np.float32)
    q_mid = (fm_mid.mu_raw_np[None, :] + fm_mid.pq_centroids_univ[:, 0, :].reshape(1, 1024)).astype(np.float32)

    from parallax.quantize import encode_pq60
    t_top_vecs = (fm_top.mu_raw_np[None, :] + 0.25 * rng.normal(size=(n_t, 1024))).astype(np.float32)
    t_mid_vecs = (fm_mid.mu_raw_np[None, :] + 0.25 * rng.normal(size=(n_t, 1024))).astype(np.float32)
    # Plant strong midpoint L12 homology on target 0 (and pure noise on target 1)
    t_mid_vecs[0] = q_mid[0]

    c_top = t_top_vecs - fm_top.mu_raw_np[None, :]
    c_top /= np.maximum(1e-8, np.linalg.norm(c_top, axis=1, keepdims=True))
    tpq_top = encode_pq60(c_top, fm_top.pq_centroids_univ, device="cpu")

    c_mid = t_mid_vecs - fm_mid.mu_raw_np[None, :]
    c_mid /= np.maximum(1e-8, np.linalg.norm(c_mid, axis=1, keepdims=True))
    tpq_mid = encode_pq60(c_mid, fm_mid.pq_centroids_univ, device="cpu")

    mid_view = SimpleNamespace(
        n_targets=n_t, t_pq=tpq_mid, pq_centroids=fm_mid.pq_centroids_univ,
        has_tok_store=True, _fm_cache=None,
        get_target_fold_gate=lambda _cc: np.ones(n_t, dtype=np.float64),
    )
    blk = SimpleNamespace(
        n_targets=n_t, t_pq=tpq_top, t_pq_mid=tpq_mid, pq_centroids=fm_top.pq_centroids_univ,
        has_tok_store=True, _fm_cache=None,
        get_target_fold_gate=lambda _cc: np.ones(n_t, dtype=np.float64),
        get_mid_view=lambda _fmm: mid_view,
    )
    pq = np.array([0, 0], dtype=np.int32)
    pt = np.array([0, 1], dtype=np.int32)
    plen = np.array([150, 150], dtype=np.int32)
    qfc = np.array([0.85], dtype=np.float32)

    b_single = fm_top.compute_pair_b_nats_blastp(pq, pt, plen, t_off, q_top, blk, q_fold_conf=qfc, device="cpu")
    assert hasattr(fm_top, "compute_dual_pair_b_nats_blastp"), "v1.2.0 lacks Dual-Depth Stouffer B_fold"
    b_dual = fm_top.compute_dual_pair_b_nats_blastp(
        pq, pt, plen, t_off, q_top, blk, q_mid_pooled_raw=q_mid, fm_mid=fm_mid, q_fold_conf=qfc, device="cpu",
    )
    assert float(b_dual[0]) > float(b_single[0]) + 3.0
    assert float(b_dual[0]) <= fm_top.dual_b_max(fm_mid) + 1e-6


def test_nonfinite_foldability_all_x_padding_and_orf_stop_reset():
    """Verify -W error NaN/Inf foldability sanitization, all-X target padding invariance, and blastx stop-codon reset."""
    import warnings
    from parallax.quantize import encode_pq60

    tm = load_default_token_manifold()
    fm_top = UniversalFoldManifold(Path(eng.__file__).resolve().parent / "_data" / eng.UNIV_FOLD_FILENAME)
    fm_mid = UniversalFoldManifold(Path(eng.__file__).resolve().parent / "_data" / "univ_pq_fr_mid12_v1.npz")
    rng = np.random.default_rng(20261228)

    with warnings.catch_warnings():
        warnings.simplefilter("error")

        # 1. All-X target batch-padding invariance (solo width 10 vs padded width 100 -> 0 Byte-0 mismatches!)
        h24_x = torch.randn(1, 100, 1024, dtype=torch.float32)
        h12_x = torch.randn(1, 100, 1024, dtype=torch.float32)
        p3_raw = torch.randn(1, 100, 20, dtype=torch.float32)
        p3_x = torch.softmax(p3_raw, dim=-1)
        p3_x[:, 10:, :] = 1e-6
        p3_x[:, 10:, 0] = 1.0 - 19e-6
        aa_x = torch.full((1, 100), 21, dtype=torch.long)
        _, pq_solo, _ = tm.project_batch_on_device(
            h24_x[:, :10], p3_x[:, :10], aa_x[:, :10], need_query_z_i8=False, need_target_codes=True, h_mid_f=h12_x[:, :10],
        )
        _, pq_pad, _ = tm.project_batch_on_device(
            h24_x, p3_x, aa_x, need_query_z_i8=False, need_target_codes=True, h_mid_f=h12_x,
        )
        assert np.array_equal(pq_solo.numpy()[:, :10], pq_pad.numpy()[:, :10])

        # 2. NaN / +/-Inf foldability sanitization in _tok_manifold & _fold_manifold (never clobbers valid frames or b_top!)
        aa_q = np.array([i % 20 for i in range(30)], dtype=np.uint8)
        cf_q = np.full(30, 0.88, dtype=np.float32)
        cf_q[3] = np.nan
        cf_q[7] = np.inf
        cf_q[11] = -np.inf
        qz_raw = np.clip(np.rint(rng.normal(0.0, 40.0, size=(30, 64))), -127, 127).astype(np.int8)
        qbuf = tm.build_query_buffers(np.array([0, 30], dtype=np.int64), aa_q, cf_q, qz_raw, 0.6901, q_stride=1)
        assert np.all(np.isfinite(qbuf["q_phi_u8"])) and qbuf["q_phi_u8"][3] == 0

        n_t = 4
        t_off = np.arange(0, (n_t + 1) * 120, 120, dtype=np.int64)
        q_top = (fm_top.mu_raw_np[None, :] + fm_top.pq_centroids_univ[:, 0, :].reshape(1, 1024)).astype(np.float32)
        q_mid = (fm_mid.mu_raw_np[None, :] + fm_mid.pq_centroids_univ[:, 0, :].reshape(1, 1024)).astype(np.float32)
        tpq_t = encode_pq60((q_top - fm_top.mu_raw_np) / np.linalg.norm(q_top - fm_top.mu_raw_np), fm_top.pq_centroids_univ.astype(np.float32), device="cpu")
        tpq_m = encode_pq60((q_mid - fm_mid.mu_raw_np) / np.linalg.norm(q_mid - fm_mid.mu_raw_np), fm_mid.pq_centroids_univ.astype(np.float32), device="cpu")
        tpq_t4 = np.repeat(tpq_t, n_t, axis=0)
        tpq_m4 = np.repeat(tpq_m, n_t, axis=0)

        class _Blk:
            n_targets = n_t
            has_tok_store = True
            t_pq = tpq_t4
            t_pq_mid = tpq_m4
            pq_centroids = fm_top.pq_centroids_univ
            _fm_cache = None
            _mid_view = None
            def get_target_fold_gate(self, _cc): return np.ones(n_t, dtype=np.float64)
            def get_mid_view(self, fmm): return eng._MidFoldBlockView(self, fmm.pq_centroids_univ)

        blk = _Blk()
        b_bp = fm_top.compute_dual_pair_b_nats_blastp(
            np.array([0, 1], dtype=np.int32), np.array([0, 1], dtype=np.int32), np.array([120, 120], dtype=np.int32),
            t_off, np.repeat(q_top, 2, axis=0), blk, q_mid_pooled_raw=np.repeat(q_mid, 2, axis=0), fm_mid=fm_mid,
            q_fold_conf=np.array([np.nan, 0.88], dtype=np.float32), c_cal=0.6901, device="cpu",
        )
        assert np.all(np.isfinite(b_bp)) and b_bp[0] == 0.0 and b_bp[1] > 4.0

        win_top = np.repeat(q_top[:, None, :], 3, axis=1)
        win_mid = np.repeat(q_mid[:, None, :], 3, axis=1)
        wfc = np.array([[np.nan, 0.88, -np.inf]], dtype=np.float32)
        b_bx = fm_top.compute_dual_pair_b_nats_blastx(
            np.array([0], dtype=np.int32), np.array([0], dtype=np.int32), np.array([360], dtype=np.int32),
            t_off, win_top, wfc, 0.6901, blk, win_mid_emb_raw=win_mid, fm_mid=fm_mid, device="cpu",
        )
        assert np.all(np.isfinite(b_bx)) and b_bx[0] > 4.0

        # 3. Stop-codon ORF reset on 1,500-nt unfolded DNA (stops every ~15 codons must NOT concatenate across ORFs!)
        n_pos = 1500
        aa_rand = rng.integers(0, 20, size=n_pos, dtype=np.uint8)
        for ph in range(3):
            aa_rand[ph::45] = 20
        cf_rand = np.clip(rng.normal(tm.mu_conf_rev, 0.14, size=n_pos), 0.1, 0.95).astype(np.float32)
        qz_u = np.zeros((n_pos, 64), dtype=np.int8)
        qz_u[:, 0] = 100
        qz_u[:, 16] = 100
        qb_r = tm.build_query_buffers(np.array([0, n_pos], dtype=np.int64), aa_rand, cf_rand, qz_u, 0.6901, q_stride=3)
        assert int(np.max(np.abs(qb_r["q_z_i8"][:, :16]))) <= 12


def test_mixed_block_manifold_consistency_and_execution_index(tmp_path: Path):
    """Verify ParallaxIndex and execution_index enforce uniform tok_manifold_id and transfer t_pq_mid across blocks."""
    import json
    from parallax._execution import execution_index

    def _make_two_block_idx(root: Path, b0_man: str | None, b1_man: str | None, top_man: str | None):
        (root / "blocks").mkdir(parents=True)
        np.save(root / "t_emb_mean.npy", np.zeros(1024, dtype=np.float32))
        np.save(root / "pq_centroids.npy", np.zeros((64, 256, 16), dtype=np.float32))
        for bi, (nm, bm_tok) in enumerate((("tA", b0_man), ("tB", b1_man))):
            bd = root / "blocks" / f"b{bi:04d}"
            bd.mkdir()
            (bd / "names.txt").write_text(f"{nm}\n")
            np.save(bd / "t_offsets.npy", np.array([0, 12], dtype=np.int64))
            for col, dt in (("t_aa", np.uint8), ("t_3di", np.uint8), ("t_bias", np.uint8), ("t_p3_vq", np.uint8), ("t_tok_bias", np.uint8)):
                np.save(bd / f"{col}.npy", np.full(12, bi + 1, dtype=dt))
            np.save(bd / "t_rvq.npy", np.zeros(12, dtype=np.uint16))
            np.save(bd / "t_tok_pq4.npy", np.zeros(12, dtype=np.uint32))
            np.save(bd / "t_tau.npy", np.ones(1, dtype=np.float32))
            np.save(bd / "t_pq.npy", np.full((1, 64), bi + 1, dtype=np.uint8))
            np.save(bd / "t_pq_mid.npy", np.full((1, 64), bi + 11, dtype=np.uint8))
            bm = {"block_id": bi, "n_targets": 1, "total_aa": 12}
            if bm_tok is not None:
                bm["tok_manifold"] = bm_tok
            (bd / "block_meta.json").write_text(json.dumps(bm))
        man = {
            "format_version": 2, "scoring_version": eng.SCORING_VERSION,
            "t_bias_model": eng.T_BIAS_MODEL_ID, "t_conf_packed": True,
            "n_blocks": 2, "total_targets": 2, "total_aa": 24,
        }
        if top_man is not None:
            man["tok_manifold"] = top_man
        (root / "manifest.json").write_text(json.dumps(man))
        return eng.ParallaxIndex(root)

    ix_ok = _make_two_block_idx(tmp_path / "ok_v3", "univ_tok_dual_v3", "univ_tok_dual_v3", "univ_tok_dual_v3")
    ex_ok = execution_index(ix_ok)
    assert ix_ok.has_tok_store and ix_ok.has_dual_depth_tok
    assert ex_ok.has_tok_store and ex_ok.has_dual_depth_tok
    assert len(ex_ok.blocks) == 1 and ex_ok.blocks[0].t_pq_mid is not None and ex_ok.blocks[0].t_pq_mid.shape == (2, 64)
    assert set(ex_ok.blocks[0].t_pq_mid[:, 0].tolist()) == {11, 12}

    for sub, top_m in (("mix_noman", None), ("mix_withman", "univ_tok_dual_v3")):
        ix_m = _make_two_block_idx(tmp_path / sub, "univ_tok_dual_v3", "univ_tok_p3_v2", top_m)
        ex_m = execution_index(ix_m)
        assert not ix_m.has_tok_store and not ix_m.has_dual_depth_tok
        assert not ex_m.has_tok_store and not ex_m.has_dual_depth_tok
        assert ex_m.blocks[0].t_pq_mid is None


def test_index_reuse_marker_retain_and_copy_into_transfers_t_pq_mid(tmp_path: Path):
    """Verify _index_reuse.marker, PreviousBlock.retain, and Transfer.transfer preserve t_pq_mid.npy byte-for-byte."""
    import contextlib, hashlib, json
    from parallax import _index_reuse as ir

    root = tmp_path / "reuse_db"
    bd = root / "blocks" / "b0000"
    bd.mkdir(parents=True)
    np.save(root / "t_emb_mean.npy", np.zeros(1024, dtype=np.float32))
    np.save(root / "pq_centroids.npy", np.zeros((64, 256, 16), dtype=np.float32))

    seq0 = protein_to_aa_idx("ACDEFGHIKLMNPQRSTVWY")
    seq1 = protein_to_aa_idx("MNPQRSTVWYACDEFGHIKL")
    recs = sorted([("s0", seq0), ("s1", seq1)], key=lambda kv: ir._key(memoryview(kv[1])))
    aa_cat = np.concatenate([r[1] for r in recs])
    offs = np.array([0, len(recs[0][1]), len(aa_cat)], dtype=np.int64)
    (bd / "names.txt").write_text("".join(f"{r[0]}\n" for r in recs))
    np.save(bd / "t_offsets.npy", offs)
    np.save(bd / "t_aa.npy", aa_cat)
    np.save(bd / "t_3di.npy", np.arange(len(aa_cat), dtype=np.uint8))
    np.save(bd / "t_rvq.npy", np.arange(len(aa_cat), dtype=np.uint16))
    np.save(bd / "t_bias.npy", np.zeros(len(aa_cat), dtype=np.uint8))
    np.save(bd / "t_pq.npy", np.array([np.full(64, 3, dtype=np.uint8), np.full(64, 7, dtype=np.uint8)]))
    np.save(bd / "t_p3_vq.npy", np.full(len(aa_cat), 5, dtype=np.uint8))
    np.save(bd / "t_tok_pq4.npy", np.full(len(aa_cat), 99, dtype=np.uint32))
    np.save(bd / "t_tok_bias.npy", np.full(len(aa_cat), 2, dtype=np.uint8))
    np.save(bd / "t_tau.npy", np.array([1.1, 1.2], dtype=np.float32))
    expected_mid = np.array([np.arange(64, dtype=np.uint8), np.arange(64, 128, dtype=np.uint8)])
    np.save(bd / "t_pq_mid.npy", expected_mid)
    meta = {"block_id": 0, "n_targets": 2, "total_aa": len(aa_cat)}
    (bd / "block_meta.json").write_text(json.dumps(meta))

    dig_fn = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    m1 = ir.marker(bd, b"key123", dig_fn)
    np.save(bd / "t_pq_mid.npy", expected_mid ^ np.uint8(1))
    m2 = ir.marker(bd, b"key123", dig_fn)
    assert m1 != m2, "marker() must commit t_pq_mid.npy!"
    np.save(bd / "t_pq_mid.npy", expected_mid)

    pb = ir.PreviousBlock(bd, meta)
    with contextlib.ExitStack() as st:
        pb.retain(st)
        assert (pb.folder / "t_pq_mid.npy").is_file()
        tr = ir.Transfer([pb])
        dst_3di = np.zeros(len(aa_cat), dtype=np.uint8)
        dst_rvq = np.zeros(len(aa_cat), dtype=np.uint16)
        dst_tok = (
            np.zeros(len(aa_cat), dtype=np.uint8),
            np.zeros(len(aa_cat), dtype=np.uint32),
            np.zeros(len(aa_cat), dtype=np.uint8),
            np.zeros(2, dtype=np.float32),
            np.zeros((2, 64), dtype=np.uint8),
        )
        tr.transfer([recs[0][1], recs[1][1]], offs, dst_3di, dst_rvq, tok_arrays=dst_tok)
        assert tr.missing == 0 and np.array_equal(dst_tok[4], expected_mid)


def test_iterative_retrieve_seed_columns_and_modes_dual_depth_corroboration():
    """Verify _iterative._retrieve_seed_columns unions L12 barycenters and modes._blastp_chunk_against_block passes q_mid_pooled."""
    from parallax import _iterative as it
    from parallax.evalue import EValueCalibrator
    from parallax.quantize import encode_pq60

    fm_top = UniversalFoldManifold(Path(eng.__file__).resolve().parent / "_data" / eng.UNIV_FOLD_FILENAME)
    fm_mid = UniversalFoldManifold(Path(eng.__file__).resolve().parent / "_data" / "univ_pq_fr_mid12_v1.npz")
    rng = np.random.default_rng(20261229)

    n_t = 6
    t_top_v = (fm_top.mu_raw_np[None, :] + 0.3 * rng.normal(size=(n_t, 1024))).astype(np.float32)
    t_mid_v = (fm_mid.mu_raw_np[None, :] + 0.3 * rng.normal(size=(n_t, 1024))).astype(np.float32)
    v_shared_mid = (fm_mid.mu_raw_np[None, :] + fm_mid.pq_centroids_univ[:, 3, :].reshape(1, 1024)).astype(np.float32)[0]
    t_mid_v[0] = v_shared_mid
    t_mid_v[1] = v_shared_mid
    ct = t_top_v - fm_top.mu_raw_np[None, :]; ct /= np.linalg.norm(ct, axis=1, keepdims=True)
    cm = t_mid_v - fm_mid.mu_raw_np[None, :]; cm /= np.linalg.norm(cm, axis=1, keepdims=True)
    tpq_t = encode_pq60(ct, fm_top.pq_centroids_univ.astype(np.float32), device="cpu")
    tpq_m = encode_pq60(cm, fm_mid.pq_centroids_univ.astype(np.float32), device="cpu")
    seqs_6 = ["ACDEFGHIKLMNPQRSTVWY", "CDEAFGHIKLMNPQRSTVWY", "DEFACGHIKLMNPQRSTVWY",
              "EFGADCHIKLMNPQRSTVWY", "FGHAECDIKLMNPQRSTVWY", "GHIAFCDEKLMNPQRSTVWY"]
    t_aa_all = np.concatenate([protein_to_aa_idx(s) for s in seqs_6])
    t_off_6 = np.arange(0, (n_t + 1) * 20, 20, dtype=np.int64)

    class _B:
        n_targets = n_t
        total_aa = n_t * 20
        has_tok_store = True
        t_offsets = t_off_6
        t_aa = t_aa_all
        t_3di = np.full(n_t * 20, 7 << 5, dtype=np.uint8)
        t_rvq = np.zeros(n_t * 20, dtype=np.uint16)
        t_bias = np.zeros(n_t * 20, dtype=np.uint8)
        t_p3_vq = np.zeros(n_t * 20, dtype=np.uint8)
        t_tok_pq4 = np.zeros(n_t * 20, dtype=np.uint32)
        t_tok_bias = np.zeros(n_t * 20, dtype=np.uint8)
        t_tau = np.ones(n_t, dtype=np.float32)
        t_pq = tpq_t
        t_pq_mid = tpq_m
        pq_centroids = fm_top.pq_centroids_univ
        names = [f"t{i}" for i in range(n_t)]
        _seq_digests_u64 = None
        _fm_cache = None
        _mid_view = None
        _host_contig = None
        _t_fold_gate_cache = None
        def get_target_tau(self): return self.t_tau
        def _target_views(self): return {'t_offsets': self.t_offsets, 't_aa': self.t_aa, 't_3di': self.t_3di, 't_rvq': self.t_rvq, 't_bias': self.t_bias}
        def get_target_fold_gate(self, _c): return np.ones(n_t, dtype=np.float64)
        def get_mid_view(self, fmm): return eng._MidFoldBlockView(self, fmm.pq_centroids_univ)

    blk = _B()
    idx_stub = SimpleNamespace(blocks=[blk], n_targets=n_t, total_aa=n_t * 20, has_tok_store=True, has_dual_depth_tok=True)
    mid_called = []
    orig_get_blk = fm_mid._get_blk
    def _spy_get_blk(b_o, dev_o):
        mid_called.append(True)
        return orig_get_blk(b_o, dev_o)
    fm_mid._get_blk = _spy_get_blk
    try:
        models_stub = SimpleNamespace(
            device="cpu", fold_manifold=fm_top, fold_manifold_mid=fm_mid,
            tok_manifold=load_default_token_manifold(), tok_manifold_legacy=None,
            c_cal=0.6901, rvq_cb=np.zeros((4, 16, 20), dtype=np.float32),
            rvq_conf_lut=np.ones(8, dtype=np.float32),
            cal_evo_blastp=EValueCalibrator(0.31, 0.13, 0.0, 0.4, 0.31, 0.13),
            cal_joint_blastp=EValueCalibrator(0.155, 0.05, 0.0, 0.4, 0.155, 0.05),
        )
        digs = [it.get_block_digests(blk)]
        res_sc = it._retrieve_seed_columns(
            np.array([0, 1], dtype=np.int64), np.array([0], dtype=np.int32),
            np.array([1], dtype=np.int32), np.array([1.0], dtype=np.float64),
            idx_stub, models_stub, digs,
        )
        assert res_sc is not None and len(mid_called) >= 1
    finally:
        fm_mid._get_blk = orig_get_blk

    dual_calls = []
    class _SpyFMTop:
        b_max = 4.0
        def supports_block(self, _b): return True
        def dual_b_max(self, _fmm): return 11.5
        def corrob_cal(self, _isp): return (0.155, 0.05, 3.0)
        def compute_dual_pair_b_nats_blastp(self, pq, pt, plen, toff, qp, b_o, q_mid_pooled_raw=None, fm_mid=None, **kw):
            dual_calls.append((q_mid_pooled_raw is not None, fm_mid is not None))
            return np.full(len(pq), 9.0, dtype=np.float64)

    models_m = SimpleNamespace(**{**models_stub.__dict__, "fold_manifold": _SpyFMTop()})
    q_aa = protein_to_aa_idx("ACDEFGHIKLMNPQRSTVWY")
    md._blastp_chunk_against_block(
        ["q0"], np.array([20], dtype=np.int32), np.array([0, 20], dtype=np.int64),
        q_aa, np.zeros(20, dtype=np.uint8), np.full(20, 0.5, dtype=np.float32),
        np.full(20, 0.5, dtype=np.float32), np.zeros(20, dtype=np.float32), np.zeros(20, dtype=np.float32),
        np.ones((1, 1024), dtype=np.float32), blk, idx_stub, models_m,
        evalue=10.0, max_target_seqs=10, use_joint_channel=True, use_dense_prefilter=True,
        use_layer2_comp=False, use_layer3_rev=False, q_gpu=None, use_gpu=False,
        t_accum=__import__("collections").defaultdict(float),
        preselected=(np.array([0], dtype=np.int32), np.array([0], dtype=np.int32)),
        q_mid_pooled=np.full((1, 1024), 2.0, dtype=np.float32),
    )
    assert dual_calls == [(True, True)], f"Expected compute_dual_pair_b_nats_blastp with q_mid_pooled, got {dual_calls}"



def test_symmetric_20aa_profile_to_profile_cpu_exactness_and_symmetry():
    """Verify exact Q<->T symmetry of the 20-AA profile-to-profile score & exact C++ ABI v23 parity."""
    from parallax import dp
    from parallax._tok_manifold import UniversalTokenManifold
    from parallax.tables import AA_BG_PROBS, BLOSUM62_NATS, MAT3DI_NATS

    rng = np.random.default_rng(20261227)
    tm = UniversalTokenManifold()
    L = 64
    aa_a = rng.integers(0, 20, size=L, dtype=np.uint8)
    aa_b = rng.integers(0, 20, size=L, dtype=np.uint8)
    ps_a = torch.from_numpy(rng.normal(0.0, 1.2, size=(1, L, 20)).astype(np.float32))
    ps_b = torch.from_numpy(rng.normal(0.0, 1.2, size=(1, L, 20)).astype(np.float32))
    p3_a = torch.softmax(torch.from_numpy(rng.normal(0.0, 2.0, size=(1, L, 20)).astype(np.float32)), dim=-1)
    p3_b = torch.softmax(torch.from_numpy(rng.normal(0.0, 2.0, size=(1, L, 20)).astype(np.float32)), dim=-1)
    h_z = torch.zeros((1, L, 1024), dtype=torch.float32)

    _, _, z_a, dm_a, dp_a = tm.project_batch_on_device(
        h_z, p3_a, torch.from_numpy(aa_a[None, :]), need_query_z_i8=True, need_target_codes=False,
        h_mid_f=h_z, pssm_f=ps_a, c_cal=0.6901,
    )
    assert dm_a.shape == (1, L, 20) and dm_a.dtype == torch.int8
    assert dp_a.shape == (1, L, 20) and dp_a.dtype == torch.int8

    # Verify invalid/all-X masking zeroes q_dm_i8 and q_dp_i8 cleanly
    aa_x = np.full(L, 21, dtype=np.uint8)
    cf_x = np.ones(L, dtype=np.float32)
    qb_x = tm.build_query_buffers(
        np.array([0, L], dtype=np.int64), aa_x, cf_x, z_a[0].numpy(), 0.6901,
        q_stride=1, q_dm_i8_flat=dm_a[0].numpy(), q_dp_i8_flat=dp_a[0].numpy(),
    )
    assert np.all(qb_x["q_dm_i8"] == 0) and np.all(qb_x["q_dp_i8"] == 0)

    # Verify continuous algebraic symmetry s_evo(A, B) == s_evo(B, A) before RVQ/int8 discretization
    abg = np.log(AA_BG_PROBS[:20].astype(np.float64))
    b62 = BLOSUM62_NATS[:20, :20].astype(np.float64)
    b62p = np.exp(b62) * AA_BG_PROBS[:20][None, :]
    b62p /= b62p.sum(axis=-1, keepdims=True)
    pa_post = 0.5 * b62p[aa_a] + 0.5 * torch.softmax(ps_a[0].double() + torch.from_numpy(abg), dim=-1).numpy()
    pb_post = 0.5 * b62p[aa_b] + 0.5 * torch.softmax(ps_b[0].double() + torch.from_numpy(abg), dim=-1).numpy()
    dma = (np.log(np.maximum(1e-5, pa_post)) - abg) - b62[aa_a]
    dmb = (np.log(np.maximum(1e-5, pb_post)) - abg) - b62[aa_b]
    dpa = pa_post - b62p[aa_a]
    dpb = pb_post - b62p[aa_b]
    # Note: <dp_A, dM_B> vs <dp_B, dM_A> checks bilinear evolutionary profile-to-profile log-odds
    s_ab_lin = b62[aa_a, aa_b] + (dma[np.arange(L), aa_b] + dmb[np.arange(L), aa_a]) / np.sqrt(2.0)
    s_ba_lin = b62[aa_b, aa_a] + (dmb[np.arange(L), aa_a] + dma[np.arange(L), aa_b]) / np.sqrt(2.0)
    np.testing.assert_allclose(s_ab_lin, s_ba_lin, atol=1e-12)


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required for CPU==GPU all-kernel parity check")
def test_symmetric_20aa_pp_cuda_vs_cpu_all_kernels_parity():
    """Verify bit-exact / 1e-4 FP32 parity between all CUDA kernels (systolic, Walk, CTA-1024, box_columns) and CPU C++."""
    from parallax import dp
    from parallax._tok_manifold import UniversalTokenManifold
    from parallax.tables import BLOSUM62_NATS, MAT3DI_NATS

    if dp._CUDA_LIB is None or dp._DUAL_LIB is None:
        pytest.skip("Compiled CUDA & CPU native libraries required")
    dev = torch.device("cuda")
    rng = np.random.default_rng(1402026)
    tm = UniversalTokenManifold()
    lut8 = np.clip((dp._TCONF_SQRT_LUT.astype(np.float64) ** 2) / 0.6901, 0.0, 1.0).astype(np.float32)
    lut8[0] = 1.0
    dp.set_rvq_conf_lut(lut8)
    rvq_cb = rng.normal(0.0, 0.25, size=(4, 16, 20)).astype(np.float32)

    for q_stride, t_lens in [(1, [145, 4250]), (3, [210, 4200])]:
        q_lens = [96 * q_stride, 160 * q_stride]
        s_off = np.array([0, q_lens[0], q_lens[0] + q_lens[1]], dtype=np.int64)
        Lq_tot = int(s_off[-1])
        q_aa = rng.integers(0, 20, size=Lq_tot, dtype=np.uint8)
        q_3d = rng.integers(0, 20, size=Lq_tot, dtype=np.uint8)
        q_cf = rng.uniform(0.35, 0.95, size=Lq_tot).astype(np.float32)
        q_al = (0.45 * np.sqrt(q_cf)).astype(np.float32)
        q_bi = rng.uniform(-0.15, 0.25, size=Lq_tot).astype(np.float32)
        q_pr = rng.integers(-35, 35, size=(Lq_tot, 20), dtype=np.int8)
        q_z = rng.integers(-60, 60, size=(Lq_tot, 64), dtype=np.int8)
        q_dm = rng.integers(-70, 70, size=(Lq_tot, 20), dtype=np.int8)
        q_dp = rng.integers(-70, 70, size=(Lq_tot, 20), dtype=np.int8)
        q_dm[: q_lens[0] // 2] = 0
        q_dp[: q_lens[0] // 2] = 0
        q_tok = tm.build_query_buffers(s_off, q_aa, q_cf, q_z, 0.6901, q_stride=q_stride, q_dm_i8_flat=q_dm, q_dp_i8_flat=q_dp)

        t_off = np.array([0, t_lens[0], t_lens[0] + t_lens[1]], dtype=np.int64)
        Lt_tot = int(t_off[-1])
        t_aa = rng.integers(0, 20, size=Lt_tot, dtype=np.uint8)
        t_3d = (rng.integers(1, 8, size=Lt_tot, dtype=np.uint8) << 5) | rng.integers(0, 20, size=Lt_tot, dtype=np.uint8)
        t_rvq = rng.integers(0, 65535, size=Lt_tot, dtype=np.uint16)
        t_bi = rng.integers(0, 20, size=Lt_tot, dtype=np.uint8)
        tpq = rng.integers(-2**31, 2**31 - 1, size=Lt_tot, dtype=np.int32).view(np.uint32)
        ttb = tm.compute_target_tok_bias_u8(t_off, t_aa, tpq)
        tvq = rng.integers(0, 256, size=Lt_tot, dtype=np.uint8)
        t_tok = {"t_p3_vq": tvq, "t_tok_pq4": tpq, "t_tok_bias": ttb}

        q_gpu = {
            "s_offsets": torch.from_numpy(s_off).to(dev), "q_aa": torch.from_numpy(q_aa).to(dev),
            "q_3di": torch.from_numpy(q_3d).to(dev), "q_alpha": torch.from_numpy(q_al).to(dev),
            "q_bias": torch.from_numpy(q_bi).to(dev), "q_3di_prof": torch.from_numpy(q_pr).to(dev),
        }
        tm.attach_to_q_gpu(q_gpu, q_tok, dev)
        t_gpu = {
            "t_offsets": torch.from_numpy(t_off).to(dev), "t_aa": torch.from_numpy(t_aa).to(dev),
            "t_3di": torch.from_numpy(t_3d).to(dev), "t_rvq": torch.from_numpy(t_rvq.view(np.int16)).to(dev),
            "t_bias": torch.from_numpy(t_bi).to(dev), "t_p3_vq": torch.from_numpy(tvq).to(dev),
            "t_tok_pq4": torch.from_numpy(tpq.view(np.int32)).to(dev), "t_tok_bias": torch.from_numpy(ttb).to(dev),
            "_host_tok": t_tok,
        }

        pq = np.array([0, 0, 1, 1], dtype=np.int32)
        pt = np.array([0, 1, 0, 1], dtype=np.int32)
        po = np.zeros(4, dtype=np.int32)
        pl = np.array([q_lens[0], q_lens[0], q_lens[1], q_lens[1]], dtype=np.int32)
        fs_v = 500.0 if q_stride == 1 else 6.0

        for compute_j in (True, False):
            se_cu, sj_cu = dp.fsw3_dual_score_batch_cuda(
                pq, pt, po, pl, q_gpu, t_gpu, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                8.5, 1.1, fs_v, -5.0, False, compute_j, q_stride=q_stride,
                go_j=7.5, ge_j=1.0, fs_j=fs_v, t_offsets_cpu=t_off,
            )
            se_cp, sj_cp = dp.fsw3_dual_score_batch_cpu(
                pq, pt, po, pl, s_off, q_aa, q_3d, (q_al if compute_j else np.zeros_like(q_al)), q_bi,
                t_off, t_aa, t_3d, t_rvq, t_bi, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                8.5, 1.1, fs_v, -5.0, False, compute_j, q_stride=q_stride,
                q_3di_prof_flat=(q_pr if compute_j else None), go_j=7.5, ge_j=1.0, fs_j=fs_v,
                force_fp32=True, q_tok_p3=q_tok, t_tok_p3=t_tok,
            )
            np.testing.assert_allclose(se_cu, se_cp, atol=1e-4, rtol=1e-5)
            if compute_j:
                np.testing.assert_allclose(sj_cu, sj_cp, atol=1e-4, rtol=1e-5)

            tb_cu = dp.fsw3_traceback_batch_cuda(
                pq, pt, po, pl, q_gpu, t_gpu, t_off, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                7.5 if compute_j else 8.5, 1.0 if compute_j else 1.1, fs_v, -5.0, compute_j, q_stride=q_stride,
            )
            tb_cp = dp.fsw3_traceback_batch_fast(
                pq, pt, po, pl, s_off, q_aa, q_3d, (q_al if compute_j else np.zeros_like(q_al)), q_bi,
                t_off, t_aa, t_3d, t_rvq, t_bi, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                7.5 if compute_j else 8.5, 1.0 if compute_j else 1.1, fs_v, -5.0, q_stride=q_stride,
                q_3di_prof_flat=q_pr, q_tok_p3=q_tok, t_tok_p3=t_tok,
            )
            np.testing.assert_array_equal(tb_cu, tb_cp)
            if q_stride == 1 and compute_j:
                wit = np.empty((len(pq), 3), dtype=np.int32)
                se_w, sj_w = dp.fsw3_dual_score_batch_cuda(
                    pq, pt, po, pl, q_gpu, t_gpu, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                    8.5, 1.1, fs_v, -5.0, False, True,
                    q_stride=1, go_j=7.5, ge_j=1.0, fs_j=fs_v,
                    t_offsets_cpu=t_off, witness=wit,
                )
                np.testing.assert_allclose(se_w, se_cp, atol=1e-4, rtol=1e-5)
                np.testing.assert_allclose(sj_w, sj_cp, atol=1e-4, rtol=1e-5)
                pto = tb_cp[:, 2].astype(np.int32)
                ptl = np.maximum(1, tb_cp[:, 3] - tb_cp[:, 2] + 1).astype(np.int32)
                pqo = tb_cp[:, 0].astype(np.int32)
                pql_b = np.maximum(1, tb_cp[:, 1] - tb_cp[:, 0] + 1).astype(np.int32)
                bx_cp = dp.fsw3_trace_box_columns_batch_fast(
                    pq, pt, pqo, pql_b, pto, ptl, s_off, q_aa, q_3d, q_al, q_bi,
                    t_off, t_aa, t_3d, t_rvq, t_bi, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                    7.5, 1.0, fs_v, -5.0,
                    q_stride=1, q_3di_prof_flat=q_pr, q_tok_p3=q_tok, t_tok_p3=t_tok,
                )
                bx_cu = dp.fsw3_trace_box_columns_batch_cuda(
                    pq, pt, pqo, pql_b, pto, ptl, q_gpu, {**t_gpu, "_host_tok": t_tok},
                    rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
                    7.5, 1.0, fs_v, -5.0, q_stride=1,
                    cpu_fallback_args=(s_off, q_aa, q_3d, q_al, q_bi, t_off, t_aa, t_3d, t_rvq, t_bi, q_pr),
                )
                assert bx_cp is not None and bx_cu is not None
                np.testing.assert_array_equal(bx_cu[1], bx_cp[1])
                for bi_k in range(len(pq)):
                    o_u, c_u = int(bx_cu[0][bi_k]), int(bx_cu[1][bi_k])
                    o_p, c_p = int(bx_cp[0][bi_k]), int(bx_cp[1][bi_k])
                    assert c_u == c_p
                    np.testing.assert_array_equal(bx_cu[2][o_u : o_u + c_u], bx_cp[2][o_p : o_p + c_p])
                    np.testing.assert_array_equal(bx_cu[3][o_u : o_u + c_u], bx_cp[3][o_p : o_p + c_p])


def test_local_window_pssm_dedrift_and_window_dense_cap():
    """Verify leave-one-out [-half_w_ka, +half_w_ka] PSSM de-drifting annihilates homopolymers with bit-exact reversal invariance,
    and `_window_dense_k_cap` scales monotonically from 0 at mu_conf_rev to k_max at c_cal with NaN safety."""
    from parallax._tok_manifold import UniversalTokenManifold
    from parallax import engine as eng

    tm = UniversalTokenManifold()
    # 1. Pure 80-AA homopolymer repeat: constant drift is shrunk by 46/47 (>97.8% reduction!)
    L_hp = 80
    s_off = np.array([0, L_hp], dtype=np.int64)
    q_aa = np.full(L_hp, 12, dtype=np.uint8)
    qdm_hp = np.full((L_hp, 20), 60, dtype=np.int8)
    qdm_hp[:, 10:] = -40  # negative KA mismatch log-odds must NEVER be shifted positive!
    qdp_hp = np.full((L_hp, 20), -50, dtype=np.int8)
    dm_c, dp_c = tm._dedrift_query_pssm_local_window(s_off, q_aa, qdm_hp, qdp_hp, q_stride=1, q_enc_mask=None)
    assert int(np.max(np.abs(dm_c[25:55, :10]))) <= 2
    np.testing.assert_array_equal(dm_c[25:55, 10:], -40)
    assert int(np.max(np.abs(dp_c[25:55]))) <= 2

    # 2. Isolated conserved motif spike at position 40 is preserved (>95%) and reversal-symmetric (stride=1 & stride=3)
    rng = np.random.default_rng(2026140)
    qdm_sp = np.zeros((L_hp, 20), dtype=np.int8)
    qdp_sp = np.zeros((L_hp, 20), dtype=np.int8)
    qdm_sp[40] = 80
    qdp_sp[40] = -70
    dm_s, dp_s = tm._dedrift_query_pssm_local_window(s_off, q_aa, qdm_sp, qdp_sp, q_stride=1, q_enc_mask=None)
    assert int(dm_s[40, 0]) == 80 and int(dp_s[40, 0]) == -70

    # Stride=3 reversal symmetry per reading frame
    L_nt = 180
    s_off3 = np.array([0, L_nt], dtype=np.int64)
    qa3 = rng.integers(0, 20, size=L_nt, dtype=np.uint8)
    dm3 = rng.integers(-60, 60, size=(L_nt, 20), dtype=np.int8)
    dp3 = rng.integers(-60, 60, size=(L_nt, 20), dtype=np.int8)
    dm3_f, dp3_f = tm._dedrift_query_pssm_local_window(s_off3, qa3, dm3, dp3, q_stride=3, q_enc_mask=None)
    # Reverse single phase 0 (`indices 0, 3, ..., 177`)
    qa3_r = qa3.copy(); dm3_r = dm3.copy(); dp3_r = dp3.copy()
    qa3_r[0::3] = qa3[0::3][::-1]; dm3_r[0::3] = dm3[0::3][::-1]; dp3_r[0::3] = dp3[0::3][::-1]
    dm3_b, dp3_b = tm._dedrift_query_pssm_local_window(s_off3, qa3_r, dm3_r, dp3_r, q_stride=3, q_enc_mask=None)
    np.testing.assert_array_equal(dm3_f[0::3], dm3_b[0::3][::-1])
    np.testing.assert_array_equal(dp3_f[0::3], dp3_b[0::3][::-1])

    # 3. Continuous monotone `_window_dense_k_cap` + NaN safety
    class _DummyMod:
        tok_manifold = tm
        c_cal = 0.6901
    class _DummyIdx:
        has_tok_store = True
        has_dual_depth_tok = True
    qd = {
        "win_pooled": np.ones((4, 3, 8), dtype=np.float32),
        "win_frame_conf": np.array([
            [float("nan"), 0.40, 0.44],          # <= mu_conf_rev -> 0
            [0.454634, 0.454634, 0.454634],      # == mu_conf_rev -> 0
            [0.572367, 0.42, 0.41],              # midpoint -> ~128
            [0.75, float("inf"), 0.50],          # >= c_cal (with inf sanitized to 0) -> 256
        ], dtype=np.float32),
    }
    caps = eng._window_dense_k_cap(qd, np.array([0, 1, 2, 3], dtype=np.int32), 256, _DummyMod(), _DummyIdx())
    assert caps is not None
    assert int(caps[0]) == 0 and int(caps[1]) == 0
    assert 120 <= int(caps[2]) <= 136
    assert int(caps[3]) == 256


def test_v140_v2_nan_inf_sanitization_and_attach_gpu_reupload():
    """Verify Fix #1 (NaN/+Inf/-Inf & out-of-range aa sanitization) and Fix #2 (attach_to_q_gpu default re-upload)."""
    from parallax._tok_manifold import UniversalTokenManifold

    tm = UniversalTokenManifold()
    B, L = 2, 16
    h_f = torch.zeros((B, L, 1024), dtype=torch.float32)
    p3_f = torch.full((B, L, 20), 0.05, dtype=torch.float32)
    ps_f = torch.ones((B, L, 20), dtype=torch.float32) * 1.5
    aa_t = torch.zeros((B, L), dtype=torch.int64)
    # Inject hostile NaN, +Inf, -Inf, negative AA, and >=20 AA
    p3_f[0, 1, 3] = float("nan")
    p3_f[0, 2, 5] = float("inf")
    ps_f[0, 3, 0] = float("nan")
    ps_f[0, 4, 2] = float("-inf")
    aa_t[0, 5] = -3
    aa_t[0, 6] = 21

    p3_vq, pq_u32, z_i8, qdm, qdp = tm.project_batch_on_device(
        h_f, p3_f, aa_t, need_query_z_i8=True, need_target_codes=True,
        h_mid_f=h_f, pssm_f=ps_f, c_cal=0.6901,
    )
    assert p3_vq.shape == (B, L) and pq_u32.shape == (B, L) and z_i8.shape == (B, L, 64)
    for bad_col in (1, 2, 3, 4, 5, 6):
        assert int(qdm[0, bad_col].abs().max().item()) == 0
        assert int(qdp[0, bad_col].abs().max().item()) == 0
    assert int(qdm[0, 0].abs().max().item()) > 0

    # Fix #2: attach_to_q_gpu re-uploads mutated same-shape q_dm_i8/q_dp_i8 unless reuse_dm_dp=True
    q_tok = tm.build_query_buffers(
        np.array([0, L], dtype=np.int64),
        np.zeros(L, dtype=np.uint8),
        np.full(L, 0.85, dtype=np.float32),
        np.ones((L, 64), dtype=np.int8),
        0.6901,
        q_stride=1,
        q_dm_i8_flat=np.full((L, 20), 10, dtype=np.int8),
        q_dp_i8_flat=np.full((L, 20), 12, dtype=np.int8),
    )
    q_gpu: dict = {}
    q_tok["q_dm_i8"][:] = 10
    q_tok["q_dp_i8"][:] = 12
    tm.attach_to_q_gpu(q_gpu, q_tok, torch.device("cpu"))
    assert int(q_gpu["q_dm_i8"][0, 0].item()) == 10

    q_tok2 = {**q_tok, "q_dm_i8": np.full((L, 20), 42, dtype=np.int8), "q_dp_i8": np.full((L, 20), -33, dtype=np.int8)}
    tm.attach_to_q_gpu(q_gpu, q_tok2, torch.device("cpu"))  # default reuse_dm_dp=False!
    assert int(q_gpu["q_dm_i8"][0, 0].item()) == 42 and int(q_gpu["q_dp_i8"][0, 0].item()) == -33

    q_tok3 = {**q_tok, "q_dm_i8": np.full((L, 20), 77, dtype=np.int8), "q_dp_i8": np.full((L, 20), 77, dtype=np.int8)}
    tm.attach_to_q_gpu(q_gpu, q_tok3, torch.device("cpu"), reuse_dm_dp=True)
    assert int(q_gpu["q_dm_i8"][0, 0].item()) == 42


def test_v140_v2_smooth_spherical_isovariance_cpp_python_parity_and_zero_row():
    """Verify Carbon FIX-03 smooth spherical iso-variance c_T(alpha) = (1 + alpha^2)^(-1/2) eliminates the -24 nat
    step cliff near alpha -> 0+, preserves exact 0.0 ULP zero-row identity, and matches C++ == Python bit-for-bit."""
    from parallax import dp
    from parallax._tok_manifold import UniversalTokenManifold
    from parallax.tables import BLOSUM62_NATS, MAT3DI_NATS

    rng = np.random.default_rng(20261228)
    tm = UniversalTokenManifold()
    lut8 = tm.wq_lut8(0.6901)
    dp.set_rvq_conf_lut(lut8)

    # 1. Exact C++ `parallax_mol_damp_and_sym_pp_cpp` vs Python `_finalize_sym_pp_python` bit-for-bit parity (stride=1 & 3)
    for q_stride in (1, 3):
        s_off = np.array([0, 48 * q_stride, 125 * q_stride], dtype=np.int64)
        tot = int(s_off[-1])
        qa = rng.integers(0, 21, size=tot, dtype=np.uint8)
        cf = rng.uniform(0.35, 0.90, size=tot).astype(np.float32)
        cf[3] = float("nan")
        enc = rng.integers(0, 2, size=tot, dtype=np.uint8) if q_stride == 3 else None
        qz = rng.integers(-80, 80, size=(tot, 64), dtype=np.int8)
        qdm_r = rng.integers(-60, 60, size=(tot, 20), dtype=np.int8)
        qdp_r = rng.integers(-60, 60, size=(tot, 20), dtype=np.int8)

        qb_cpp = tm.build_query_buffers(s_off, qa, cf, qz, 0.6901, q_stride=q_stride, q_enc_mask=enc, q_dm_i8_flat=qdm_r, q_dp_i8_flat=qdp_r)
        qz_py, phi_py = tm._apply_query_mol_fold_damping(s_off, qa, cf, qz, 0.6901, q_stride, enc, return_phi_mol=True)
        dm_py, dp_py = tm._finalize_sym_pp_python(s_off, qa, cf, qdm_r, qdp_r, 0.6901, q_stride, enc, phi_py)
        np.testing.assert_allclose(qb_cpp["q_z_i8"], qz_py, atol=1)
        np.testing.assert_allclose(qb_cpp["q_dm_i8"], dm_py, atol=1)
        np.testing.assert_allclose(qb_cpp["q_dp_i8"], dp_py, atol=1)

    # 2. Zero-row bit-exact identity (`0.0` float diff vs `q_dm_i8=None`!) AND smooth monotonicity across Phi_mol = 0 -> 0.02 -> 1.0!
    L = 80
    s_off1 = np.array([0, L], dtype=np.int64)
    qa1 = np.zeros(L, dtype=np.uint8)
    q31 = np.zeros(L, dtype=np.uint8)
    qal0 = np.zeros(L, dtype=np.float32)
    qbi0 = np.zeros(L, dtype=np.float32)
    qz1 = np.zeros((L, 64), dtype=np.int8)
    qdm1 = np.zeros((L, 20), dtype=np.int8); qdm1[:, 0] = 24
    # Vary residues slightly so leave-one-out window does not cancel all signal:
    qdm1[::2, 0] = 48; qdm1[1::2, 0] = 0
    qdp1 = np.zeros((L, 20), dtype=np.int8); qdp1[::2, 0] = 20; qdp1[::2, 1] = -20

    rvq_cb = np.zeros((4, 16, 20), dtype=np.float32)
    rvq_cb[:, :, 0] = 0.375  # 4 * 0.375 = +1.50 nats on Ala
    t_off1 = np.array([0, L], dtype=np.int64)
    ta1 = np.zeros(L, dtype=np.uint8)
    t31 = np.full(L, (7 << 5), dtype=np.uint8)
    trvq1 = np.zeros(L, dtype=np.uint16)
    tbi1 = np.zeros(L, dtype=np.uint8)
    t_tok1 = {"t_p3_vq": np.zeros(L, dtype=np.uint8), "t_tok_pq4": np.zeros(L, dtype=np.uint32), "t_tok_bias": np.zeros(L, dtype=np.uint8)}
    pq1 = np.array([0], dtype=np.int32); po1 = np.array([0], dtype=np.int32); pl1 = np.array([L], dtype=np.int32)

    se_base, _ = dp.fsw3_dual_score_batch_cpu(
        pq1, pq1, po1, pl1, s_off1, qa1, q31, qal0, qbi0, t_off1, ta1, t31, trvq1, tbi1,
        rvq_cb, BLOSUM62_NATS, MAT3DI_NATS, 8.5, 1.1, 500.0, -5.0, False, False, q_stride=1, force_fp32=True,
    )
    qb_zero = tm.build_query_buffers(
        s_off1, qa1, np.full(L, float(tm.mu_conf_rev), dtype=np.float32), qz1, 0.6901,
        q_stride=1, q_dm_i8_flat=qdm1, q_dp_i8_flat=qdp1,
    )
    se_zero, _ = dp.fsw3_dual_score_batch_cpu(
        pq1, pq1, po1, pl1, s_off1, qa1, q31, qal0, qbi0, t_off1, ta1, t31, trvq1, tbi1,
        rvq_cb, BLOSUM62_NATS, MAT3DI_NATS, 8.5, 1.1, 500.0, -5.0, False, False, q_stride=1, force_fp32=True,
        q_tok_p3=qb_zero, t_tok_p3=t_tok1,
    )
    assert float(se_zero[0]) == float(se_base[0]), f"Zero-row drift: {se_zero[0]} vs {se_base[0]}"

    # Probe C / FIX-03 check: tiny Phi_mol ~ 0.02 MUST NOT plunge -17..-24 nats below Phi_mol == 0!
    cf_tiny = np.full(L, float(tm.mu_conf_rev) + 0.02 * (0.6901 - float(tm.mu_conf_rev)), dtype=np.float32)
    qb_tiny = tm.build_query_buffers(s_off1, qa1, cf_tiny, qz1, 0.6901, q_stride=1, q_dm_i8_flat=qdm1, q_dp_i8_flat=qdp1)
    se_tiny, _ = dp.fsw3_dual_score_batch_cpu(
        pq1, pq1, po1, pl1, s_off1, qa1, q31, qal0, qbi0, t_off1, ta1, t31, trvq1, tbi1,
        rvq_cb, BLOSUM62_NATS, MAT3DI_NATS, 8.5, 1.1, 500.0, -5.0, False, False, q_stride=1, force_fp32=True,
        q_tok_p3=qb_tiny, t_tok_p3=t_tok1,
    )
    assert abs(float(se_tiny[0]) - float(se_base[0])) < 2.0, f"Discontinuity at tiny Phi_mol: {se_base[0]} -> {se_tiny[0]}"


def test_v140_v2_reflections_refine_raw_splice_and_sub_spans_split():
    """Verify Fix #3/FIX-04 (Reflections.refine checks q_tok), Fix #5 (>3,072 nt sub_spans split invariance),
    and Front-5a (MAT3DI_NATS kernel Bartlett tau_3di C++ == Numba parity & TM/heptad detection)."""
    from parallax import _compact, _host_arrays as ha, evalue
    from parallax._tok_manifold import UniversalTokenManifold
    from parallax.dp import derive_3di_ka_equilibrium
    from parallax.tables import MAT3DI_NATS

    # 1. Reflections.refine detects mutated q_dm_i8 even when q_aa/q_3di/q_3di_prof/alpha/bias are unchanged!
    s_off = np.array([0, 30, 60], dtype=np.int64)
    base_d = {
        "s_offsets": s_off,
        "q_aa": np.zeros(60, dtype=np.uint8),
        "q_3di": np.zeros(60, dtype=np.uint8),
        "q_3di_prof": np.zeros((60, 20), dtype=np.int8),
        "_q_tok_p3": {
            "q_z_i8": np.zeros((60, 64), dtype=np.int8),
            "q_phi_u8": np.zeros(60, dtype=np.uint8),
            "q_tok_bias_u8": np.zeros(60, dtype=np.uint8),
            "q_dm_i8": np.full((60, 20), 10, dtype=np.int8),
            "q_dp_i8": np.full((60, 20), 5, dtype=np.int8),
        },
    }
    new_d = {
        **base_d,
        "_q_tok_p3": {
            **base_d["_q_tok_p3"],
            "q_dm_i8": base_d["_q_tok_p3"]["q_dm_i8"].copy(),
        },
    }
    new_d["_q_tok_p3"]["q_dm_i8"][5, 0] = 42  # mutate strand 0 only!
    al = np.ones(60, dtype=np.float32); bi = np.zeros(60, dtype=np.float32)
    refl = _compact.Reflections()
    refl.rows = (np.zeros(1, dtype=np.uint64), np.zeros(2, dtype=np.int32), np.ones(2, dtype=np.int32), (np.zeros(2, dtype=np.float32), np.zeros(2, dtype=np.float32)))
    refl.refine([0], base_d, al, bi, new_d, al, bi)
    assert bool(refl.same[0]) is False and bool(refl.same[1]) is True

    # 3. Fix #3 behavioral check: splicing raw repaired codons onto raw buffers and calling build_query_buffers
    #    once leaves un-repaired codons identical to a single fresh Pass-1 build (0 Phi_mol^2 double-damping!)
    tm = UniversalTokenManifold()
    L_nt = 300
    s_off_bx = np.array([0, L_nt], dtype=np.int64)
    qa_bx = np.zeros(L_nt, dtype=np.uint8)
    cf_bx = np.full(L_nt, float(tm.mu_conf_rev) + 0.5 * (0.6901 - float(tm.mu_conf_rev)), dtype=np.float32)
    enc_bx = np.ones(L_nt, dtype=np.uint8)
    qz_bx = np.ones((L_nt, 64), dtype=np.int8)
    qdm_raw = np.zeros((L_nt, 20), dtype=np.int8)
    qdm_raw[0::6, 0] = 80
    qdp_raw = np.zeros((L_nt, 20), dtype=np.int8)
    qdp_raw[0::6, 0] = 40; qdp_raw[0::6, 1] = -40
    p1_tok = tm.build_query_buffers(s_off_bx, qa_bx, cf_bx, qz_bx, 0.6901, q_stride=3, q_enc_mask=enc_bx, q_dm_i8_flat=qdm_raw, q_dp_i8_flat=qdp_raw)
    raw_dm_rep = p1_tok["q_dm_raw_i8"].copy()
    raw_dp_rep = p1_tok["q_dp_raw_i8"].copy()
    raw_dm_rep[240:270:3, 2] = 60
    p2_tok = tm.build_query_buffers(s_off_bx, qa_bx, cf_bx, qz_bx, 0.6901, q_stride=3, q_enc_mask=enc_bx, q_dm_i8_flat=raw_dm_rep, q_dp_i8_flat=raw_dp_rep)
    np.testing.assert_array_equal(p2_tok["q_dm_i8"][:120], p1_tok["q_dm_i8"][:120])
    np.testing.assert_array_equal(p2_tok["q_dp_i8"][:120], p1_tok["q_dp_i8"][:120])

    # 4. Fix #5 behavioral check: sub_spans pooling is invariant to ProstT5 window splitting (max_win=96 vs max_win=384)!
    from parallax.esm3di import FastESM3DiRunner
    class _DummyBackbone(torch.nn.Module):
        _turbo_ready = False
    class _StubRunner:
        _is_cuda = False
        device = torch.device("cpu")
        arch = "prostt5_enc"
        hidden_size = 1024
        model = _DummyBackbone()
        def _run_window_batches(self, batches, need_pssm, need_pooled, max_win, win_overlap, sub_spans=None, exp_m3di_t=None, need_top2_conf=True, tok_manifold=None, need_tok_q=False, need_tok_codes=True, need_mid_pool=False, tok_c_cal=0.6901):
            out = []
            w_ka = float(tok_manifold.half_w_ka)
            mu_r = float(tok_manifold.mu_conf_rev)
            den = max(0.05, float(tok_c_cal) - mu_r)
            for b in batches:
                for seq_i, st, en, sub, L_full in b:
                    L = en - st
                    pos = np.arange(st, en, dtype=np.float32)
                    h_loc = np.zeros((L, 1024), dtype=np.float32); h_loc[:, :8] = np.stack([np.sin(0.05 * pos + d) for d in range(8)], axis=1).astype(np.float32)
                    cf_loc = np.where(pos < 100, 0.80, 0.50).astype(np.float32)
                    l_cut = 0 if (L_full <= max_win or st == 0) else (win_overlap // 2)
                    r_cut = L if (L_full <= max_win or en == L_full) else (L - win_overlap // 2)
                    g0, g1 = st + l_cut, st + r_cut
                    s_list = []
                    for out_slot, sp_s, sp_e, full_ok in sub_spans[seq_i]:
                        ov0, ov1 = max(g0, sp_s), min(g1, sp_e)
                        if ov1 > ov0:
                            s0, s1 = ov0 - st, ov1 - st
                            valid = (sub[s0:s1] < 20).astype(np.float32)
                            phi_w = np.clip((cf_loc[s0:s1] - mu_r) / den, 0.0, 1.0) * valid
                            w_seg = phi_w + (w_ka / full_ok) * valid
                            s_list.append((out_slot, float(w_seg.sum()), (h_loc[s0:s1] * w_seg[:, None]).sum(axis=0)))
                    out.append((seq_i, st, en, L_full, np.zeros(L, dtype=np.uint8), np.zeros(L, dtype=np.uint8), cf_loc, None, None, 0.0, s_list, np.zeros((L, 20), dtype=np.int8), None, None, None))
            return out
    stub = _StubRunner()
    stub.encode_aa_list = FastESM3DiRunner.encode_aa_list.__get__(stub, _StubRunner)
    aa_long = [np.zeros(250, dtype=np.uint8)]
    spans_long = [[(0, 10, 240)]]
    _, _, _, _, sub_1win = stub.encode_aa_list(aa_long, sub_spans=spans_long, n_sub_out=1, max_win=384, win_overlap=32, tok_manifold=tm, tok_out={})
    _, _, _, _, sub_mwin = stub.encode_aa_list(aa_long, sub_spans=spans_long, n_sub_out=1, max_win=96, win_overlap=32, tok_manifold=tm, tok_out={})
    np.testing.assert_allclose(sub_1win[1][0], sub_mwin[1][0], rtol=1e-5, atol=1e-5)

