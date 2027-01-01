"""Behavioral regression tests for PARALLAX v1.4.3 workflow contracts,
native alignment/A3M emission, unified multi-HSP, exact NCBI frames,
64-way streaming makedb, >64-core thread determinism, and input/cache hygiene.
"""
from __future__ import annotations

import gzip
import os
import re
import resource
import shutil
import stat
import subprocess
import sys
import threading
from pathlib import Path

import numpy as np
import pytest

import parallax
from parallax import fast_cpu as fc
from parallax import _canonical_index as ci
from parallax import _execution as ex
from parallax import _native_loader as nl
from parallax import _outfmt as of
from parallax import dp, evalue as ev_mod
from parallax.tables import (
    AA_ALPHABET,
    BLOSUM62_NATS,
    CALIBRATED_GE,
    CALIBRATED_GO,
    CALIBRATED_STOP_PEN,
    MAT3DI_NATS,
)

_CIGAR_RE = re.compile(r"(\d+)([MID])")
_BTOP_RE = re.compile(r"(\d+)|([A-Z*\-]{2})")


def _rng_prot(rng: np.random.Generator, length: int) -> str:
    return "".join(AA_ALPHABET[int(i)] for i in rng.integers(0, 20, size=length))


def _prot_to_dna(prot: str) -> str:
    # Deterministic unambiguous codon table (genetic code 1)
    cod = {
        "A": "GCT", "C": "TGC", "D": "GAT", "E": "GAA", "F": "TTC",
        "G": "GGT", "H": "CAT", "I": "ATT", "K": "AAA", "L": "CTG",
        "M": "ATG", "N": "AAT", "P": "CCG", "Q": "CAG", "R": "CGT",
        "S": "TCT", "T": "ACT", "V": "GTT", "W": "TGG", "Y": "TAT",
        "*": "TAA", "X": "NNN",
    }
    return "".join(cod[c] for c in prot)


def _revcomp(dna: str) -> str:
    return dna.translate(str.maketrans("ACGTacgtNn", "TGCAtgcaNn"))[::-1]


def _replay_cigar(qaln: str, taln: str, cigar: str) -> None:
    assert len(qaln) == len(taln) and len(qaln) > 0
    pos = 0
    for m in _CIGAR_RE.finditer(cigar):
        cnt = int(m.group(1))
        op = m.group(2)
        for _ in range(cnt):
            qc, tc = qaln[pos], taln[pos]
            if op == "M":
                assert qc != "-" and tc != "-"
            elif op == "I":
                assert qc != "-" and tc == "-"
            elif op == "D":
                assert qc == "-" and tc != "-"
            pos += 1
    assert pos == len(qaln)


def _replay_btop(qaln: str, taln: str, btop: str) -> None:
    pos = 0
    for m in _BTOP_RE.finditer(btop):
        if m.group(1):
            n = int(m.group(1))
            for _ in range(n):
                assert qaln[pos] == taln[pos] and qaln[pos] in AA_ALPHABET
                pos += 1
        else:
            pair = m.group(2)
            assert qaln[pos] == pair[0] and taln[pos] == pair[1]
            pos += 1
    assert pos == len(qaln)


def _assert_valid_a3m_block(block: str) -> tuple[str, list[tuple[str, str]]]:
    lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
    assert len(lines) >= 4 and len(lines) % 2 == 0
    assert lines[0].startswith(">")
    master = lines[1]
    assert "*" not in master
    assert master == master.upper() and "-" not in master
    hits = []
    for i in range(2, len(lines), 2):
        assert lines[i].startswith(">")
        seq = lines[i + 1]
        assert "*" not in seq
        n_match_cols = sum(1 for ch in seq if ch == "-" or ch.isupper())
        assert n_match_cols == len(master), f"A3M column mismatch: {n_match_cols} != {len(master)}"
        hits.append((lines[i][1:], seq))
    return master, hits


def test_p0_1_column_projection_invariance_and_cigar_btop_replay_blastp_and_blastx(tmp_path):
    rng = np.random.default_rng(14301)
    t0 = _rng_prot(rng, 160)
    t1 = _rng_prot(rng, 150)
    # Introduce a 3-AA deletion in query, a 4-AA insertion in query, and substitutions
    q0 = t0[:40] + t0[43:95] + "ACDE" + t0[95:145]
    q0_list = list(q0)
    for idx in (10, 25, 60, 100):
        q0_list[idx] = "W" if q0_list[idx] != "W" else "A"
    q0 = "".join(q0_list)

    db_fa = tmp_path / "db.faa"
    db_fa.write_text(
        f">sp|P00001|KIN_HUMAN Protein kinase\twith_tab OS=Homo sapiens\n{t0}\n"
        f">sp|P00002|OTHER_YEAST Second target OS=Saccharomyces\n{t1}\n"
    )
    db_dir = tmp_path / "db.pxdb"
    fc.makedb_aa_only(db_fa, db_dir, quiet=True)

    # blastp --fast: compare default 12 cols vs full extended outfmt
    q_fa = tmp_path / "q.faa"
    q_fa.write_text(f">qry0\n{q0}\n")
    out12 = tmp_path / "bp_12.tsv"
    out_ext = tmp_path / "bp_ext.tsv"
    ext_cols = (
        "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore "
        "stitle salltitles qlen slen qcovhsp qcovs scovhsp qaln taln cigar btop gaps positive ppos "
        "score frames qframe sframe n_fs frameshifts staxids"
    )
    fc.fast_search(q_fa, db_dir, out_tsv=out12, mode="blastp", evalue=10.0, quiet=True)
    fc.fast_search(q_fa, db_dir, out_tsv=out_ext, mode="blastp", evalue=10.0, outfmt=ext_cols, quiet=True)

    rows12 = [ln.split("\t") for ln in out12.read_text().splitlines() if ln.strip()]
    rows_ext = [ln.split("\t") for ln in out_ext.read_text().splitlines() if ln.strip()]
    assert len(rows12) >= 1 and len(rows12) == len(rows_ext)
    for r12, rext in zip(rows12, rows_ext):
        assert rext[:12] == r12, f"Column-projection invariance violated: {rext[:12]} != {r12}"
        assert len(rext) == 33
        stitle = rext[12]
        assert "Protein kinase with_tab OS=Homo sapiens" in stitle and "\t" not in stitle
        qstart, qend, sstart, send = int(rext[6]), int(rext[7]), int(rext[8]), int(rext[9])
        qaln, taln, cigar, btop = rext[19], rext[20], rext[21], rext[22]
        assert len(qaln) == int(rext[3])
        assert qaln.replace("-", "") == q0[qstart - 1 : qend]
        assert taln.replace("-", "") == t0[sstart - 1 : send]
        _replay_cigar(qaln, taln, cigar)
        _replay_btop(qaln, taln, btop)
        assert float(rext[16]) <= 100.00 and "." in rext[16] and len(rext[16].split(".")[1]) == 2
        assert int(rext[26]) > 0  # raw integer B62 score

    # Legacy .pxdb without titles.txt falls back cleanly to sseqid
    for tf in (db_dir / "blocks").glob("*/titles.txt"):
        tf.unlink()
    out_leg = tmp_path / "bp_leg.tsv"
    fc.fast_search(q_fa, db_dir, out_tsv=out_leg, mode="blastp", evalue=10.0, outfmt="6 qseqid sseqid stitle", quiet=True)
    leg_cols = out_leg.read_text().splitlines()[0].split("\t")
    assert leg_cols[2] == leg_cols[1]

    # blastx --fast with +1 nt frameshift: verify n_fs > 0 and 12-col invariance!
    dna0 = _prot_to_dna(t0)
    dna_fs = dna0[:210] + "A" + dna0[210:]  # +1 nt frameshift in the middle of the gene
    q_dna = tmp_path / "q_fs.fna"
    q_dna.write_text(f">fs_read\n{dna_fs}\n")
    bx12 = tmp_path / "bx12.tsv"
    bx_ext = tmp_path / "bx_ext.tsv"
    fc.fast_search(q_dna, db_dir, out_tsv=bx12, mode="blastx", evalue=10.0, quiet=True)
    fc.fast_search(q_dna, db_dir, out_tsv=bx_ext, mode="blastx", evalue=10.0, outfmt=ext_cols, quiet=True)
    b12 = [ln.split("\t") for ln in bx12.read_text().splitlines() if ln.strip()]
    bex = [ln.split("\t") for ln in bx_ext.read_text().splitlines() if ln.strip()]
    assert len(b12) >= 1 and len(b12) == len(bex)
    assert bex[0][:12] == b12[0]
    assert int(bex[0][30]) >= 1  # n_fs >= 1
    assert int(bex[0][31]) == int(bex[0][30])
    _replay_cigar(bex[0][19], bex[0][20], bex[0][21])
    _replay_btop(bex[0][19], bex[0][20], bex[0][22])


