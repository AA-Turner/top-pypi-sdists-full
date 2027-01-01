"""Run fickling's static analysis over pickle files, inside the sandbox.

fickling's command line takes one file at a time and does not open PyTorch's zip
format, so this drives its Python API instead: every ``.pkl`` inside a zip, or every
pickle stacked in a raw file, is decompiled and analysed. In a legacy PyTorch file that
is the five pickles before the raw tensor bytes. Nothing is unpickled. The output is fickling's own findings, unjudged: the host decides what each
one means (see :class:`lazaret_ml.steps.scanners.Fickling`).

Usage: ``python -I -m lazaret_ml.worker.ficklingscan <folder> <path>...``. Prints one
JSON object.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

MAX_PICKLES = 64
# torch.save's legacy (non-zip) format: five pickles (this magic number, the protocol
# version, system info, the state dict, the storage keys), then raw tensor bytes.
# torch.load reads exactly five, so the bytes after them are data, not a pickle.
LEGACY_MAGIC = b"\x80\x02\x8a\x0a" + (0x1950A86A20F9469CFC6C).to_bytes(10, "little") + b"."
LEGACY_PICKLES = 5
MAX_FINDINGS = 10_000


def _pickles(data: bytes) -> list[tuple[str, Any]]:
    """(name, fickling Pickled) for every pickle in the file."""
    from fickling.fickle import Pickled, StackedPickle

    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = [n for n in archive.namelist() if n.endswith(".pkl")]
            if not names:
                raise ValueError("a zip with no pickle in it")
            if len(names) > MAX_PICKLES:
                raise ValueError(f"{len(names)} pickles in the archive; at most {MAX_PICKLES}")
            return [(n, Pickled.load(archive.read(n))) for n in names]
    stacked = StackedPickle.load(io.BytesIO(data), fail_on_decode_error=False)
    found = list(stacked)[:MAX_PICKLES]
    if not found:
        raise ValueError("no pickle could be decoded")
    if data.startswith(LEGACY_MAGIC):
        if len(found) < LEGACY_PICKLES:
            raise ValueError(f"a legacy PyTorch file with {len(found)} of its 5 pickles")
        found = found[:LEGACY_PICKLES]
    return [(f"pickle {i}", p) for i, p in enumerate(found)]


def _bad_checksums(data: bytes) -> list[dict[str, str]]:
    """Pickles in a zip whose bytes do not match their checksum. torch.load reads them
    anyway, while tools that check it give up, so this is a finding and not a read error."""
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return []
    found = []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in [n for n in archive.namelist() if n.endswith(".pkl")][:MAX_PICKLES]:
            try:
                archive.read(name)
            except zipfile.BadZipFile as exc:
                if not str(exc).startswith("Bad CRC-32"):
                    raise
                found.append(
                    {
                        "pickle": name,
                        "analysis": "ZipChecksum",
                        "severity": "OVERTLY_MALICIOUS",
                        "trigger": "",
                        "message": f"{name}: the zip checksum does not match the pickle, "
                        "which hides it from tools that check it",
                    }
                )
    return found


def analyzer() -> Any:  # noqa: ANN401
    """fickling's analyses, with its ML allowlist in place of the stdlib-only import check.

    The stdlib-only check flags every PyTorch file (``torch._utils`` is not stdlib).
    """
    from fickling.analysis import Analysis, Analyzer
    from fickling.ml import MLAllowlist

    kept = [a for a in Analysis.ALL if type(a).__name__ != "NonStandardImports"]
    return Analyzer([*kept, MLAllowlist()])


def scan_file(path: Path) -> dict[str, Any]:
    """Every distinct finding in the file. Nothing is dropped to keep the report short: a
    cap here could hide the one finding that matters behind many harmless ones. A file
    with more than MAX_FINDINGS distinct findings is reported as ``truncated``, which the
    host treats as a scanner error, so it fails."""
    findings: list[dict[str, str]] = []
    seen: set[tuple[str, ...]] = set()
    truncated = False
    data = path.read_bytes()
    damaged = _bad_checksums(data)
    if damaged:
        return {"pickles": len(damaged), "findings": damaged, "truncated": False}
    checker = analyzer()
    pickles = _pickles(data)
    for name, pickled in pickles:
        for result in checker.analyze(pickled).results:
            finding = {
                "pickle": name,
                "analysis": str(result.analysis_name),
                "severity": result.severity.name,
                "trigger": str(getattr(result, "trigger", "") or "")[:300],
                "message": str(result.message)[:300],
            }
            key = tuple(v for k, v in finding.items() if k != "pickle")
            if key in seen:
                continue
            if len(findings) >= MAX_FINDINGS:
                truncated = True
                break
            seen.add(key)
            findings.append(finding)
    return {"pickles": len(pickles), "findings": findings, "truncated": truncated}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    import fickling

    folder = Path(argv[0])
    files = []
    for name in argv[1:]:
        entry: dict[str, Any] = {"path": name}
        try:
            # fickling prints its own warnings; keep stdout for the one JSON line.
            with contextlib.redirect_stdout(sys.stderr):
                entry.update(scan_file(folder / name))
        except Exception as exc:  # a file fickling cannot read is reported, not skipped
            entry["error"] = f"{type(exc).__name__}: {exc}"[:300]
        files.append(entry)
    version = getattr(fickling, "__version__", "?")
    sys.stdout.write(json.dumps({"fickling": version, "files": files}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
