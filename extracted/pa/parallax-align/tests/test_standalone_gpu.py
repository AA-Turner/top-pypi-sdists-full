"""Run end-to-end commands without sharing the test runner's imports."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from parallax import _cuda_runtime as cuda


@pytest.fixture(scope="module")
def checkpoint():
    model = os.getenv("PARALLAX_MODEL_DIR")
    if not model:
        pytest.skip("Set PARALLAX_MODEL_DIR to the installed T5 model")
    if not cuda.enabled(0):
        pytest.skip("Requires the native CUDA image on a supported card")
    from parallax._native_encoder import supports

    if not supports(model):
        pytest.skip("Requires the grouped T5 model")
    return Path(model)


# Watch the entire process, not just the context during the encoder call.
RUN = r"""
import sys
from pathlib import Path
observed=set()

def track(event, args):
    if event=='import':
        observed.add(str(args[0]).partition('.')[0])

sys.addaudithook(track)
from parallax import cli
cli.main(sys.argv[1:])
assert 'parallax._native_encoder' in sys.modules
observed.update(k.partition('.')[0] for k in sys.modules)
assert not observed.intersection({'torch','triton','transformers','cupy','nvidia','numba','llvmlite'})
info=Path('/proc/self/maps')
if info.is_file():
    libs={Path(row.split()[-1]).name for row in info.read_text().splitlines()}
    assert not any(name.startswith(('libtorch','libcublas','libcudnn','libcudart','libnvrtc')) for name in libs)