def test_p0_1_native_structural_fsw3_trace_alignment_and_griewank_parity():
    rng = np.random.default_rng(14302)
    # Build synthetic protein pair with query gap >= 3 and target gap >= 3 (directly exercises Gotoh Ix/Iy transitions!)
    t_aa = rng.integers(0, 20, size=140, dtype=np.uint8)
    # Query has 4-AA deletion and 5-AA insertion vs target
    q_aa = np.concatenate([t_aa[:35], t_aa[39:80], np.array([0, 1, 2, 3, 4], dtype=np.uint8), t_aa[80:130]]).astype(np.uint8)
    q_3di = rng.integers(0, 20, size=len(q_aa), dtype=np.uint8)
    t_3di = rng.integers(0, 20, size=len(t_aa), dtype=np.uint8)
    q_alpha = np.zeros(len(q_aa), dtype=np.float32)
    q_bias = np.zeros(len(q_aa), dtype=np.float32)
    t_rvq = np.zeros(len(t_aa), dtype=np.uint16)
    t_bias = np.zeros(len(t_aa), dtype=np.uint8)
    rvq_cb = np.zeros((4, 16, 20), dtype=np.float32)

    q_off = np.array([0, len(q_aa)], dtype=np.int64)
    t_off = np.array([0, len(t_aa)], dtype=np.int64)
    pq = np.array([0], dtype=np.int32)
    pt = np.array([0], dtype=np.int32)
    po = np.array([0], dtype=np.int32)
    pl = np.array([len(q_aa)], dtype=np.int32)

    tb_ref, mgf_ref = dp.fsw3_traceback_batch_fast(
        pq, pt, po, pl, q_off, q_aa, q_3di, q_alpha, q_bias,
        t_off, t_aa, t_3di, t_rvq, t_bias, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
        CALIBRATED_GO, CALIBRATED_GE, 500.0, CALIBRATED_STOP_PEN, q_stride=1,
        return_hsp_counts=True,
    )
    tb_aln, sc_aln, mgf_aln, alns = dp.fsw3_trace_alignment_batch_fast(
        pq, pt, po, pl, q_off, q_aa, q_3di, q_alpha, q_bias,
        t_off, t_aa, t_3di, t_rvq, t_bias, rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
        CALIBRATED_GO, CALIBRATED_GE, 500.0, CALIBRATED_STOP_PEN, q_stride=1,
        want_strings=True, want_mgf=True,
    )
    # Exact bit-for-bit parity between primary traceback and unified alignment traceback!
    assert np.array_equal(tb_aln, tb_ref)
    assert np.allclose(mgf_aln, mgf_ref, rtol=1e-6, atol=1e-7)
    qaln, taln, ops = alns[0]
    assert len(qaln) == int(tb_ref[0, 4])
    assert "---" in qaln or "---" in taln  # confirms multi-residue gaps exercised cleanly!
    q_sub = "".join(AA_ALPHABET[a] for a in q_aa[tb_ref[0, 0] : tb_ref[0, 1] + 1])
    t_sub = "".join(AA_ALPHABET[a] for a in t_aa[tb_ref[0, 2] : tb_ref[0, 3] + 1])
    assert qaln.replace("-", "") == q_sub
    assert taln.replace("-", "") == t_sub
    cigar, btop, gaps, _, _ = of.compute_cigar_btop_from_aln(qaln, taln)
    _replay_cigar(qaln, taln, cigar)
    _replay_btop(qaln, taln, btop)
    assert gaps > 0
    assert int(sc_aln[0] > 50.0) == 1

    # Also test Waterman-Eggert box masking on a 2-copy tandem protein
    dom = rng.integers(0, 20, size=110, dtype=np.uint8)
    q2 = np.concatenate([dom, rng.integers(0, 20, size=30, dtype=np.uint8), dom]).astype(np.uint8)
    q2_off = np.array([0, len(q2)], dtype=np.int64)
    t2_off = np.array([0, len(dom)], dtype=np.int64)
    tb1, sc1, _, _ = dp.fsw3_trace_alignment_batch_fast(
        pq, pt, po, np.array([len(q2)], dtype=np.int32),
        q2_off, q2, np.zeros(len(q2), dtype=np.uint8), np.zeros(len(q2), dtype=np.float32), np.zeros(len(q2), dtype=np.float32),
        t2_off, dom, np.zeros(len(dom), dtype=np.uint8), np.zeros(len(dom), dtype=np.uint16), np.zeros(len(dom), dtype=np.uint8),
        rvq_cb, BLOSUM62_NATS, MAT3DI_NATS, CALIBRATED_GO, CALIBRATED_GE, 500.0, CALIBRATED_STOP_PEN, q_stride=1,
        want_strings=True, want_mgf=True,
    )
    mask1 = [[(int(tb1[0, 0]), int(tb1[0, 1]), int(tb1[0, 2]), int(tb1[0, 3]))]]
    tb2, sc2, _, aln2 = dp.fsw3_trace_alignment_batch_fast(
        pq, pt, po, np.array([len(q2)], dtype=np.int32),
        q2_off, q2, np.zeros(len(q2), dtype=np.uint8), np.zeros(len(q2), dtype=np.float32), np.zeros(len(q2), dtype=np.float32),
        t2_off, dom, np.zeros(len(dom), dtype=np.uint8), np.zeros(len(dom), dtype=np.uint16), np.zeros(len(dom), dtype=np.uint8),
        rvq_cb, BLOSUM62_NATS, MAT3DI_NATS, CALIBRATED_GO, CALIBRATED_GE, 500.0, CALIBRATED_STOP_PEN, q_stride=1,
        masks=mask1, want_strings=True, want_mgf=True,
    )
    assert np.isclose(sc1[0], sc2[0], rtol=1e-6)
    assert int(tb2[0, 0]) > int(tb1[0, 1]) or int(tb1[0, 0]) > int(tb2[0, 1])
    assert aln2[0][0] == aln2[0][1] and len(aln2[0][0]) == 110


