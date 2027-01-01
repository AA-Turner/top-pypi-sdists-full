"""Behavior of a minimal (NumPy-only) install and of malformed input at the command line."""

from __future__ import annotations

import http.server
import os
from pathlib import Path
import subprocess
import sys
import threading

import numpy as np
import pytest

import parallax

AA = "ACDEFGHIKLMNPQRSTVWY"
CODON = dict(zip(AA, "GCT TGT GAT GAA TTT GGT CAT ATT AAA CTG ATG AAT CCT CAA CGT TCT ACT GTT TGG TAT".split()))
MODES = ("blastp", "blastx", "tblastn", "tblastx")

# Runs the command line as if the optional packages were not installed.
MINIMAL = """
import sys
for name in ("torch", "transformers", "numba"):
    sys.modules[name] = None
from parallax import cli
cli.main(sys.argv[1:])
"""


def run(*args, code=MINIMAL, **env):
    root = str(Path(parallax.__file__).resolve().parents[1])
    env = {**os.environ, "PYTHONPATH": root, "OMP_NUM_THREADS": "2", **{k: str(v) for k, v in env.items()}}
    return subprocess.run([sys.executable, "-c", code, *map(str, args)], env=env, capture_output=True, text=True)


def rows(done):
    assert done.returncode == 0, done.stderr
    return [line.split("\t") for line in done.stdout.splitlines()]


def protein(seed, n=200):
    return "".join(np.random.default_rng(seed).choice(list(AA), n))


def gene(p):
    return "".join(CODON[c] for c in p)


@pytest.fixture
def data(tmp_path):
    p = [protein(i) for i in range(5)]
    (tmp_path / "p.faa").write_text("".join(f">s{i}\n{s}\n" for i, s in enumerate(p)))
    (tmp_path / "g.fna").write_text("".join(f">s{i}\n{gene(s)}\n" for i, s in enumerate(p)))
    assert run("makedb", "--fast", "-i", tmp_path / "p.faa", "-d", tmp_path / "db", "-q").returncode == 0
    return tmp_path


def fast(mode, query, data):
    target = ("-d", data / "db") if mode in ("blastp", "blastx") else ("-s", data / "g.fna")
    return run(mode, "--fast", "-q", query, *target, "-o", "-", "-e", "1e-5", "--quiet")


# ---------------------------------------------------------------- installation


def test_distribution_requires_numpy_only():
    tomllib = pytest.importorskip("tomllib")
    source = Path(__file__).resolve().parents[1] / "pyproject.toml"
    project = tomllib.loads(source.read_text())["project"]
    names = [d.split(">")[0].strip() for d in project["dependencies"]]
    assert names == ["numpy"]
    extras = project["optional-dependencies"]
    assert [d.split(">")[0] for d in extras["torch"]] == ["torch", "transformers"]
    assert [d.split(">")[0] for d in extras["numba"]] == ["numba"]


def test_every_fast_mode_without_optional_packages(data):
    for mode in MODES:
        query = data / ("p.faa" if mode in ("blastp", "tblastn") else "g.fna")
        found = {r[0] for r in rows(fast(mode, query, data)) if r[0] == r[1] and r[2] == "100.00"}
        assert found == {f"s{i}" for i in range(5)}, mode


@pytest.mark.parametrize("command", ("makedb",) + MODES)
def test_default_mode_names_the_missing_extra_before_any_download(command, data):
    """No model is installed here either: the package must be reported first."""
    if command == "makedb":
        args = ("makedb", "-i", data / "p.faa", "-d", data / "full")
    else:
        target = ("-d", data / "db") if command in ("blastp", "blastx") else ("-s", data / "g.fna")
        args = (command, "-q", data / "p.faa", *target, "-o", "-")
    done = run(*args, "--device", "cpu", PARALLAX_CACHE_DIR=data / "empty", PARALLAX_MODEL_DIR="")
    assert done.returncode not in (0, None)
    assert 'pip install "parallax-align[torch]"' in done.stderr and "--fast" in done.stderr
    assert "Traceback" not in done.stderr and "Downloading" not in done.stderr
    assert not (data / "empty").exists()


def test_explicit_cuda_device_without_torch_is_actionable(data):
    from parallax import _cuda_runtime
    if _cuda_runtime.enabled("cuda"):
        pytest.skip("this card runs the native encoder")
    for extra in (("--device", "cuda"), ("--devices", "0,1")):
        done = run("makedb", "-i", data / "p.faa", "-d", data / "full", *extra,
                   PARALLAX_CACHE_DIR=data / "empty", PARALLAX_MODEL_DIR="")
        assert done.returncode not in (0, None)
        assert 'pip install "parallax-align[torch]"' in done.stderr and "Traceback" not in done.stderr


def test_missing_numba_names_its_extra():
    code = """
import sys
sys.modules["numba"] = None
from parallax import evalue
try:
    evalue.edge_corrected_area(300.0, 1e5, 100, 0.04, 0.4, True)
except ImportError as exc:
    print(exc)
"""
    assert 'pip install "parallax-align[numba]"' in run(code=code).stdout


