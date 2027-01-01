"""Behavioral, algebraic, reverse-complement, and multi-block invariance tests for
Tri-Scale Fold-Manifold Iterative Propagation & Dual-Boundary Trans-Frame Viterbi Stitching."""
from __future__ import annotations

from types import SimpleNamespace
import numpy as np

from parallax import engine as eng
from parallax import _iterative as it
from parallax.tables import AA_ALPHABET, MAT3DI_NATS, PROF_3DI_SCALE, STOP_IDX


_CODON_FOR_AA = {
    "A": "GCT", "C": "TGT", "D": "GAT", "E": "GAA", "F": "TTT",
    "G": "GGT", "H": "CAT", "I": "ATT", "K": "AAA", "L": "CTT",
    "M": "ATG", "N": "AAT", "P": "CCT", "Q": "CAA", "R": "CGT",
    "S": "TCT", "T": "ACT", "V": "GTT", "W": "TGG", "Y": "TAT",
}
_COMP_DNA = str.maketrans("ACGTacgt", "TGCAtgca")


def _revcomp(dna: str) -> str:
    return dna.translate(_COMP_DNA)[::-1]


class _ContextSensitiveFoldRunner:
    """Deterministic mock neural encoder whose residue confidence, 3Di profile, 64-D token,
    and 1,024-D fold embedding depend on intact local motif continuity across >= 20 AA.

    Simulates ProstT5's physical self-attention property: an intact continuous domain
    consisting of conserved 24-AA core motifs achieves high structural confidence (~0.88),
    whereas single-frame translations fragmented by frameshifts and out-of-frame stop-bearing
    segments suffer suppressed confidence (~0.46, near mu_conf_rev = 0.455).
    """

    hidden_size = 128

    def __init__(self, motif_vecs: list[np.ndarray]):
        self.motif_vecs = motif_vecs

    def encode_aa_list(
        self,
        aa_arrays: list[np.ndarray],
        need_pssm: bool = False,
        need_pooled: bool = False,
        sub_spans=None,
        n_sub_out: int = 0,
        need_3di_prof: bool = False,
        need_top2_conf: bool = True,
        single_seq_batches: bool = False,
        tok_manifold=None,
        tok_out: dict | None = None,
        need_tok_query_z: bool = True,
        need_tok_codes: bool = False,
    ):
        s3_list, s2_list, cf_list, prof_list, z_list = [], [], [], [], []
        pooled_rows = []
        sub_pooled = np.zeros((n_sub_out, self.hidden_size), dtype=np.float32) if (sub_spans is not None and n_sub_out > 0) else None
        sub_valid = np.zeros(n_sub_out, dtype=bool) if (sub_spans is not None and n_sub_out > 0) else None

        # A sequence is recognized as an intact folded domain iff >= 75% of its 12-AA windows
        # are stop-free and contain structured motif pattern (a[k] == (k_local % 17)).
        for seq_i, arr in enumerate(aa_arrays):
            L = len(arr)
            cf = np.full(L, 0.455, dtype=np.float32)
            s3 = np.zeros(L, dtype=np.uint8)
            z = np.zeros((L, 64), dtype=np.int8)
            # Detect contiguous motif runs of >= 18 sense residues matching our planted domain alphabet (< 15)
            is_motif = (arr < 15).astype(np.int32)
            n_motif_runs = 0
            k = 0
            while k < L:
                if is_motif[k]:
                    j = k
                    while j < L and is_motif[j]:
                        j += 1
                    if j - k >= 18:
                        n_motif_runs += 1
                        cf[k:j] = 0.86
                        s3[k:j] = (arr[k:j] % 20).astype(np.uint8)
                        for r in range(k, j):
                            z[r, int(arr[r]) % 64] = 110
                    k = j
                else:
                    k += 1
            # Local secondary structure (conf ~0.62) for >= 25 motif residues; full-domain cooperative
            # tertiary fold (conf ~0.91, dom_emb = motif_vecs[0]) when >= 110 motif residues are stitched stop-free!
            total_motif_res = int(np.sum(cf > 0.5))
            has_stops = bool(np.any(arr[:-1] == STOP_IDX)) if L > 1 else False
            if total_motif_res >= 110 and not has_stops:
                cf = np.where(arr < 15, np.float32(0.91), cf)
                dom_emb = self.motif_vecs[0].copy()
            elif total_motif_res >= 25:
                cf = np.where(cf > 0.5, np.float32(0.62), np.float32(0.455))
                dom_emb = (0.4 * self.motif_vecs[0] + 0.6 * self.motif_vecs[1])
                dom_emb /= np.linalg.norm(dom_emb)
            else:
                cf = np.full(L, 0.455, dtype=np.float32)
                dom_emb = self.motif_vecs[1].copy()

            prof = np.clip(np.rint(MAT3DI_NATS[s3] * PROF_3DI_SCALE), -127, 127).astype(np.int8)
            s3_list.append(s3)
            s2_list.append(s3)
            cf_list.append(cf)
            prof_list.append(prof)
            z_list.append(z)
            if need_pooled:
                pooled_rows.append(dom_emb.astype(np.float32))
            if sub_pooled is not None and sub_spans is not None:
                for out_slot, a0, a1 in sub_spans[seq_i]:
                    if a1 > a0:
                        sub_pooled[out_slot] = dom_emb.astype(np.float32)
                        sub_valid[out_slot] = True

        if tok_out is not None and need_tok_query_z:
            tok_out["z_i8"] = z_list

        if sub_pooled is not None:
            ret_pool = (np.stack(pooled_rows, axis=0) if need_pooled and pooled_rows else None, sub_pooled, sub_valid)
        else:
            ret_pool = np.stack(pooled_rows, axis=0) if (need_pooled and pooled_rows) else None

        if need_3di_prof:
            return s3_list, s2_list, cf_list, None, ret_pool, prof_list
        return s3_list, s2_list, cf_list, None, ret_pool