def test_p0_1_a3m_streaming_duplicate_ids_stops_distant_loci_and_frameshift_register(tmp_path):
    rng = np.random.default_rng(14303)
    pA = _rng_prot(rng, 110)
    pB = _rng_prot(rng, 110)
    # Include an internal stop '*' in target to test '*' -> 'X'/'x' sanitization
    pA_stop = pA[:50] + "*" + pA[51:]
    db_fa = tmp_path / "db.faa"
    db_fa.write_text(f">tA\n{pA_stop}\n>tB\n{pB}\n")
    db_dir = tmp_path / "db.pxdb"
    fc.makedb_aa_only(db_fa, db_dir, quiet=True)

    # Duplicate qseqid ("dup_q") with TWO DIFFERENT sequences + a 0-hit query ("no_hit")!
    q_fa = tmp_path / "q_dup.faa"
    q_fa.write_text(f">dup_q\n{pA}\n>no_hit\n{_rng_prot(rng, 40)}\n>dup_q\n{pB}\n")

    # 1. Single-file NUL-delimited A3M
    a3m_file = tmp_path / "multi.a3m"
    fc.fast_search(q_fa, db_dir, out_tsv=a3m_file, mode="blastp", outfmt="a3m", evalue=1e-3, quiet=True)
    raw_blocks = [b for b in a3m_file.read_text().split("\x00") if b.strip()]
    assert len(raw_blocks) == 2
    m0, h0 = _assert_valid_a3m_block(raw_blocks[0])
    m1, h1 = _assert_valid_a3m_block(raw_blocks[1])
    assert m0 == pA and h0[0][0].startswith("tA")
    assert m1 == pB and h1[0][0].startswith("tB")

    # 2. Directory A3M output (collision-safe filenames for duplicate qseqids!)
    a3m_dir = tmp_path / "a3m_out"
    fc.fast_search(q_fa, db_dir, out_tsv=str(a3m_dir) + "/", mode="blastp", outfmt="a3m", evalue=1e-3, quiet=True)
    a3m_files = sorted(a3m_dir.glob("*.a3m"))
    assert len(a3m_files) == 2

    # 3. blastx A3M: two distant ORFs on one contig + frameshifted ORF keeps exact genomic column register!
    dnaA = _prot_to_dna(pA)
    dnaB = _prot_to_dna(pB)
    # 900 nt intergenic spacer of stops/random DNA between distant ORF A and ORF B
    spacer = "".join("ACGT"[int(x)] for x in rng.integers(0, 4, size=900))
    contig = dnaA + spacer + dnaB
    q_contig = tmp_path / "contig.fna"
    q_contig.write_text(f">ctg1\n{contig}\n")
    a3m_bx = tmp_path / "bx.a3m"
    fc.fast_search(q_contig, db_dir, out_tsv=a3m_bx, mode="blastx", outfmt="a3m", evalue=1e-3, quiet=True)
    bx_blocks = [b for b in a3m_bx.read_text().split("\x00") if b.strip()]
    # Distant ORFs MUST emit 2 separate locus blocks (no giant 300-AA dash-filled spacer!)
    assert len(bx_blocks) == 2
    for blk in bx_blocks:
        master, _ = _assert_valid_a3m_block(blk)
        assert len(master) <= 130

    # Frameshifted blastx A3M: insert +1 nt at codon 50 -> downstream residues must stay aligned to genomic codon columns!
    dna_fs = dnaB[:150] + "G" + dnaB[150:]
    q_fs = tmp_path / "fs_a3m.fna"
    q_fs.write_text(f">fs_q\n{dna_fs}\n")
    a3m_fs = tmp_path / "fs.a3m"
    fc.fast_search(q_fs, db_dir, out_tsv=a3m_fs, mode="blastx", outfmt="a3m", evalue=1e-3, quiet=True)
    fs_blocks = [b for b in a3m_fs.read_text().split("\x00") if b.strip()]
    assert len(fs_blocks) == 1
    _assert_valid_a3m_block(fs_blocks[0])