"""


def invoke(checkpoint, *args):
    import parallax

    env = {**os.environ, "PYTHONPATH": str(Path(parallax.__file__).resolve().parents[1])}
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            RUN,
            *map(str, args),
            "--device",
            "cuda:0",
            "--threads",
            "2",
            "--model-dir",
            str(checkpoint),
        ],
        check=True,
        env=env,
    )


def test_no_framework_at_loader_or_after_either_second_pass(checkpoint, tmp_path, monkeypatch):
    g = np.random.default_rng(191)
    source = tmp_path / "input.faa"
    db = tmp_path / "targets"
    proteins = [
        "".join(g.choice(list("ACDEFGHIKLMNPQRSTVWYX"), n))
        for n in [*range(1, 386), 392, 513, 703, 771, 998, 1201, 1925]
    ]
    proteins.extend([proteins[7], proteins[203], proteins[-1]])
    source.write_text("".join(f">p{i}\n{body}\n" for i, body in enumerate(proteins)))
    dna = tmp_path / "queries.fna"
    dna.write_text(
        "".join(
            ">q%d\n%s\n" % (n, "".join(g.choice(list("ACGT"), n)))
            for n in (31, 64, 147, 222, 388, 599, 1728, 3012)
        )
    )
    build = ("makedb", "-i", source, "-d", db)
    invoke(checkpoint, *build)
    block = db / "blocks" / "b0000"
    before = {
        p.name: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).digest())
        for p in block.iterdir()
        if p.is_file()
    }
    original = np.load(block / "t_offsets.npy")
    assert len(original) == len(proteins) + 1 and original[-1] == sum(map(len, proteins))
    invoke(checkpoint, *build, "--resume")
    assert before == {
        p.name: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).digest())
        for p in block.iterdir()
        if p.is_file()
    }
    for name, query in (("blastp", source), ("blastx", dna)):
        file = tmp_path / (name + ".tsv")
        invoke(checkpoint, name, "-q", query, "-d", db, "-o", file)
        rows = [line.split("\t") for line in file.read_text().splitlines()]
        assert rows and all(len(t) == 12 and np.isfinite(float(t[10])) for t in rows)
        assert len(rows) == len({(a[0], a[1]) for a in rows})
        assert all(float(a[10]) <= 10 for a in rows)
        if name == "blastp":
            names = {f"p{i}" for i in range(len(proteins))}
            assert all(a[0] in names and a[1] in names for a in rows)
            assert any(a[0] == a[1] for a in rows)

    genes = tmp_path / "genes.fna"
    codon = dict(zip("ACDEFGHIKLMNPQRSTVWY",
                     "GCT TGT GAT GAA TTT GGT CAT ATT AAA CTG ATG AAT CCT CAA CGT TCT ACT GTT TGG TAT".split()))
    chosen = [body for body in proteins if 100 <= len(body) <= 1201 and "X" not in body]
    if not chosen:
        chosen = [body.replace("X", "A") for body in proteins if 100 <= len(body) <= 220][:12]
    few = tmp_path / "few.faa"
    few.write_text("".join(f">f{i}\n{body}\n" for i, body in enumerate(chosen)))
    # Contigs of one and two bases have no codon at all.
    genes.write_text(">a\nA\n>b\nAC\n" + "".join(
        f">f{i}\n{''.join(codon[c] for c in body)}\n" for i, body in enumerate(chosen)))
    for name, query in (("tblastn", few), ("tblastx", genes)):
        file = tmp_path / (name + ".tsv")
        invoke(checkpoint, name, "-q", query, "-s", genes, "-o", file, "-e", "1e-3")
        rows = [line.split("\t") for line in file.read_text().splitlines()]
        assert {a[0] for a in rows if a[0] == a[1]} == {f"f{i}" for i in range(len(chosen))}

    # A logical execution block need not coincide with a file boundary.
    # Exercise that distinction in a two-round search at a limit strictly
    # below the internal working limit, including the first-round readers.
    from parallax import _execution, cli

    observed = []
    for capacity in (int(original[-1]), int(original[-1]) // 2):
        with monkeypatch.context() as hold:
            hold.setattr(_execution, "_capacity", lambda kinds, dev: capacity)
            hold.setattr(cli, "_apply_threads", lambda *a, **kw: None)
            out = tmp_path / (str(capacity) + ".tsv")
            cli.main(["blastx", "-q", str(dna), "-d", str(db), "-o", str(out),
                      "-e", "1", "--threads", "2", "--model-dir", str(checkpoint)])
            observed.append(out.read_bytes())
    assert observed[0] and observed[0] == observed[1]


def test_every_encoder_output_survives_repacking(checkpoint):
    from parallax.engine import ParallaxModels
    from parallax.tables import BLOSUM62_NATS

    model = ParallaxModels(checkpoint, device="cuda")
    rng = np.random.default_rng(91)
    inputs = [
        rng.integers(0, 22, n, dtype=np.uint8)
        for n in (
            0,
            1,
            5,
            32,
            64,
            126,
            127,
            128,
            129,
            230,
            383,
            384,
            385,
            513,
            672,
            813,
            1043,
            4095,
        )
    ]
    inputs.extend((np.full(390, 21, np.uint8), inputs[4].copy(), inputs[-1].copy()))

    def encode(rows, singleton):
        tok = {}
        spans = [[(i, 0, len(r))] for i, r in enumerate(rows)]
        out, codes = model.runner.encode_targets(
            rows,
            model.aa_bg,
            model.b62_probs,
            BLOSUM62_NATS,
            model.rvq_cb,
            need_pssm=True,
            need_3di_prof=True,
            sub_spans=spans,
            n_sub_out=len(spans),
            tok_out=tok,
            tok_manifold=model.tok_manifold,
            single_seq_batches=singleton,
        )
        first, second, quality, scores, (pool, sub, valid), profile = out
        return list(
            zip(
                first,
                second,
                quality,
                scores,
                pool,
                sub,
                valid,
                profile,
                codes,
                tok["z_i8"],
                tok["tok_pq4"],
                tok["p3_vq"],
            )
        )

    original = encode(inputs, False)
    restored = encode(inputs[::-1], True)[::-1]
    assert len(original) == len(restored) == len(inputs)
    for a, b in zip(original, restored):
        for left, right in zip(a, b):
            np.testing.assert_array_equal(left, right)
            assert left.tobytes() == right.tobytes()


def test_midpoint_is_the_rounded_residual_not_the_normalized_input(checkpoint):
    from parallax._native_encoder import NativeEncoder, WIDTH
    from parallax._weights import bf16

    runner = NativeEncoder(checkpoint)
    inputs = [np.arange(n, dtype=np.uint8) % 21 for n in (2, 17, 63)]
    watches = []
    sums = []
    updates = 0
    add = runner.op.residual_norm

    def raw(ptr, rows):
        v = np.empty((rows, WIDTH), dtype=np.uint16)
        runner.dev.download(v, ptr)
        runner.dev.sync()
        return v

    def add_and_norm(grid, width, x, product, weights, out, n, eps):
        nonlocal updates
        updates += 1
        if updates == 24:  # two residuals in each of the first 12 layers
            left, right = ((raw(ptr, n).astype(np.uint32) << 16).view(np.float32)
                           for ptr in (x, product))
            sums.append(bf16(left + right))
        add(grid, width, x, product, weights, out, n, eps)

    def read(ptr, rows, count):
        assert updates == 24
        spans = np.empty((count, 2), dtype=np.int32)
        runner.dev.download(spans, runner.spans)
        value = raw(ptr, rows)
        assert rows == sum(len(seq)+2 for seq in inputs)
        np.testing.assert_array_equal(spans, [[0, 4], [4, 19], [23, 65]])
        assert not np.array_equal(value, raw(runner.v, rows))
        watches.append(value)

    try:
        labels = runner.encode_aa_list(inputs)
        runner._read_midpoint = read
        runner.op.residual_norm = add_and_norm
        watched = runner.encode_aa_list(inputs)
        for first, second in zip(labels[:3], watched[:3]):
            for a, b in zip(first, second):
                np.testing.assert_array_equal(a, b)
        assert updates == 48 and len(watches) == len(sums) == 1
        np.testing.assert_array_equal(watches[0], sums[0])
    finally:
        runner.close()


def test_native_sub_spans_phi_weighted_matches_reference(checkpoint):
    """Mutant-killing regression test for Blocker #1:
    1) 3-tuple sub_spans on multi-window L=536 > 384 AA sequence straddling the 360-AA seam
       must normalize full_ok once across the entire span (failing on 6eaf0cea, passing < 5e-4 on fix);
    2) tok_manifold=None and need_top2_conf=False must both disable phi weighting (unweighted mean).
    """
    import copy
    from parallax._native_encoder import NativeEncoder
    from parallax._tok_manifold import load_default_token_manifold

    tm = copy.copy(load_default_token_manifold())
    assert tm is not None and tm.is_dual_depth
    seq = np.array(([5] * 360) + ([0, 3, 7, 11, 14, 17, 19, 2, 6, 9, 12] * 16), dtype=np.uint8)
    assert len(seq) == 536
    spans_3tuple = [[(0, 0, 350), (1, 175, 525), (2, 350, 536)]]

    runner = NativeEncoder(checkpoint, device="cuda")
    try:
        per_res_spans = [[(i, i, i + 1) for i in range(len(seq))]]
        tout_ref = {}
        _, _, conf_l, _, _ = runner.encode_aa_list(
            [seq], need_pooled=False, need_top2_conf=True,
            sub_spans=per_res_spans, n_sub_out=len(seq),
            tok_manifold=tm, tok_out=tout_ref, need_tok_query_z=False, need_tok_codes=False, tok_c_cal=0.6901,
        )
        h12_res = tout_ref["mid_sub_pooled"].astype(np.float64)
        cf = conf_l[0].astype(np.float64)
        mu_r = float(np.percentile(cf, 75))
        c_cal = mu_r + max(0.05, float(cf.max() - mu_r))
        tm.mu_conf_rev = mu_r
        den = max(0.05, c_cal - mu_r)
        phi = np.clip((np.where(np.isfinite(cf), cf, 0.0) - mu_r) / den, 0.0, 1.0)

        tout = {}
        _, _, _, _, (_, sub_got, sub_ok) = runner.encode_aa_list(
            [seq], need_pooled=False, need_top2_conf=True,
            sub_spans=spans_3tuple, n_sub_out=3,
            tok_manifold=tm, tok_out=tout, need_tok_query_z=False, need_tok_codes=False, tok_c_cal=c_cal,
        )
        assert bool(sub_ok.all())
        got_mid = tout["mid_sub_pooled"]
        for slot, s0, s1 in spans_3tuple[0]:
            full_ok = float(np.count_nonzero(seq[s0:s1] < 20))
            w_phi = phi[s0:s1] + float(tm.half_w_ka) / full_ok
            ref_mid = ((h12_res[s0:s1] * w_phi[:, None]).sum(axis=0) / w_phi.sum()).astype(np.float32)
            err = float(np.max(np.abs(got_mid[slot] - ref_mid)))
            assert err < 5e-4, f"Slot {slot} ({s0}:{s1}) failed multi-window full_ok phi parity: max_abs={err}"
        w_broken = np.concatenate([
            phi[350:360] + float(tm.half_w_ka) / 10.0,
            phi[360:536] + float(tm.half_w_ka) / 176.0,
        ])
        ref_broken = ((h12_res[350:536] * w_broken[:, None]).sum(axis=0) / w_broken.sum()).astype(np.float32)
        assert float(np.max(np.abs(got_mid[2] - ref_broken))) > 1e-2

        _, _, _, _, (_, sub_no_tm, _) = runner.encode_aa_list(
            [seq], need_pooled=False, need_top2_conf=True,
            sub_spans=spans_3tuple, n_sub_out=3,
            tok_manifold=None, tok_out=None,
        )
        tout_nocf = {}
        _, _, _, _, (_, sub_no_cf, _) = runner.encode_aa_list(
            [seq], need_pooled=False, need_top2_conf=False,
            sub_spans=spans_3tuple, n_sub_out=3,
            tok_manifold=tm, tok_out=tout_nocf, need_tok_query_z=False, need_tok_codes=False, tok_c_cal=c_cal,
        )
        np.testing.assert_allclose(sub_no_tm, sub_no_cf, atol=1e-5, rtol=0)
        for slot, s0, s1 in spans_3tuple[0]:
            ref_unw = h12_res[s0:s1].mean(axis=0).astype(np.float32)
            assert float(np.max(np.abs(tout_nocf["mid_sub_pooled"][slot] - ref_unw))) < 5e-4
    finally:
        runner.close()