# --------------------------------- former Numba kernels on the GPU search path


def test_tblastx_areas_equal_the_reference_bit_for_bit(monkeypatch):
    from parallax import evalue as ev

    monkeypatch.setattr(ev, "_smooth_eff_len", getattr(ev._smooth_eff_len, "py_func", None))

    rng = np.random.default_rng(4)
    # Lengths on both sides of the renewal length exercise all three branches.
    q_nt = np.r_[rng.integers(3, 900, 60), rng.integers(900, 40_000, 20)].astype(np.int32)
    t_nt = np.r_[rng.integers(3, 900, 60), rng.integers(900, 40_000, 20)].astype(np.int32)
    reference = ev.compute_tblastx_areas_batch_numba.py_func
    for swapped in (False, True):
        left, right = (t_nt, q_nt) if swapped else (q_nt, t_nt)
        pq = rng.integers(0, 2 * len(q_nt), 1500).astype(np.int32)
        pt = rng.integers(0, len(t_nt), 1500).astype(np.int32)
        for k0, h, total in ((0.17788, 0.38627, 2e6), (0.04, 0.35, 40.0)):
            args = (pq, pt, q_nt, t_nt, total, 6 * len(right), k0, h, swapped)
            want = reference(*args)
            got = ev.compute_tblastx_areas(*args)
            assert got.dtype == np.float64 and got.tobytes() == want.tobytes()
    assert len(ev.compute_tblastx_areas(pq[:0], pt[:0], q_nt, t_nt, 1.0, 6, 0.04, 0.35, False)) == 0


def test_assembly_areas_equal_the_reference_bit_for_bit(monkeypatch):
    from parallax import evalue as ev

    monkeypatch.setattr(ev, "_smooth_eff_len", getattr(ev._smooth_eff_len, "py_func", None))

    rng = np.random.default_rng(5)
    nt = rng.integers(3, 3000, 400)
    space = ev.TranslatedSubjectSpace(nt)
    offsets = np.r_[0, np.cumsum(rng.integers(1, 900, 70))].astype(np.int64)
    ids = np.arange(70)
    for k0, h in ((0.17788, 0.38627), (0.04, 0.35)):
        want = ev._assembly_areas.py_func(
            np.diff(offsets), space.strand_lengths, space.copies, space.total, k0, h,
        )
        assert space.areas(ids, offsets, k0, h).tobytes() == want.tobytes()


def test_no_area_call_needs_a_compiler():
    code = """
import sys
sys.modules["numba"] = None
import numpy as np
from parallax import _execution, _host_arrays, engine, evalue
from types import SimpleNamespace as NS

one = np.array([0, 2], np.int32)
override = ("tblastx", 4000.0, 6, np.array([900, 1200]), {0: np.array([700, 800, 950])}, False)
area = engine._calc_bx_areas_for_pairs(one, one, {"_nuc_area_override": override}, {}, NS(block_id=0), None, .17, .38)
assert np.isfinite(area).all() and (area > 0).all()

space = evalue.TranslatedSubjectSpace([900, 1200])
assert (space.areas(np.array([0, 1]), np.array([0, 100, 260]), .17, .38) > 0).all()
assert [len(x) for x in _host_arrays.dna_to_2strand_codons("AC")] == [0] * 4

for shape in ((), (3,)):
    src = np.arange(12 * (3 if shape else 1), dtype=np.uint16).reshape(12, *shape)
    old = np.array([2, 5, 5, 9, 14])
    new = np.array([0, 5, 8, 8])
    out = np.zeros((8, *shape), np.uint16)
    _execution._gather(src, out, np.array([3, 0, 1]), old, new, np.array([0, 1, 2]), 2)
    assert np.array_equal(out, np.concatenate([src[7:12], src[0:3]]))
print("ok")
"""
    done = run(code=code)
    assert done.stdout.strip() == "ok", done.stderr


# ------------------------------------------------------------- malformed input


def malformed():
    s, q = gene(protein(0))[:120], "I" * 120
    return {
        "plain text": s + "\n" + s + "\n",
        "short quality": f"@r1\n{s}\n+\n{q[:50]}\n",
        "long quality": f"@r1\n{s}\n+\n{q}II\n",
        "quality swallows next record": f"@r1\n{s}\n+\n{q[:50]}\n@r2\n{s}\n+\n{q}\n",
        "no quality": f"@r1\n{s}\n+\n",
        "no separator": f"@r1\n{s}\n",
        "header only": "@r1\n",
    }


@pytest.mark.parametrize("kind", malformed())
@pytest.mark.parametrize("command", ("makedb",) + MODES)
def test_malformed_sequence_file_is_an_error(command, kind, data):
    bad = data / "bad.txt"
    bad.write_text(malformed()[kind])
    if command == "makedb":
        done = run("makedb", "--fast", "-i", bad, "-d", data / "new", "-q")
    else:
        done = fast(command, bad, data)
    assert done.returncode == 2, (done.returncode, done.stdout, done.stderr)
    assert str(bad) in done.stderr and "Traceback" not in done.stderr