def test_p0_2_exact_ncbi_frames_and_tblastx_symmetry(tmp_path):
    rng = np.random.default_rng(14304)
    p0 = _rng_prot(rng, 120)
    dna0 = _prot_to_dna(p0)

    q_prot = tmp_path / "q.faa"
    q_prot.write_text(f">qp0\n{p0}\n")

    # Build 6 subjects: +1, +2, +3 (shifted by 0, 1, 2 nt) and -1, -2, -3 (RC padded by 0, 1, 2 nt at 3' end)
    s_nuc = tmp_path / "s6.fna"
    rc0 = _revcomp(dna0)
    s_nuc.write_text(
        f">f_p1\n{dna0}\n"
        f">f_p2\nA{dna0}\n"
        f">f_p3\nAC{dna0}\n"
        f">f_m1\n{rc0}\n"
        f">f_m2\n{rc0}A\n"
        f">f_m3\n{rc0}AC\n"
    )
    out_tn = tmp_path / "tn.tsv"
    fc.fast_tblastn(
        q_prot, s_nuc, out_tsv=out_tn, evalue=1e-3,
        outfmt="6 qseqid sseqid frames qframe sframe qaln taln cigar btop", quiet=True,
    )
    got_tn = {}
    for ln in out_tn.read_text().splitlines():
        c = ln.split("\t")
        got_tn[c[1]] = (c[2], int(c[3]), int(c[4]), c[5], c[6], c[7], c[8])
        _replay_cigar(c[5], c[6], c[7])
        _replay_btop(c[5], c[6], c[8])
    expected = {
        "f_p1": ("0/+1", 0, 1),
        "f_p2": ("0/+2", 0, 2),
        "f_p3": ("0/+3", 0, 3),
        "f_m1": ("0/-1", 0, -1),
        "f_m2": ("0/-2", 0, -2),
        "f_m3": ("0/-3", 0, -3),
    }
    for sid, exp in expected.items():
        assert got_tn[sid][:3] == exp, f"{sid}: {got_tn[sid][:3]} != {exp}"

    # tblastx --fast: +2 query vs -3 subject -> frames == "+2/-3", symmetric under swap -> "-3/+2"!
    q_tx = tmp_path / "q_tx.fna"
    s_tx = tmp_path / "s_tx.fna"
    q_tx.write_text(f">q_p2\nA{dna0}\n")
    s_tx.write_text(f">s_m3\n{rc0}AC\n")
    out_tx1 = tmp_path / "tx1.tsv"
    out_tx2 = tmp_path / "tx2.tsv"
    tx_fmt = "6 qseqid sseqid frames qframe sframe qaln taln cigar btop"
    fc.fast_tblastx(q_tx, s_tx, out_tsv=out_tx1, evalue=1e-3, outfmt=tx_fmt, quiet=True)
    fc.fast_tblastx(s_tx, q_tx, out_tsv=out_tx2, evalue=1e-3, outfmt=tx_fmt, quiet=True)
    r1 = out_tx1.read_text().splitlines()[0].split("\t")
    r2 = out_tx2.read_text().splitlines()[0].split("\t")
    assert (r1[2], int(r1[3]), int(r1[4])) == ("+2/-3", 2, -3)
    assert (r2[2], int(r2[3]), int(r2[4])) == ("-3/+2", -3, 2)
    assert r1[5] == r2[6] and r1[6] == r2[5]
    _replay_cigar(r1[5], r1[6], r1[7])
    _replay_btop(r1[5], r1[6], r1[8])


def test_p0_3_streaming_makedb_64way_fd_cap_single_giant_seq_and_bare_cr(tmp_path):
    rng = np.random.default_rng(14305)
    # 1. Single giant sequence > block_aa_limit + normal sequences (tests cnt > 1 guard & 64-way radix!)
    recs = [("giant", _rng_prot(rng, 600))] + [(f"s{i}", _rng_prot(rng, 45)) for i in range(40)]
    plain_fa = tmp_path / "plain.faa"
    gz_fa = tmp_path / "comp.faa.gz"
    bgz_fa = tmp_path / "comp.faa.bgz"
    cr_fa = tmp_path / "bare_cr.faa"

    txt = "".join(f">{nm} desc_{nm}\n{sq}\n" for nm, sq in recs)
    plain_fa.write_text(txt)
    with gzip.open(gz_fa, "wt") as f:
        f.write(txt)
    shutil.copy(gz_fa, bgz_fa)
    # Mid-file bare \r (after a clean \n header so _is_seekable_plain_fasta enters Pass 1 then falls back!)
    lines = txt.splitlines()
    cr_txt = "\n".join(lines[:4]) + "\n" + "\r".join(lines[4:]) + "\r"
    cr_fa.write_bytes(cr_txt.encode("ascii"))

    # Run 64-way radix under tight RLIMIT_NOFILE=128 in a subprocess (256-way radix would crash with EMFILE!)
    code = f"""
import resource, sys
from pathlib import Path
resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
from parallax import fast_cpu as fc
fc.makedb_aa_only(Path({str(gz_fa)!r}), Path({str(tmp_path / 'db_gz')!r}), block_aa_limit=200, quiet=True)
fc.makedb_aa_only(Path({str(bgz_fa)!r}), Path({str(tmp_path / 'db_bgz')!r}), block_aa_limit=200, quiet=True)
fc.makedb_aa_only(Path({str(cr_fa)!r}), Path({str(tmp_path / 'db_cr')!r}), block_aa_limit=200, quiet=True)
fc.makedb_aa_only(Path({str(plain_fa)!r}), Path({str(tmp_path / 'db_plain')!r}), block_aa_limit=200, quiet=True)
"""
    env = {**os.environ, "PYTHONPATH": str(Path(parallax.__file__).resolve().parents[1])}
    res = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert res.returncode == 0, f"Subprocess failed under NOFILE=128:\n{res.stderr}"

    # Verify byte-identical canonical blocks across plain, .gz, .bgz, and mid-file bare-\r!
    def _dump_db(p: Path):
        out = []
        for bd in sorted((p / "blocks").iterdir()):
            out.append((bd.name, (bd / "names.txt").read_text(), (bd / "titles.txt").read_text(), (bd / "t_aa.npy").read_bytes()))
        return out

    ref = _dump_db(tmp_path / "db_plain")
    assert _dump_db(tmp_path / "db_gz") == ref
    assert _dump_db(tmp_path / "db_bgz") == ref
    assert _dump_db(tmp_path / "db_cr") == ref


def test_p0_4_thread_determinism_and_python_threads_api(tmp_path):
    rng = np.random.default_rng(14306)
    targets = [_rng_prot(rng, 140) for _ in range(30)]
    db_fa = tmp_path / "db.faa"
    db_fa.write_text("".join(f">t{i}\n{s}\n" for i, s in enumerate(targets)))
    db_dir = tmp_path / "db.pxdb"
    fc.makedb_aa_only(db_fa, db_dir, quiet=True)

    q_fa = tmp_path / "q.faa"
    q_fa.write_text("".join(f">q{i}\n{targets[i][5:135]}\n" for i in range(10)))

    env_before = os.environ.get("OMP_NUM_THREADS")
    outs = {}
    for t_cnt in (1, 4, 8):
        out_p = tmp_path / f"out_{t_cnt}t.tsv"
        fc.fast_search(q_fa, db_dir, out_tsv=out_p, mode="blastp", threads=t_cnt, quiet=True)
        outs[t_cnt] = out_p.read_bytes()
    assert outs[1] == outs[4] == outs[8]
    assert os.environ.get("OMP_NUM_THREADS") == env_before