def _build_frameshifted_domain_dna() -> tuple[str, str]:
    """Construct a 4-segment frameshifted coding transcript (3 +1bp insertions) whose
    single frames each hit internal stop codons and out-of-frame >= 15 residues, plus
    an uninterrupted control transcript."""
    # Pick residues from AA_ALPHABET[:14] whose shifted reading frames generate TAA/TAG/TGA stops
    # "Y" = TAT, "K" = AAA -> "TATA AA..." -> frame +1 has "ATA" (I), frame +2 has "TAA" (STOP!)
    seg = "ACDEFGHIKLMNPQ" * 3  # 42 AA, all indices < 15
    block_cds = "".join(_CODON_FOR_AA[ch] for ch in ("NNK" * 2 + seg[:39]))
    fs_dna = block_cds + "A" + block_cds + "C" + block_cds + "G" + block_cds
    clean_dna = block_cds * 4
    return fs_dna, clean_dna


def test_dual_boundary_transframe_stitch_recovery_and_revcomp_symmetry():
    """Frameshifted transcript recovers full-domain confidence, tokens, and pooled fold vector,
    is 100% invariant under reverse-complementation, leaves uninterrupted transcripts untouched,
    and rejects non-coding shuffled DNA."""
    rng = np.random.default_rng(20261227)
    v_fold = rng.normal(size=128).astype(np.float32); v_fold /= np.linalg.norm(v_fold)
    v_null = rng.normal(size=128).astype(np.float32); v_null /= np.linalg.norm(v_null)
    runner = _ContextSensitiveFoldRunner([v_fold, v_null])
    tm_mock = SimpleNamespace(mu_conf_rev=0.454634, supports_runner=lambda r: True)
    models = SimpleNamespace(runner=runner, acquire_runner=lambda: runner, tok_manifold=tm_mock, c_cal=0.72, hidden_size=128)

    fs_dna, clean_dna = _build_frameshifted_domain_dna()
    fs_rc = _revcomp(fs_dna)
    # Non-coding random DNA with stops in every frame
    rand_dna = "".join(rng.choice(list("ACGT"), size=450))

    qd_fwd = eng._encode_queries([("fs_q", fs_dna)], models, need_3di_prof=True, need_pooled=True, want_tok=True)
    qd_rc = eng._encode_queries([("fs_q_rc", fs_rc)], models, need_3di_prof=True, need_pooled=True, want_tok=True)
    qd_clean = eng._encode_queries([("clean_q", clean_dna)], models, need_3di_prof=True, need_pooled=True, want_tok=True)
    qd_rand = eng._encode_queries([("rand_q", rand_dna)], models, need_3di_prof=True, need_pooled=True, want_tok=True)

    # 1. Frameshifted transcript must achieve high cooperative fold confidence (> 0.80) on stitched codons
    assert float(qd_fwd["q_conf"].max()) > 0.85, f"Expected stitched domain conf > 0.85, got {qd_fwd['q_conf'].max()}"
    assert float(qd_fwd["win_frame_conf"].max()) > 0.80
    # Pooled window vector on dominant frame must align with v_fold (not v_null!)
    best_f_fwd = int(np.argmax(qd_fwd["win_frame_conf"][0]))
    cos_fold = float(np.dot(qd_fwd["win_pooled"][0, best_f_fwd], v_fold))
    assert cos_fold > 0.99, f"Expected stitched pooled vector to match v_fold, got cos={cos_fold}"

    # 2. Exact reverse-complement symmetry: forward strand (si=0) of D == reverse strand (si=1) of revcomp(D)!
    s_off_f = qd_fwd["s_offsets"]; s_off_r = qd_rc["s_offsets"]
    np.testing.assert_array_equal(
        qd_fwd["q_3di"][s_off_f[0]:s_off_f[1]],
        qd_rc["q_3di"][s_off_r[1]:s_off_r[2]],
    )
    np.testing.assert_allclose(
        qd_fwd["q_conf"][s_off_f[0]:s_off_f[1]],
        qd_rc["q_conf"][s_off_r[1]:s_off_r[2]],
        rtol=0.0, atol=0.0,
    )
    np.testing.assert_array_equal(
        qd_fwd["_q_z_i8"][s_off_f[0]:s_off_f[1]],
        qd_rc["_q_z_i8"][s_off_r[1]:s_off_r[2]],
    )

    # 3. Non-coding random DNA must NOT get boosted above baseline (~0.46)
    assert float(qd_rand["q_conf"].max()) <= 0.47
    # 4. Uninterrupted clean transcript keeps its native single-frame encoding untouched
    assert float(qd_clean["q_conf"].max()) > 0.85


