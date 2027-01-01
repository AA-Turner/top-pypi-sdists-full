"""Check an installed wheel that has no PyTorch, Transformers or Numba beside it.

Run with the interpreter of the environment to test:  python scripts/smoke_wheel.py
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

CODON = dict(zip(
    "ACDEFGHIKLMNPQRSTVWY",
    "GCT TGT GAT GAA TTT GGT CAT ATT AAA CTG ATG AAT CCT CAA CGT TCT ACT GTT TGG TAT".split(),
))


def cli(*args) -> str:
    command = [sys.executable, "-m", "parallax.cli", *map(str, args)]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(command)} exited {done.returncode}:\n{done.stderr}")
    return done.stdout


def main() -> None:
    for name in ("torch", "transformers", "numba"):
        assert importlib.util.find_spec(name) is None, f"{name} is installed; the minimal install must not need it"

    import parallax
    from parallax import _host_arrays, _native_loader, dp, evalue, fast_cpu, prefilter

    assert _native_loader.load_native_cpu_lib().parallax_native_abi_version() == _native_loader.NATIVE_ABI_VERSION
    assert _host_arrays.lib.parallax_arrays_abi_version() == _host_arrays.ARRAYS_ABI_VERSION
    assert fast_cpu._load_seqcpu_lib().parallax_seqcpu_abi_version() == fast_cpu.SEQCPU_ABI_VERSION
    assert None not in (dp._DUAL_LIB, prefilter._FAST_PREF_LIB, evalue._EV_CPP_LIB)
    assert cli("--version").strip() == f"parallax {parallax.__version__}"

    rng = random.Random(7)
    proteins = ["".join(rng.choices(list(CODON), k=200)) for _ in range(8)]
    genes = ["".join(CODON[c] for c in p) for p in proteins]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        os.chdir(root)
        Path("p.faa").write_text("".join(f">s{i}\n{p}\n" for i, p in enumerate(proteins)))
        Path("g.fna").write_text("".join(f">s{i}\n{g}\n" for i, g in enumerate(genes)))
        cli("makedb", "--fast", "-i", "p.faa", "-d", "db", "-q")
        for mode, query, target in (
            ("blastp", "p.faa", ("-d", "db")),
            ("blastx", "g.fna", ("-d", "db")),
            ("tblastn", "p.faa", ("-s", "g.fna")),
            ("tblastx", "g.fna", ("-s", "g.fna")),
        ):
            rows = [r.split("\t") for r in cli(mode, "--fast", "-q", query, *target, "-o", "-", "-e", "1e-5", "--quiet").splitlines()]
            found = {r[0] for r in rows if r[0] == r[1] and float(r[2]) == 100.0}
            assert found == {f"s{i}" for i in range(len(proteins))}, (mode, rows)
        os.chdir(root.parent)
    print(f"parallax {parallax.__version__}: bundled libraries and all --fast modes pass with numpy only")


if __name__ == "__main__":
    main()