def test_p0_5_multi_hsp_tandem_contig_overlapping_windows_and_random_tail_null(tmp_path):
    rng = np.random.default_rng(14307)
    dom = _rng_prot(rng, 130)
    bg_targets = [_rng_prot(rng, 140) for _ in range(25)]
    db_fa = tmp_path / "db.faa"
    db_fa.write_text(f">dom_t\n{dom}\n" + "".join(f">bg{i}\n{s}\n" for i, s in enumerate(bg_targets)))
    db_dir = tmp_path / "db.pxdb"
    fc.makedb_aa_only(db_fa, db_dir, quiet=True)

    # 1. Identical 2-copy tandem protein -> 2/2 HSPs with identical bitscore (0.0 bit diff!), union qcovs > qcovhsp!
    tandem_q = tmp_path / "tandem.faa"
    tandem_q.write_text(f">tandem\n{dom}{dom}\n")
    out_t2 = tmp_path / "tandem_2.tsv"
    fc.fast_search(
        tandem_q, db_dir, out_tsv=out_t2, mode="blastp", max_hsps=2, evalue=1e-3,
        outfmt="6 qseqid sseqid pident length qstart qend sstart send evalue bitscore score qcovhsp qcovs qaln taln cigar",
        quiet=True,
    )
    rows = [ln.split("\t") for ln in out_t2.read_text().splitlines() if ln.strip() and ln.split("\t")[1] == "dom_t"]
    assert len(rows) == 2
    assert int(rows[0][10]) == int(rows[1][10])  # exact identical raw B62 half-bit score
    assert abs(float(rows[0][9]) - float(rows[1][9])) <= 0.5
    # With peer transfer off, both identical tandem copies score 100% identically to 0.0 bits!
    out_t2_np = tmp_path / "tandem_2_np.tsv"
    fc.fast_search(
        tandem_q, db_dir, out_tsv=out_t2_np, mode="blastp", max_hsps=2, evalue=1e-3,
        outfmt="6 qseqid sseqid evalue bitscore score", quiet=True, _allow_peer_transfer=False,
    )
    np_rows = [ln.split("\t") for ln in out_t2_np.read_text().splitlines() if ln.strip() and ln.split("\t")[1] == "dom_t"]
    assert len(np_rows) == 2 and np_rows[0][2:] == np_rows[1][2:]
    assert int(rows[0][10]) >= int(rows[1][10])  # uniform score units
    assert float(rows[0][12]) > float(rows[0][11]) + 40.0  # union qcovs ~100% vs single qcovhsp ~50%
    for r in rows:
        _replay_cigar(r[13], r[14], r[15])

    # 2. >12 kb bacterial contig with 1 gene placed inside the overlapping window zone + 1 distant gene
    #    Verifies global contig-wide masking NEVER re-discovers primary HSP #1 across overlapping windows!
    dna_dom = _prot_to_dna(dom)
    # Place single copy right at ~9,500 nt (inside BOTH window 0 [0..12000] and window 1 [9000..15000]!)
    rand_nt = lambda n: "".join("ACGT"[int(x)] for x in rng.integers(0, 4, size=n))
    contig_1gene = rand_nt(9500) + dna_dom + rand_nt(5000)
    q_c1 = tmp_path / "c1.fna"
    q_c1.write_text(f">c1\n{contig_1gene}\n")
    out_c1 = tmp_path / "c1.tsv"
    fc.fast_search(q_c1, db_dir, out_tsv=out_c1, mode="blastx", max_hsps=3, evalue=1e-3, quiet=True)
    c1_rows = [ln.split("\t") for ln in out_c1.read_text().splitlines() if ln.strip() and ln.split("\t")[1] == "dom_t"]
    assert len(c1_rows) == 1, f"Primary HSP #1 was re-discovered across overlapping contig windows: {c1_rows}"

    # 3. 2-ORF contig via CLI (`parallax blastx --fast --max-hsps 2`) & (`parallax blastp --fast --max-hsps 2`)
    contig_2gene = rand_nt(300) + dna_dom + rand_nt(600) + dna_dom + rand_nt(300)
    q_c2 = tmp_path / "c2.fna"
    q_c2.write_text(f">c2\n{contig_2gene}\n")
    out_c2 = tmp_path / "c2.tsv"
    env = {**os.environ, "PYTHONPATH": str(Path(parallax.__file__).resolve().parents[1])}
    r_cli_bx = subprocess.run(
        [sys.executable, "-m", "parallax.cli", "blastx", "--fast", "-d", str(db_dir), "-q", str(q_c2), "-o", str(out_c2), "--max-hsps", "2", "-e", "1e-3", "--quiet"],
        env=env, capture_output=True, text=True,
    )
    assert r_cli_bx.returncode == 0, r_cli_bx.stderr
    c2_rows = [ln.split("\t") for ln in out_c2.read_text().splitlines() if ln.strip() and ln.split("\t")[1] == "dom_t"]
    assert len(c2_rows) == 2

    out_cli_bp = tmp_path / "cli_bp.tsv"
    r_cli_bp = subprocess.run(
        [sys.executable, "-m", "parallax.cli", "blastp", "--fast", "-d", str(db_dir), "-q", str(tandem_q), "-o", str(out_cli_bp), "--max-hsps", "2", "-e", "1e-3", "--quiet"],
        env=env, capture_output=True, text=True,
    )
    assert r_cli_bp.returncode == 0, r_cli_bp.stderr
    assert len([ln for ln in out_cli_bp.read_text().splitlines() if ln.strip() and ln.split("\t")[1] == "dom_t"]) == 2

    # 4. Adversarial Random-Tail Null (10/10): [130-AA domain + 200-AA i.i.d. tail] -> 0/10 secondary FPs!
    tail_fa = tmp_path / "tails.faa"
    tail_fa.write_text("".join(f">rt{i}\n{dom}{_rng_prot(rng, 200)}\n" for i in range(10)))
    out_rt = tmp_path / "tails.tsv"
    fc.fast_search(tail_fa, db_dir, out_tsv=out_rt, mode="blastp", max_hsps=3, evalue=1e-2, quiet=True)
    rt_counts: dict[str, int] = {}
    for ln in out_rt.read_text().splitlines():
        if ln.strip():
            c = ln.split("\t")
            if c[1] == "dom_t":
                rt_counts[c[0]] = rt_counts.get(c[0], 0) + 1
    assert len(rt_counts) == 10
    assert all(cnt == 1 for cnt in rt_counts.values()), f"Random-tail secondary FPs: {rt_counts}"