def test_spherical_fold_barycenter_multiblock_shuffle_invariance():
    """_spherical_fold_barycenter is bit-identical across 1-block, 4-block, and shuffled-target layouts,
    and expands short-read effective length monotonically with seed coherence."""
    rng = np.random.default_rng(42)
    M, K, ds = 8, 16, 16
    d = M * ds
    mu_raw = rng.normal(scale=0.1, size=d).astype(np.float32)
    cb = rng.normal(size=(M, K, ds)).astype(np.float32)

    n_t = 12
    codes_all = rng.integers(0, K, size=(n_t, M), dtype=np.uint8)
    lens_all = rng.integers(180, 280, size=n_t, dtype=np.int64)
    gates_all = rng.uniform(0.4, 0.95, size=n_t).astype(np.float32)
    digs_all = [(int(rng.integers(1, 1 << 60)), int(rng.integers(1, 1 << 60))) for _ in range(n_t)]

    def _make_blk(idxs: list[int]):
        toff = np.r_[np.int64(0), np.cumsum(lens_all[idxs], dtype=np.int64)]
        g_sub = gates_all[idxs]
        return SimpleNamespace(
            pq_centroids=cb,
            t_pq=codes_all[idxs],
            t_offsets=toff,
            has_tok_store=True,
            get_target_fold_gate=lambda c_cal, _g=g_sub: _g,
        )

    # 1-block layout
    idx_1b = SimpleNamespace(blocks=[_make_blk(list(range(n_t)))])
    # 3-block layout
    splits = [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]]
    idx_3b = SimpleNamespace(blocks=[_make_blk(sp) for sp in splits])
    # Shuffled 3-block layout
    perm = rng.permutation(n_t).tolist()
    sh_splits = [perm[:5], perm[5:9], perm[9:]]
    idx_sh3 = SimpleNamespace(blocks=[_make_blk(sp) for sp in sh_splits])

    fm_mock = SimpleNamespace(mu_raw_np=mu_raw)
    q_vec = (mu_raw + rng.normal(size=d)).astype(np.float32)
    chosen = [1, 4, 6, 9, 11]
    weights = {t: float(0.2 + 0.15 * i) for i, t in enumerate(chosen)}

    srecs_1b = [(digs_all[t], 0, t, weights[t]) for t in chosen]
    srecs_3b = []
    for bi, sp in enumerate(splits):
        for lti, orig_t in enumerate(sp):
            if orig_t in weights:
                srecs_3b.append((digs_all[orig_t], bi, lti, weights[orig_t]))
    srecs_sh3 = []
    for bi, sp in enumerate(sh_splits):
        for lti, orig_t in enumerate(sp):
            if orig_t in weights:
                srecs_sh3.append((digs_all[orig_t], bi, lti, weights[orig_t]))
    rng.shuffle(srecs_sh3)

    v1, l1, c1 = it._spherical_fold_barycenter(q_vec, 50.0, 0.55, srecs_1b, idx_1b, fm_mock, 0.72, 0.454634)
    v3, l3, c3 = it._spherical_fold_barycenter(q_vec, 50.0, 0.55, srecs_3b, idx_3b, fm_mock, 0.72, 0.454634)
    vs, ls, cs = it._spherical_fold_barycenter(q_vec, 50.0, 0.55, srecs_sh3, idx_sh3, fm_mock, 0.72, 0.454634)

    np.testing.assert_array_equal(v1, v3)
    np.testing.assert_array_equal(v1, vs)
    assert l1 == l3 == ls and l1 > 50.0
    assert c1 == c3 == cs


