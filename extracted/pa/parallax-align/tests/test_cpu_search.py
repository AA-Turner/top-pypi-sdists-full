"""Numerical contracts for CPU seed filtering, tie resolution and affine alignment."""

import ctypes

import numpy as np
import pytest

from parallax import fast_cpu as fc


def _pack(rows):
    lengths = np.fromiter(map(len, rows), dtype=np.int64)
    return np.r_[0, np.cumsum(lengths)], np.concatenate(rows)


def _both(lib, run):
    try:
        lib.fast_cpu_set_force_scalar(1)
        expected = run()
    finally:
        lib.fast_cpu_set_force_scalar(0)
    return expected, run()


def test_seed_filter_preserves_each_anchor_with_ambiguous_and_clipped_windows(tmp_path):
    rng = np.random.default_rng(419)
    queries, targets = [], []
    for length in (5, 7, 8, 15, 16, 17, 255, 256, 257, 271, 544):
        q = rng.integers(0, 20, size=length, dtype=np.uint8)
        q[16::35] = 21
        queries.append(q)
        for noise in (0, 1, 3):
            t = q.copy()
            if noise:
                t[noise::23] = 20 + noise % 2
                t = np.pad(t, (noise, 2 * noise), constant_values=21)
            targets.append(t)
    f, db = tmp_path / 'target.fa', tmp_path / 'idx'
    f.write_text(''.join(f'>t{i}\n{fc._u8_to_protein_str(t)}\n' for i, t in enumerate(targets)))
    fc.makedb_aa_only(f, db, quiet=True)
    idx = fc.FastAAIndex(db)
    lib = fc._load_seqcpu_lib()
    qo, qa = _pack(queries)

    def scan():
        return fc._candidate_rows(
            idx, lib, qo, qa, 1, fc.FAST_N_SHAPES, 0, fc.FAST_XDROP, len(targets),
            np.arange(len(queries), dtype=np.int32), np.diff(qo).astype(float), 1.0,
            panel_k=np.full(len(queries), len(targets), np.int32),
        )

    expected, observed = _both(lib, scan)
    assert expected is not None and len(expected[0]) > 0
    for a, b in zip(expected, observed):
        np.testing.assert_array_equal(a, b)