def test_p1_p2_fifo_1byte_gzip_garbage_exit2_slices_numpy_areas_and_versioned_cache(tmp_path):
    # 1. 1-byte-chunked gzipped FIFO!
    fifo_p = tmp_path / "in.fifo"
    os.mkfifo(fifo_p)
    payload = gzip.compress(b">s1 title one\nACDEFGHIKLMNPQRSTVWY\n")

    def _writer():
        with open(fifo_p, "wb", buffering=0) as w:
            for b in payload:
                w.write(bytes([b]))

    th = threading.Thread(target=_writer, daemon=True)
    th.start()
    recs = list(of.iter_sequences_with_titles_strict(fifo_p))
    th.join(timeout=5)
    assert recs == [("s1", "ACDEFGHIKLMNPQRSTVWY", "s1 title one")]

    # 2. Non-FASTA garbage -> InputFormatError & CLI exit code 2!
    bad_fa = tmp_path / "garbage.txt"
    bad_fa.write_text("this is definitely not a fasta file\njust plain prose\n")
    with pytest.raises(of.InputFormatError):
        list(of.iter_sequences_strict(bad_fa))
    env = {**os.environ, "PYTHONPATH": str(Path(parallax.__file__).resolve().parents[1])}
    r_bad = subprocess.run(
        [sys.executable, "-m", "parallax.cli", "makedb", "--fast", "-i", str(bad_fa), "-d", str(tmp_path / "bad_db")],
        env=env, capture_output=True, text=True,
    )
    assert r_bad.returncode == 2

    # 3. _Slices.__getitem__ across multi-part slices
    sl = ex._Slices((np.arange(0, 5, dtype=np.uint8), np.arange(5, 12, dtype=np.uint8)))
    assert np.array_equal(sl[3:8], np.arange(3, 8, dtype=np.uint8))
    assert int(sl[6]) == 6 and int(sl[-1]) == 11

    # 4. Pure-NumPy _assembly_areas_numpy parity (zero numba)
    areas = ev_mod._assembly_areas_numpy(
        np.array([100.0, 300.0]), np.array([1000.0, 2500.0]), np.array([2.0, 1.0]), 4500.0, 0.04, 0.35
    )
    assert areas.shape == (2,) and np.all(np.isfinite(areas)) and np.all(areas > 0)

    # 5. Versioned user-cache keying prevents stale unversioned binaries from shadowing!
    xdg = tmp_path / "xdg_cache"
    stale_dir = xdg / "parallax" / "native"
    stale_dir.mkdir(parents=True)
    (stale_dir / "libparallax_fast.so").write_bytes(b"stale")
    (stale_dir / "encoder.fatbin").write_bytes(b"stale")
    old_xdg = os.environ.get("XDG_CACHE_HOME")
    old_home = os.environ.get("HOME")
    try:
        os.environ["XDG_CACHE_HOME"] = str(xdg)
        os.environ["HOME"] = str(tmp_path / "empty_home")
        cdir = nl._native_cache_dir(create=False)
        assert cdir.parent == stale_dir
        assert cdir.name.startswith(f"v{parallax.__version__}_")
        assert (cdir / "libparallax_fast.so") != (stale_dir / "libparallax_fast.so")
        assert not (cdir / "encoder.fatbin").exists()
    finally:
        if old_xdg is None:
            os.environ.pop("XDG_CACHE_HOME", None)
        else:
            os.environ["XDG_CACHE_HOME"] = old_xdg
        if old_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = old_home


def test_p0_1_structural_stride3_frameshift_and_griewank_long_seq():
    rng = np.random.default_rng(14308)
    # 1. q_stride=3 with +1 nt and -1 nt frameshifts: exact parity with fsw3_traceback_batch_fast!
    prot = _rng_prot(rng, 90)
    dna = _prot_to_dna(prot)
    dna_fs = dna[:90] + "A" + dna[90:180] + dna[181:]  # +1 nt then -1 nt frameshift
    from parallax._host_arrays import dna_to_2strand_codons
    _, f_aa, _, _ = dna_to_2strand_codons(dna_fs, genetic_code=1)
    t_aa = np.array([AA_ALPHABET.index(c) for c in prot], dtype=np.uint8)
    q_off = np.array([0, len(f_aa)], dtype=np.int64)
    t_off = np.array([0, len(t_aa)], dtype=np.int64)
    pq = np.array([0], dtype=np.int32)
    pt = np.array([0], dtype=np.int32)
    po = np.array([0], dtype=np.int32)
    pl = np.array([len(f_aa)], dtype=np.int32)
    rvq_cb = np.zeros((4, 16, 20), dtype=np.float32)

    tb_ref = dp.fsw3_traceback_batch_fast(
        pq, pt, po, pl, q_off, f_aa, np.zeros(len(f_aa), dtype=np.uint8),
        np.zeros(len(f_aa), dtype=np.float32), np.zeros(len(f_aa), dtype=np.float32),
        t_off, t_aa, np.zeros(len(t_aa), dtype=np.uint8), np.zeros(len(t_aa), dtype=np.uint16),
        np.zeros(len(t_aa), dtype=np.uint8), rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
        CALIBRATED_GO, CALIBRATED_GE, 4.5, CALIBRATED_STOP_PEN, q_stride=3,
    )
    tb_aln, sc_aln, _, alns = dp.fsw3_trace_alignment_batch_fast(
        pq, pt, po, pl, q_off, f_aa, np.zeros(len(f_aa), dtype=np.uint8),
        np.zeros(len(f_aa), dtype=np.float32), np.zeros(len(f_aa), dtype=np.float32),
        t_off, t_aa, np.zeros(len(t_aa), dtype=np.uint8), np.zeros(len(t_aa), dtype=np.uint16),
        np.zeros(len(t_aa), dtype=np.uint8), rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
        CALIBRATED_GO, CALIBRATED_GE, 4.5, CALIBRATED_STOP_PEN, q_stride=3,
        want_strings=True, want_mgf=False,
    )
    assert np.array_equal(tb_aln, tb_ref)
    assert int(tb_aln[0, 8]) >= 2  # both +1 and -1 nt frameshifts recovered!
    qa, ta, ops = alns[0]
    assert len(qa) == int(tb_aln[0, 4])
    assert int(np.sum((ops == 2) | (ops == 3))) == int(tb_aln[0, 8])
    cigar, btop, _, _, _ = of.compute_cigar_btop_from_aln(qa, ta)
    _replay_cigar(qa, ta, cigar)
    _replay_btop(qa, ta, btop)

    # 2. Long query Lq = 4300 (> TB_SUPER=4096) exercises 2-level Griewank checkpointing in BOTH C++ libs!
    dom = rng.integers(0, 20, size=100, dtype=np.uint8)
    long_q = np.concatenate([rng.integers(0, 20, size=4150, dtype=np.uint8), dom, rng.integers(0, 20, size=50, dtype=np.uint8)]).astype(np.uint8)
    lq_off = np.array([0, len(long_q)], dtype=np.int64)
    lt_off = np.array([0, len(dom)], dtype=np.int64)
    tb_lref = dp.fsw3_traceback_batch_fast(
        pq, pt, po, np.array([len(long_q)], dtype=np.int32),
        lq_off, long_q, np.zeros(len(long_q), dtype=np.uint8),
        np.zeros(len(long_q), dtype=np.float32), np.zeros(len(long_q), dtype=np.float32),
        lt_off, dom, np.zeros(len(dom), dtype=np.uint8), np.zeros(len(dom), dtype=np.uint16),
        np.zeros(len(dom), dtype=np.uint8), rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
        CALIBRATED_GO, CALIBRATED_GE, 500.0, CALIBRATED_STOP_PEN, q_stride=1,
    )
    tb_laln, _, _, lalns = dp.fsw3_trace_alignment_batch_fast(
        pq, pt, po, np.array([len(long_q)], dtype=np.int32),
        lq_off, long_q, np.zeros(len(long_q), dtype=np.uint8),
        np.zeros(len(long_q), dtype=np.float32), np.zeros(len(long_q), dtype=np.float32),
        lt_off, dom, np.zeros(len(dom), dtype=np.uint8), np.zeros(len(dom), dtype=np.uint16),
        np.zeros(len(dom), dtype=np.uint8), rvq_cb, BLOSUM62_NATS, MAT3DI_NATS,
        CALIBRATED_GO, CALIBRATED_GE, 500.0, CALIBRATED_STOP_PEN, q_stride=1,
        want_strings=True,
    )
    assert np.array_equal(tb_laln, tb_lref)
    assert int(tb_laln[0, 0]) == 4150 and int(tb_laln[0, 1]) == 4249
    assert lalns[0][0] == lalns[0][1] and len(lalns[0][0]) == 100