def test_v120_coherence_damping_continuity_and_nonfinite_immutability():
    """Verify true ||R_fold||_2 coherence damping across float32 antipodal seeds (zero cliff at r_coh=0) and NaN/Inf immutability."""
    from parallax import _iterative as it

    d = 16
    mu_rev, c_cal = 0.454634, 0.6826
    class _FM:
        mu_raw_np = np.zeros(d, dtype=np.float32)

    u = np.zeros(d, dtype=np.float32); u[0] = 1.0
    v_anti = -u.copy()
    v_near = -u.copy(); v_near[1] = 1e-7; v_near /= np.linalg.norm(v_near)

    class _Blk:
        has_tok_store = False
        t_offsets = np.array([0, 100, 200], dtype=np.int64)
        def __init__(self, vecs):
            self._vecs = vecs
        t_pq = np.array([[0], [1]], dtype=np.uint8)
        @property
        def pq_centroids(self):
            return self._vecs[None, :, :]

    class _Idx:
        def __init__(self, vecs):
            self.blocks = [_Blk(vecs)]

    # Exact antipode (w_bal == phi_q0 -> ||R_fold||_2 == 0) -> continuous damp to mu_rev!
    w_bal = (0.567415 - mu_rev) / (c_cal - mu_rev)
    idx_exact = _Idx(np.stack([v_anti, v_anti]))
    _, _, c_exact = it._spherical_fold_barycenter(u, 100.0, 0.567415, [((1, 1), 0, 0, w_bal)], idx_exact, _FM(), c_cal, mu_rev)
    assert abs(c_exact - mu_rev) < 1e-6, f"Exact antipode must damp to mu_rev, got {c_exact}"

    # Near-antipode (float32 rounding noise r_coh ~ 5e-8) -> continuous near mu_rev!
    idx_near = _Idx(np.stack([v_near, v_near]))
    _, _, c_near = it._spherical_fold_barycenter(u, 100.0, 0.567415, [((1, 1), 0, 0, w_bal)], idx_near, _FM(), c_cal, mu_rev)
    assert abs(c_near - mu_rev) < 1e-4 and abs(c_near - c_exact) < 1e-4, f"Discontinuity near r_coh=0: {c_exact} vs {c_near}"

    # Inf / NaN immutability on q_raw_1d, q_conf_raw, w_k, and pq_centroids
    q_inf = u.copy(); q_inf[2] = np.inf
    out_v, out_l, out_c = it._spherical_fold_barycenter(q_inf, 100.0, 0.60, [((1, 2), 0, 0, 1.0)], idx_exact, _FM(), c_cal, mu_rev)
    assert out_v is not None and np.isfinite(out_v).all() and np.isfinite(out_l) and np.isfinite(out_c)

    out_v2, out_l2, out_c2 = it._spherical_fold_barycenter(u, 100.0, float("nan"), [((1, 2), 0, 0, 1.0)], idx_exact, _FM(), c_cal, mu_rev)
    assert out_v2 is u and out_l2 == 100.0

    _, out_l3, out_c3 = it._spherical_fold_barycenter(u, 100.0, 0.60, [((1, 2), 0, 0, float("nan"))], idx_exact, _FM(), c_cal, mu_rev)
    assert out_l3 == 100.0 and out_c3 == 0.60

    bad_vecs = np.stack([u, u]).copy(); bad_vecs[0, 3] = np.nan
    _, out_l4, out_c4 = it._spherical_fold_barycenter(u, 100.0, 0.60, [((1, 2), 0, 0, 1.0)], _Idx(bad_vecs), _FM(), c_cal, mu_rev)
    assert out_l4 == 100.0 and out_c4 == 0.60