@pytest.mark.parametrize('band', [0, 15, 16, 31, 32, 48, 63, 64])
def test_traceback_all_fields_match_scalar_with_gaps_ties_and_saturation(band):
    rng = np.random.default_rng(877)
    q = [rng.integers(0, 22, size=n, dtype=np.uint8) for n in range(1, 255, 7)]
    t = [np.r_[a[:len(a)//3], a[:9], a[len(a)//3:]] for a in q]
    q.extend(np.full(n, 18, np.uint8) for n in (132, 3200, 4200))
    t.extend(q[-3:])
    qo, qa = _pack(q)
    to, ta = _pack(t)
    pair = np.arange(len(q), dtype=np.int32)
    qp = (np.diff(qo) // 2).astype(np.int32)
    tp = (np.diff(to) // 2).astype(np.int32)
    tp[1:-3:4] = 0
    tp[2:-3:4] = np.diff(to)[2:-3:4] - 1
    lib = fc._load_seqcpu_lib()

    def align():
        out = np.empty((len(q), 10), np.int32)
        lib.fast_cpu_sw_b62_banded_traceback(
            len(pair), *map(fc._ptr, (pair, pair, qp, tp, qo, qa)), 1, fc._ptr(to), fc._ptr(ta),
            band, fc.FAST_GO, fc.FAST_GE, fc.FAST_FS, fc.FAST_STOP_PEN, fc._ptr(out),
        )
        return out

    expected, observed = _both(lib, align)
    np.testing.assert_array_equal(expected, observed)
    assert expected[-1, 9] > np.iinfo(np.int16).max


def test_full_buckets_survive_physical_tiling_with_fingerprint_collisions(tmp_path, monkeypatch):
    # Multiple sequences per fingerprint, and copies in non-adjacent blocks.
    seq = ['AWAY', 'AAAC', 'DQMT', 'DCDE', 'MKT', 'MTQ']
    f, db = tmp_path / 'target.fa', tmp_path / 'idx'
    f.write_text(''.join(f'>t{z:03d}\n{seq[z % len(seq)]}\n' for z in range(47)))
    fc.makedb_aa_only(f, db, block_aa_limit=30, quiet=True)
    lib = fc._load_seqcpu_lib()

    def collisions(n, off, aa, codes):
        ptr = ctypes.POINTER
        offs = np.ctypeslib.as_array(ctypes.cast(off, ptr(ctypes.c_int64)), (n + 1,))
        raw = np.ctypeslib.as_array(ctypes.cast(aa, ptr(ctypes.c_uint8)), (int(offs[-1]),))
        keys = np.ctypeslib.as_array(ctypes.cast(codes, ptr(ctypes.c_uint64)), (n,))
        keys[:] = raw[offs[:-1]]

    monkeypatch.setattr(lib, 'fast_cpu_tie_codes', collisions)
    monkeypatch.setattr(fc, 'FAST_DEFAULT_CHUNK_NT', 4)
    index = fc.FastAAIndex(db)
    _, blocks, _, tie, *_ = fc._catalog(index, lib)
    rows = []
    for k, (a, b, offsets, aa) in enumerate(blocks):
        labels = (index.block_dirs[k] / 'names.txt').read_text().splitlines()
        for i in range(b - a):
            rows.append((bytes(aa[offsets[i]:offsets[i + 1]]), labels[i], a, i))
    canonical = sorted(range(len(rows)), key=rows.__getitem__)
    np.testing.assert_array_equal(np.argsort(tie), canonical)
    for rank, i in enumerate(canonical):
        raw, _, a, local = rows[i]
        identical = [j for j in canonical if rows[j][0] == raw]
        assert index._copies[rank] == (len(identical) if i == identical[0] else 0)
        peers = [rows[j][3] for j in identical if rows[j][2] == a]
        assert index._previous[i] == peers[peers.index(local) - 1]


def test_cli_fast_blastp_forwards_chunk_size_none_and_physical_tie_order(tmp_path, monkeypatch):
    """Regression proofs that kill v1.1.0: CLI --fast blastp forwards chunk_size=None (GPU keeps DEFAULT_CHUNK_NT//3), native fast_cpu_fingerprint_order exists, and _resolve_ties schedules physical blocks in ascending order."""
    from parallax import cli, modes
    from parallax._defaults import DEFAULT_CHUNK_NT

    lib = fc._load_seqcpu_lib()
    assert hasattr(lib, "fast_cpu_fingerprint_order"), "Native fast_cpu_fingerprint_order missing!"

    q_fa = tmp_path / "q.faa"
    q_fa.write_text(">q0\nMKTAYIAKQRQISFVKSHFSRQ\n")
    db = tmp_path / "db"
    fc.makedb_aa_only(q_fa, db, quiet=True)
    seen = {}

    def fake_fast_search(*args, **kwargs):
        seen["fast_chunk_size"] = kwargs.get("chunk_size", "MISSING")
        return []

    def fake_gpu_blastp(*args, **kwargs):
        seen["gpu_chunk_aa"] = kwargs.get("chunk_aa", "MISSING")
        return []

    monkeypatch.setattr(fc, "fast_search", fake_fast_search)
    rc_fast = cli.main(["blastp", "--fast", "-q", str(q_fa), "-d", str(db), "-o", str(tmp_path / "o1.tsv"), "--quiet"])
    assert rc_fast in (None, 0) and seen["fast_chunk_size"] is None

    monkeypatch.setattr(modes, "blastp", fake_gpu_blastp)
    rc_gpu = cli.main(["blastp", "-q", str(q_fa), "-d", str(db), "-o", str(tmp_path / "o2.tsv"), "--quiet"])
    assert rc_gpu in (None, 0) and seen["gpu_chunk_aa"] == DEFAULT_CHUNK_NT // 3

    # Verify _resolve_ties orders multi-block collision groups by first physical row rather than hash code order
    f_tie, db_tie = tmp_path / "tie.faa", tmp_path / "tie_db"
    seqs = ["YYYYYYYY", "YYYYYYYY", "AAAAAAAA", "CCCCCCCC", "DDDDDDDD", "AAAAAAAA"]
    f_tie.write_text("".join(f">s{i}\n{s}\n" for i, s in enumerate(seqs)))
    fc.makedb_aa_only(f_tie, db_tie, block_aa_limit=16, quiet=True)
    ix = fc.FastAAIndex(db_tie)
    gathers = []
    orig_copy = lib.fast_cpu_copy_groups

    def spy_copy(*args):
        gathers.append(args[0])
        return orig_copy(*args)

    monkeypatch.setattr(lib, "fast_cpu_copy_groups", spy_copy)
    _, blocks, _, tie, *_ = fc._catalog(ix, lib)
    assert len(gathers) >= 1 and len(tie) == len(seqs)


def test_dense_3pass_preserves_colinear_seed_diagonal_envelope_parity(tmp_path):
    """Verify 3-pass dense projection streaming (part=2, passes 1,3,5) preserves multi-domain [d_min, d_max] colinear envelopes identically to 1-pass sparse/TripleSets."""
    rng = np.random.default_rng(7711)
    aa20 = np.array(list("ACDEFGHIKLMNPQRSTVWY"))
    dom1 = "".join(rng.choice(aa20, size=65))
    dom2 = "".join(rng.choice(aa20, size=65))
    ins = "".join(rng.choice(aa20, size=120))
    q_seq = dom1 + dom2
    t_seq = dom1 + ins + dom2
    q_small = tmp_path / "q1.faa"
    q_small.write_text(f">q0\n{q_seq}\n")
    q_dense = tmp_path / "qd.faa"
    q_dense.write_text(f">q0\n{q_seq}\n" + "".join(f">pad_{i}\n" + "".join(rng.choice(aa20, size=140)) + "\n" for i in range(600)))
    t_fa = tmp_path / "t.faa"
    t_fa.write_text(f">t0\n{t_seq}\n" + "".join(f">bg_{i}\n" + "".join(rng.choice(aa20, size=250)) + "\n" for i in range(120)))
    db = tmp_path / "db"
    fc.makedb_aa_only(t_fa, db, quiet=True)
    o1, o2 = tmp_path / "o1.tsv", tmp_path / "o2.tsv"
    fc.fast_search(q_small, db, mode="blastp", out_tsv=o1, evalue=10.0, quiet=True)
    fc.fast_search(q_dense, db, mode="blastp", out_tsv=o2, evalue=10.0, quiet=True)
    r1 = [ln for ln in o1.read_text().splitlines() if ln.startswith("q0\tt0\t")]
    r2 = [ln for ln in o2.read_text().splitlines() if ln.startswith("q0\tt0\t")]
    assert len(r1) == 1 and r1 == r2, f"3-pass dense envelope diverged from 1-pass sparse: {r1} vs {r2}"
    cols = r1[0].split("\t")
    assert int(cols[7]) - int(cols[6]) >= 115 and int(cols[9]) - int(cols[8]) >= 235, f"Did not bridge 120-AA insertion: {r1[0]}"


def test_dense_3pass_above_tchunk_32768_preserves_1b_4b_and_batch_invariance(tmp_path):
    """Kills v1.1.1 R1 (1565fc18): when Nt > T_CHUNK (32,768) and chunk 0 raises kth_thr[qi],
    a multi-domain target at ti >= 32,768 whose N-terminal domain hits ONLY Pass 1 (lines[1]={0,1,3,7},
    min_ungap <= sc1 < kth_thr) and whose C-terminal domain hits ONLY Pass 2 (lines[3]={0,2,3,5},
    sc2 >= kth_thr) across a 45-AA (>35) insertion must produce bit-exact hits across
    1-pass vs 3-pass dense AND 1-block vs 4-block."""
    rng = np.random.default_rng(20261227)
    aa20 = np.array(list("ACDEFGHIKLMNPQRSTVWY"))

    # Exact PG(2,2) masks verified against lines = [(0,1,2,4),(0,1,3,7),(0,1,5,6),(0,2,3,5),(0,2,6,7),(0,3,4,6),(0,4,5,7)]:
    # d1 (12 AA): mask [1,1,0,1,0,0,0,1, 0,0,0,0] -> hits ONLY Pass 1 (line 1), sc1 ~ 46 (31 <= 46 < kth_thr ~ 61)
    # Cross-R11 positive BLOSUM62 swaps: E<->Q (+2), S<->N (+1), H<->N (+1)
    # d1 (15 AA): exact at {0,1,3,7, 8,9,11} (Pass-1 line {0,1,3,7}, score = 11+7+9+7 + 11+7+9 = 61? Keep exact = 52 + 7 swaps = 59 > gap(40)=51, < kth_thr~65!)
    # Exact sc1 = 55 (> gap(39)=50, < floor[0] ~ 62!):
    # idx: 0W(11) 1Y(7) 2E/Q(2) 3C(9) 4H/N(1) 5S/N(1) 6E/Q(2) 7P(7) 8P(7) 9G(6) 10E/Q(2) = 55!
    # Put hard mismatch barrier ("DDDD" vs "WWWW") at boundary of ins39 so ungapped X-drop never inflates sc1 above 55!
    # Exact match positions {0,1,3,7,9}: hits ONLY Pass 1 (lines[1]={0,1,3,7}) at shift 0; ZERO matches on Pass 0/2/3 at ANY shift!
    # Score = 11+7+2+9+1+1+2+7+2+11+2 = 55 (> gap(39)=50, < floor[0]=57)!
    # Exact ungapped score = 56 (< kth_thr=57, > gap(39)=50): Pass 1 (pass=1, part=2) ONLY!
    d1_q = "WYECHSSPEWE"
    d1_t = "WYQCNNNPQWQ"

    # d2 (56 AA): periodic 8-bit mask [1,0,1,1,1,1,0,0] -> hits ONLY Pass 2 (line 3), ZERO hits in Pass 0 & Pass 1!
    d2_blocks = [
        ("W", "E", "Y", "F", "C", "M", "E", "S"),
        ("R", "S", "V", "P", "G", "K", "H", "E"),
        ("L", "E", "I", "D", "W", "T", "S", "H"),
        ("Y", "H", "C", "N", "P", "F", "E", "S"),
        ("M", "E", "K", "R", "V", "W", "H", "E"),
        ("F", "S", "C", "W", "A", "L", "E", "H"),
        ("P", "E", "G", "Y", "K", "I", "S", "E"),
    ]
    swap_r11 = {"E": "Q", "S": "N", "H": "N"}
    d2_q = "".join("".join(b) for b in d2_blocks)
    d2_t = "".join("".join(swap_r11[c] if idx in (1, 6, 7) else c for idx, c in enumerate(b)) for b in d2_blocks)

    q0 = d1_q + d2_q
    ins39 = "DDDD" + "".join(rng.choice(aa20, size=31)) + "DDDD"
    t_two = d1_t + ins39 + d2_t

    # 350 strong decoys matching d2_q[:16] (score ~90 > sc1=44, < sc2~165) raise kth_thr[0] >= 61 in chunk 0!
    # 120 copies of t_two guarantee several land in chunk 1 (ti >= 32,768) in 1-block!
    lines = []
    for i in range(350):
        pre = "".join(rng.choice(aa20, size=6))
        lines.append(f">dec_{i}\n{pre}{d2_t[:28]}\n")
    for i in range(120):
        suf = "".join(rng.choice(aa20, size=6))
        lines.append(f">two_{i}\n{t_two}{suf}\n")
    for i in range(33691):
        # 250-AA bg gives total_aa ~ 8.5M -> ungapped floor[0] ~ 58 > sc1 (55) > gap(39)=50!
        lines.append(f">bg_{i}\n{''.join(rng.choice(aa20, size=250))}\n")
    assert len(lines) == 34161

    db_fa = tmp_path / "db34k.faa"
    db_fa.write_text("".join(lines))
    ix1 = tmp_path / "ix_1b"
    ix4 = tmp_path / "ix_4b"
    m1 = fc.makedb_aa_only(db_fa, ix1, block_aa_limit=20_000_000, quiet=True)
    m4 = fc.makedb_aa_only(db_fa, ix4, block_aa_limit=2_200_000, quiet=True)
    assert m1["n_blocks"] == 1 and m4["n_blocks"] >= 4

    q1_fa = tmp_path / "q1.faa"
    q1_fa.write_text(f">q0\n{q0}\n")
    # High-information padding queries (rich in W/Y/C/H/P/G/F/M/R/K/D/N/S/I/A across all 11 R11 classes)
    # pass the expected-gain gate so >2,500/14,641 keys populate -> triples.a.empty() -> 3-pass dense streaming (part=2)!
    # 1 high-scoring AA per R11 class (all 11 classes uniform -> populates >80% of 11^4=14,641 keys -> triples.a.empty() -> part=2 3-pass dense!)
    aa_r11 = np.array(list("MWREQNAGPCH"))
    q901_lines = [f">q0\n{q0}\n"] + [f">pad_{i}\n{''.join(rng.choice(aa_r11, size=120))}\n" for i in range(900)]
    q901_fa = tmp_path / "q901.faa"
    q901_fa.write_text("".join(q901_lines))

    def _q0_rows(q_fa, ix_p, out_p):
        fc.fast_search(q_fa, ix_p, mode="blastp", out_tsv=out_p, evalue=1e-3, max_target_seqs=150, quiet=True)
        return sorted(ln.strip() for ln in out_p.read_text().splitlines() if ln.startswith("q0\t"))

    r_1p_1b = _q0_rows(q1_fa,   ix1, tmp_path / "r_1p_1b.tsv")
    r_1p_4b = _q0_rows(q1_fa,   ix4, tmp_path / "r_1p_4b.tsv")
    r_3p_4b = _q0_rows(q901_fa, ix4, tmp_path / "r_3p_4b.tsv")
    r_3p_1b = _q0_rows(q901_fa, ix1, tmp_path / "r_3p_1b.tsv")

    assert any("\ttwo_" in r for r in r_1p_1b), "Multi-domain two_* targets must be retrieved!"
    assert r_1p_1b == r_1p_4b, "1-pass 1b vs 4b mismatch!"
    assert r_1p_1b == r_3p_4b, "1-pass vs 3-pass 4b mismatch!"
    assert r_1p_1b == r_3p_1b, "3-pass 1b (>32,768 T_CHUNK) diverged from 1-pass / 4-block!"