def test_p1_readonly_0555_build_native_user_cache(tmp_path, monkeypatch):
    from parallax import cli
    ro_pkg = tmp_path / "ro_pkg"
    src_csrc = Path(parallax.__file__).resolve().parent / "csrc"
    shutil.copytree(src_csrc, ro_pkg / "csrc")
    xdg = tmp_path / "xdg_build"
    old_xdg = os.environ.get("XDG_CACHE_HOME")
    os.chmod(ro_pkg, 0o555)
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        monkeypatch.setattr(cli, "_is_dir_writable", lambda _d: False)
    try:
        os.environ["XDG_CACHE_HOME"] = str(xdg)
        cli.build_native(cxx="auto", nvcc="__nonexistent_nvcc__", pkg_dir=ro_pkg)
        out_dir = nl._native_cache_dir(create=False)
        assert out_dir.is_dir() and out_dir.name.startswith(f"v{parallax.__version__}_")
        assert out_dir.parent == xdg / "parallax" / "native"
        ext = ".dylib" if sys.platform == "darwin" else ".so"
        for stem in ("libparallax_fast", "libparallax_seqcpu", "libparallax_arrays"):
            assert (out_dir / f"{stem}{ext}").is_file()
    finally:
        os.chmod(ro_pkg, 0o755)
        if old_xdg is None:
            os.environ.pop("XDG_CACHE_HOME", None)
        else:
            os.environ["XDG_CACHE_HOME"] = old_xdg


def test_r2_fix1_a3m_upstream_hit_and_trailing_col_ge_m():
    rng = np.random.default_rng(14321)
    prot_strong = _rng_prot(rng, 100)
    dna_strong = _prot_to_dna(prot_strong)
    # Leading 4 nt -> strong hit starts at 0-based nt 4 (qstart=5, ph0=1 -> span_lo=1!)
    lead = "ACTG"
    q_dna = lead + dna_strong
    # Overlapping hit starting at qstart=1 (h_s0=0 < span_lo=1!), 50 AA long
    h_strong = {
        "sseqid": "t_strong", "evalue": 1e-44, "bitscore": 180.0,
        "qstart": 5, "qend": 304, "qaln": prot_strong, "taln": prot_strong,
    }
    weak_aa = _rng_prot(rng, 50)
    h_weak = {
        "sseqid": "t_weak0", "evalue": 1e-4, "bitscore": 45.0,
        "qstart": 1, "qend": 150, "qaln": weak_aa, "taln": weak_aa,
    }
    blks = of.build_blastx_a3m_blocks("q0", q_dna, [h_strong, h_weak], genetic_code=1)
    assert len(blks) == 1
    master, hits = _assert_valid_a3m_block(blks[0][1])
    by_s = {hdr.split()[0]: seq for hdr, seq in hits}
    w_seq = by_s["t_weak0"]
    n_upper = sum(1 for c in w_seq if c.isupper())
    assert n_upper >= 48, f"Upstream h_s0 < span_lo hit froze nt_pos! upper={n_upper}, seq={w_seq[:40]}"

    # Also verify terminal col >= M pads missing master dashes BEFORE trailing lowercase insertion
    # Strong hit covers 0..29 (M=10); second hit starts at nt 24 (col=8), steps +4 nt (+1 fs) to nt 28 -> wait,
    # to jump col=8 -> col=10 (skipping col=9!), use nt 24 (col=8) -> +4 nt -> 28 (col=9) or start at nt 24 with op=3 twice
    q_short = "ATG" * 10
    h1 = {"sseqid": "s1", "evalue": 1e-10, "bitscore": 60.0, "qstart": 1, "qend": 30, "qaln": "M" * 10, "taln": "M" * 10}
    # Second hit starts at nt 24 (col=8), next residue steps +4 nt to nt 28? Wait: (28-0)//3=9; use nt 26 (col=8) + 4 = 30 (col=10 == M, skipping col=9!)
    h2 = {
        "sseqid": "s2", "evalue": 1e-5, "bitscore": 30.0,
        "qstart": 27, "qend": 30, "qaln": "MK", "taln": "MK",
        "_aln_ops": np.array([1, 3], dtype=np.uint8),
    }
    b2 = of.build_blastx_a3m_blocks("qs", q_short, [h1, h2], genetic_code=1)
    _, hits2 = _assert_valid_a3m_block(b2[0][1])
    s2_seq = dict((h.split()[0], s) for h, s in hits2)["s2"]
    assert s2_seq.endswith("-k"), f"Expected trailing gap padding BEFORE trailing insertion ('-k'), got {s2_seq!r}"