def test_v120_lossless_gate_floor_one_skips_antisense_prostt5_calls():
    """Verify clean uninterrupted CDS saturating opp_u_phi == 1.0 reaches the lossless gate at
    engine.py and skips all wasted antisense ProstT5 calls (fails with 2 calls if gate is disabled)."""
    from parallax import engine

    # 870-nt clean sense ORF (0 stops in sense frame 0) with [2, 2, 2] stops across antisense frames 0/1/2
    # so the antisense 3-state Viterbi stitcher genuinely switches frames and hits the lossless opp_u_phi >= 1.0 gate.
    filler = "GCT" * 40
    sense_dna = (
        filler + "TTA" + filler + "GCTTAC" + filler + "GTTATG" + filler
        + "TTA" + filler + "GCTTAC" + filler + "GTTATG" + filler
    )
    _, q_aa_s0, _, q_aa_s1 = engine.dna_to_2strand_codons(sense_dna)
    L = len(q_aa_s0)
    s_aa_list = [q_aa_s0, q_aa_s1]
    s_offsets = np.array([0, L, 2 * L], dtype=np.int64)
    tot = 2 * L
    q_3di = np.zeros(tot, dtype=np.uint8)
    q_prof = np.zeros((tot, 20), dtype=np.int8)
    q_conf = np.full(tot, 0.45, dtype=np.float32)
    # Sense frame 0 saturates foldability == 1.0 (c_cal = 0.6826 -> conf = 0.90 clips phi to 1.0!)
    q_conf[0:L:3] = 0.90
    q_enc = np.ones(tot, dtype=np.uint8)

    calls = []
    class _SpyRunner:
        def encode_aa_list(self, seqs, **kw):
            calls.append(len(seqs))
            raise AssertionError(f"Should never encode antisense candidates when opp_u_phi >= 1.0 (got {len(seqs)})!")

    class _M:
        c_cal = 0.6826

    win_by_si = [[(0, 0, L)], [(1, 0, L)]]
    n_acc = engine._dual_boundary_transframe_viterbi_stitch(
        Nq=1,
        s_aa_list=s_aa_list,
        s_offsets=s_offsets,
        win_by_si=win_by_si,
        q_3di_flat=q_3di,
        q_conf_flat=q_conf,
        q_3di_prof_flat=q_prof,
        q_z_i8_flat=None,
        q_encoded_mask=q_enc,
        win_pooled=np.zeros((2, 3, 16), dtype=np.float32),
        win_frame_conf=np.zeros((2, 3), dtype=np.float32),
        need_3di_prof=True,
        need_pooled=False,
        p_stop=3.0 / 64.0,
        runner_q=_SpyRunner(),
        tm_q=None,
        models=_M(),
    )
    assert n_acc == 0 and calls == [], f"Wasted ProstT5 calls on saturated sense ORF: {calls}"