def test_valid_fastq_still_reads(data):
    s = gene(protein(1))
    quality = "".join(chr(33 + i % 94) for i in range(len(s)))  # includes '@', '+' and '>'
    text = f"@a\n{s}\n+\n{quality}\n\n@b x\n{s[:300]}\n{s[300:]}\n+b\n{quality[:300]}\n{quality[300:]}\n"
    (data / "ok.fastq").write_text(text)
    got = rows(fast("blastx", data / "ok.fastq", data))
    assert {(r[0], r[1], r[2]) for r in got} == {("a", "s1", "100.00"), ("b", "s1", "100.00")}


# ------------------------------------------------- whitespace inside sequences


def spaced(s):
    return f"  {s[:60]}   \t {s[60:110]}\t\n \n{s[110:130]} {s[130:]} \r\n"


@pytest.mark.parametrize("mode", MODES)
def test_whitespace_inside_a_query_line_is_not_sequence(mode, data):
    s = protein(2) if mode in ("blastp", "tblastn") else gene(protein(2))
    (data / "q.fa").write_text(f">q\n{spaced(s)}")
    best = [r for r in rows(fast(mode, data / "q.fa", data)) if r[1] == "s2"][0]
    assert (best[2], best[3], best[5]) == ("100.00", "200", "0")
    assert {int(best[6]), int(best[7])} == {1, len(s)}


@pytest.mark.parametrize("form", ("plain", "piped", "non-ascii title", "fastq"))
def test_whitespace_inside_a_target_line_is_not_sequence(form, data):
    """The two-pass file reader, the stream reader and FASTQ agree with a clean file."""
    bodies = [protein(i) for i in range(5)] + [protein(9, 80) + "*" + protein(10, 30)]
    title = "caf\u00e9" if form == "non-ascii title" else "t"
    if form == "fastq":
        text = "".join(f"@s{i} t\n{b[:9]} {b[9:]}\n+\n{'I' * len(b)}\n" for i, b in enumerate(bodies))
    else:
        text = "".join(f">s{i} {title}\n{spaced(b)}" for i, b in enumerate(bodies))
    dirty, clean = data / "dirty.fa", data / "clean.fa"
    dirty.write_text(text, encoding="utf-8", newline="")
    clean.write_text("".join(f">s{i} {title}\n{b}\n" for i, b in enumerate(bodies)), encoding="utf-8")
    source = dirty
    if form == "piped":
        source = data / "dirty.fifo"
        os.mkfifo(source)
        threading.Thread(target=source.write_bytes, args=(dirty.read_bytes(),), daemon=True).start()
    for name, path in (("a", source), ("b", clean)):
        done = run("makedb", "--fast", "-i", path, "-d", data / name, "-q")
        assert done.returncode == 0, done.stderr
    for name in ("t_aa.npy", "t_offsets.npy", "names.txt", "titles.txt"):
        assert (data / "a/blocks/b0000" / name).read_bytes() == (data / "b/blocks/b0000" / name).read_bytes()


# --------------------------------------------------------------------- network

OFFLINE = """
import sys, types, urllib.request
from parallax import cli, engine
engine._require_structural_backend = lambda device: None  # the optional packages are present
def refuse(*args, **kwargs):
    raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
urllib.request.urlretrieve = urllib.request.urlopen = refuse
cli.main(sys.argv[1:])
"""


def test_failed_weight_download_explains_the_offline_route(data):
    cache = data / "cache"
    done = run("makedb", "-i", data / "p.faa", "-d", data / "full", "--device", "cpu", code=OFFLINE,
               PARALLAX_CACHE_DIR=cache, PARALLAX_MODEL_DIR="")
    assert done.returncode not in (0, None) and "Traceback" not in done.stderr
    for part in ("Connection refused", str(cache), "--model-dir", "PARALLAX_MODEL_DIR", "--fast"):
        assert part in done.stderr
    assert [p for p in cache.rglob("*") if p.is_file()] == []


def test_failed_database_download_is_readable(data):
    done = run("download-db", "swissprot", "-o", data / "dbs", code=OFFLINE)
    assert done.returncode not in (0, None) and "Traceback" not in done.stderr
    assert "Connection refused" in done.stderr and "makedb" in done.stderr


def test_database_download_identifies_the_installed_version(tmp_path):
    from parallax._download_db import download_file_resumable

    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers["User-Agent"])
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        download_file_resumable(f"http://127.0.0.1:{server.server_port}/x", tmp_path / "x", quiet=True)
    finally:
        server.shutdown()
        server.server_close()
    assert (tmp_path / "x").read_bytes() == b"ok"
    assert seen == [f"parallax-align/{parallax.__version__}"]