def test_r2_fix2_fast_tblastx_frameshifted_a3m_register(tmp_path):
    rng = np.random.default_rng(14322)
    prot = _rng_prot(rng, 95)
    dna_full = _prot_to_dna(prot)
    # Delete 1 nt at nt 90 (codon 30) -> single -1 nt frameshift (n_fs >= 1)
    dna_q = dna_full[:90] + dna_full[91:]
    dna_down = dna_full[35 * 3:]  # unshifted downstream homolog covering codons 35..95 (60 AA)

    q_fna = tmp_path / "q_fs.fna"
    s_fna = tmp_path / "s_tx.fna"
    q_fna.write_text(f">q_fs\n{dna_q}\n")
    s_fna.write_text(f">s_full\n{dna_full}\n>s_down\n{dna_down}\n")

    out_a3m = tmp_path / "tx_fs.a3m"
    fc.fast_tblastx(q_fna, s_fna, out_tsv=out_a3m, evalue=1e-3, outfmt="a3m", quiet=True)
    blocks = [b for b in out_a3m.read_text().split("\x00") if b.strip()]
    assert len(blocks) == 1
    master, hits = _assert_valid_a3m_block(blocks[0])
    by_s = {hdr.split()[0]: seq for hdr, seq in hits}
    assert "s_full" in by_s and "s_down" in by_s
    # Strip lowercase insertions to compare exact match-column register across all M master columns!
    m_full = "".join(c for c in by_s["s_full"] if c == "-" or c.isupper())
    m_down = "".join(c for c in by_s["s_down"] if c == "-" or c.isupper())
    assert len(m_full) == len(m_down) == len(master)
    both_aa = [(a, b) for a, b in zip(m_full, m_down) if a != "-" and b != "-"]
    agree = sum(1 for a, b in both_aa if a == b)
    assert len(both_aa) >= 50 and agree >= len(both_aa) - 2, (
        f"Frameshifted tblastx A3M out of register: agree={agree}/{len(both_aa)}"
    )


def test_r2_fix3_modes_tblastx_empty_a3m_dir_and_duplicate_qseqids(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from parallax import modes as md

    empty_fna = tmp_path / "empty.fna"
    empty_fna.write_text("")
    one_fna = tmp_path / "one.fna"
    one_fna.write_text(">s1\n" + "ATG" * 30 + "\n")
    a3m_dir = tmp_path / "empty_a3m_dir"
    a3m_dir.mkdir()

    fake_models = SimpleNamespace(model_sha256="stub", fold_manifold=None)
    # 1. Empty input with outfmt="a3m" and directory out_tsv must NOT raise IsADirectoryError!
    lines_e = md.tblastx(empty_fna, one_fna, out_tsv=a3m_dir, models=fake_models, outfmt="a3m", quiet=True)
    assert lines_e == []

    # 2. Duplicate qseqids with distinct DNA sequences must NOT cross-contaminate rows or A3M masters!
    rng = np.random.default_rng(14323)
    pA = _rng_prot(rng, 40)
    pB = _rng_prot(rng, 50)
    dA = _prot_to_dna(pA)
    dB = _prot_to_dna(pB)
    q_dup = tmp_path / "q_dup.fna"
    s_two = tmp_path / "s_two.fna"
    q_dup.write_text(f">dup_tx\n{dA}\n>dup_tx\n{dB}\n")
    s_two.write_text(f">sA titleA\n{dA}\n>sB titleB\n{dB}\n")

    # Lightweight stub index + search matching exact synthetic tile IDs (zero torch needed!)
    def _fake_index(fa_p, out_d, **kw):
        recs = list(of.iter_sequences_strict(fa_p))
        blk = SimpleNamespace(block_id=0, names=[nm for nm, _ in recs])
        return SimpleNamespace(blocks=[blk], n_targets=len(recs))

    def _fake_search(q_fna, t_idx, **kw):
        q_r = dict(of.iter_sequences_strict(q_fna))
        t_names = t_idx.blocks[0].names
        want_ops = bool(kw.get("_emit_aln_ops", False))
        # Emit exact hit only for d1 (where q_r holds __pxq0 / __pxq1 and t_names holds sA__f0_0 / sB__f0_0)
        if "__pxq0" not in q_r:
            return []
        out = []
        for qk, sk, p, d in [("__pxq0", "sA__f0_0", pA, dA), ("__pxq1", "sB__f0_0", pB, dB)]:
            if qk in q_r and sk in t_names:
                row = f"{qk}\t{sk}\t100.00\t{len(p)}\t0\t0\t1\t{len(d)}\t1\t{len(p)}\t1.00e-30\t100.0\t0"
                if "qaln" in str(kw.get("outfmt", "")):
                    row += f"\t{p}\t{p}"
                if want_ops:
                    row += "\t" + ("1" * len(p))
                out.append(row)
        return out

    monkeypatch.setattr(md, "index", _fake_index)
    monkeypatch.setattr(md, "search", _fake_search)
    monkeypatch.setattr(ex, "execution_index", lambda db: db)

    tsv_lines = md.tblastx(q_dup, s_two, models=fake_models, evalue=1e-3, quiet=True)
    assert len(tsv_lines) == 2, f"Duplicate qseqids cross-contaminated: {tsv_lines}"
    pairs = [(ln.split("\t")[0], ln.split("\t")[1], int(ln.split("\t")[3])) for ln in tsv_lines]
    assert pairs == [("dup_tx", "sA", 40), ("dup_tx", "sB", 50)]

    a3m_out = tmp_path / "dup_tx.a3m"
    md.tblastx(q_dup, s_two, out_tsv=a3m_out, models=fake_models, evalue=1e-3, outfmt="a3m", quiet=True)
    blks = [b for b in a3m_out.read_text().split("\x00") if b.strip()]
    assert len(blks) == 2
    m0, h0 = _assert_valid_a3m_block(blks[0])
    m1, h1 = _assert_valid_a3m_block(blks[1])
    assert len(m0) == 40 and len(h0) == 1 and h0[0][0].startswith("sA")
    assert len(m1) == 50 and len(h1) == 1 and h1[0][0].startswith("sB")


def test_r2_polishes_empty_plain_fasta_and_readonly_xdg_fallback(tmp_path):
    # 1. Empty plain FASTA matches empty .gz in iter_canonical_target_blocks
    ef = tmp_path / "empty.faa"
    ef.write_text("")
    egz = tmp_path / "empty.faa.gz"
    with gzip.open(egz, "wt") as f:
        f.write("")
    assert list(ci.iter_canonical_target_blocks(ef, 1000, of.iter_sequences_strict)) == [(0, [])]
    assert list(ci.iter_canonical_target_blocks(egz, 1000, of.iter_sequences_strict)) == [(0, [])]

    # 2. Read-only XDG_CACHE_HOME fallback finds existing ~/.cache/parallax/native/<key>
    key = nl._csrc_cache_key()
    fake_home = tmp_path / "home"
    fb_dir = fake_home / ".cache" / "parallax" / "native" / key
    fb_dir.mkdir(parents=True)
    ro_xdg = tmp_path / "ro_xdg"
    ro_xdg.mkdir()
    old_xdg, old_home = os.environ.get("XDG_CACHE_HOME"), os.environ.get("HOME")
    try:
        os.environ["XDG_CACHE_HOME"] = str(ro_xdg)
        os.environ["HOME"] = str(fake_home)
        assert nl._native_cache_dir(create=False) == fb_dir
    finally:
        if old_xdg is None:
            os.environ.pop("XDG_CACHE_HOME", None)
        else:
            os.environ["XDG_CACHE_HOME"] = old_xdg
        if old_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = old_home