def test_v120_modes_blastp_pass2_respects_damped_q_fold_conf_override(monkeypatch):
    """Pure behavioral proof (zero source inspection) killing v1.1.0 and np.maximum(conf, q_fold_conf_override):
    verifies _blastp_chunk_against_block forwards damped q_fold_conf_override (< raw q_alpha^2) and q_fold_aa_lens to fm.compute_pair_b_nats_blastp."""
    import pytest
    from parallax import modes
    from types import SimpleNamespace

    captured = {}
    class _SpyFM:
        b_max = 10.0
        def supports_block(self, blk): return True
        def corrob_cal(self, is_bp): return (0.30, 0.10, 1.0)
        def compute_pair_b_nats_blastp(self, pq, pt, fplen, toff, q_pooled, blk, q_fold_conf=None, **kw):
            captured["q_fconf"] = np.asarray(q_fold_conf, dtype=np.float32).copy()
            captured["fplen"] = np.asarray(fplen, dtype=np.int32).copy()
            raise StopIteration("captured")

    class _SpyBlk:
        n_targets = 1
        has_tok_store = False
        t_offsets = np.array([0, 60], dtype=np.int64)
        t_aa = np.full(60, 1, dtype=np.uint8)
        t_3di = np.zeros(60, dtype=np.uint8)
        t_bias = np.zeros(60, dtype=np.uint8)
        def _target_views(self):
            return {"t_offsets": self.t_offsets, "t_aa": self.t_aa, "t_3di": self.t_3di, "t_bias": self.t_bias, "t_rvq": np.zeros(60, dtype=np.uint8)}
        def get_target_tau(self): return np.ones(1, dtype=np.float32)

    class _SpyIdx:
        n_blocks = 1
        n_targets = 1
        total_aa = 60
        has_tok_store = False
        blocks = [_SpyBlk()]
        cal_evo = cal_joint = cal_evo_blastp = cal_joint_blastp = SimpleNamespace(lam0=0.30, K0=0.10, h_entropy=0.50)

    class _SpyModels:
        device = "cpu"
        fold_manifold = _SpyFM()
        cal_evo = cal_joint = cal_evo_blastp = cal_joint_blastp = SimpleNamespace(lam0=0.30, K0=0.10, h_entropy=0.50)
        w_3di_max = 1.0
        c_cal = 0.6826
        aa_bg = np.full(20, 0.05, dtype=np.float32)
        rvq_cb = np.zeros((4, 16, 20), dtype=np.float32)

    monkeypatch.setattr(modes, "fsw3_dual_score_batch_cpu", lambda *a, **kw: (np.array([40.0], np.float32), np.array([40.0], np.float32)))
    L = 50
    try:
        modes._blastp_chunk_against_block(
        q_names=["q0"],
        q_aa_lens=np.array([L], dtype=np.int32),
        s_offsets=np.array([0, L], dtype=np.int64),
        q_aa_flat=np.full(L, 1, dtype=np.uint8),
        q_3di_flat=np.zeros(L, dtype=np.uint8),
        q_alpha_joint=np.full(L, 0.95, dtype=np.float32),
        q_alpha_pref=np.full(L, 0.95, dtype=np.float32),  # raw conf = 0.95^2 = 0.9025!
        q_alpha_zero=np.zeros(L, dtype=np.float32),
        q_bias=np.zeros(L, dtype=np.float32),
        q_3di_prof=None,
        q_pooled=np.ones((1, 16), dtype=np.float32),
        q_gpu=None,
        blk=_SpyIdx.blocks[0],
        idx=_SpyIdx(),
        models=_SpyModels(),
        evalue=10.0,
        max_target_seqs=10,
        use_joint_channel=True,
        use_dense_prefilter=True,
        use_layer2_comp=False,
        use_layer3_rev=False,
        use_gpu=False,
        t_accum={"t_prefilter_s": 0.0, "t_align_s": 0.0, "t_evalue_s": 0.0, "n_dp_pairs": 0},
        preselected=(np.array([0], dtype=np.int32), np.array([0], dtype=np.int32)),
        preselected_tau=np.ones(1, dtype=np.float32),
        q_fold_aa_lens=np.array([180], dtype=np.int32),
            q_fold_conf_override=np.array([0.46], dtype=np.float32),  # damped < 0.9025!
        )
    except StopIteration:
        pass
    assert "q_fconf" in captured and captured["q_fconf"][0] == pytest.approx(0.46, abs=1e-5)
    assert captured["fplen"][0] == 180
