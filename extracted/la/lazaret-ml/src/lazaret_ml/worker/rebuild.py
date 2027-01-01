"""Rebuild weight files in canonical form, and re-read what was written. Runs in the worker.

Three tasks, in three containers:

- ``hash-sources`` (quarantine read-only): reads each source file and hashes its tensors
  as the rebuild should write them, without writing anything.
- ``rebuild`` (quarantine read-only except ``rebuilt/``): each planned job reads one
  source file from ``files/`` and writes one file under ``rebuilt/``. Pickle checkpoints become
  safetensors written fresh from the parsed tensors, safetensors files are written again
  packed and sorted with only known metadata (``format``), and GGUF files are written in canonical form (see
  :mod:`lazaret_ml.formats.gguf_file`), and ONNX models are written again with their
  external data packed into one new file (see :mod:`lazaret_ml.formats.onnx_file`). It
  reports the hash of every tensor it read.
- ``verify-rebuilt`` (quarantine read-only): parses each rebuilt file strictly and hashes
  its tensors again, independently of the container that wrote it.

The host compares the hashes of the first and the last, so the container that writes
the files never vouches for them. It also checks the rebuild reported the same hashes.
"""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from lazaret_ml.formats import gguf_file, headers, onnx_file, tensors
from lazaret_ml.formats.gguf_meta import GgufError as GgufMetaError

REBUILT_DIR = "rebuilt"  # also in lazaret_ml.steps.rebuild
MAX_ERRORS = 10
# Written into safetensors converted from pickle.
CONVERTED_METADATA = {"format": "pt"}
# The only safetensors metadata kept: loaders read it, and nothing else should be there.
KEPT_METADATA = {"format": frozenset({"pt", "tf", "flax", "np", "mlx"})}
SHOWN_KEYS = 5
# Dropped text up to this many characters in a file is a note; more needs sign-off.
MAX_NOTE = 4096


def keep_metadata(metadata: dict[str, str] | None) -> tuple[dict[str, str], list[str]]:
    kept, dropped = {}, []
    for key, value in (metadata or {}).items():
        if value in KEPT_METADATA.get(key, ()):
            kept[key] = value
        else:
            dropped.append(key)
    return kept, dropped


def plain_notes(metadata: dict[str, str], dropped: list[str]) -> bool:
    """Whether dropped metadata is only short, readable notes, as training tools leave.

    A known key with an odd value is not a note."""
    texts = [t for key in dropped for t in (key, metadata[key])]
    return (
        not KEPT_METADATA.keys() & set(dropped)
        and sum(map(len, texts)) <= MAX_NOTE
        and all(t.replace("\n", "").replace("\t", "").isprintable() for t in texts)
    )


Errors = (
    tensors.TensorError,
    gguf_file.GgufError,
    GgufMetaError,
    headers.HeaderError,
    onnx_file.OnnxError,
    OSError,
    ValueError,
    MemoryError,
    zipfile.BadZipFile,
)


def _inside(base: Path, rel: str) -> Path:
    target = base / rel
    if base.resolve() not in target.resolve().parents:
        raise ValueError(f"{rel[:100]} leaves its folder")
    return target


def _hashes(found: dict[str, tensors.TensorHash]) -> dict[str, list[Any]]:
    return {name: value.as_list() for name, value in found.items()}


def rebuild_one(files: Path, out: Path, job: dict[str, Any]) -> dict[str, Any]:
    kind, source, target = str(job["kind"]), str(job["source"]), str(job["target"])
    result: dict[str, Any] = {"source": source, "target": target, "kind": kind, "ok": False}
    try:
        src = _inside(files, source)
        dst = _inside(out, target)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if kind == "pytorch-pickle":
            layout, data, extras = tensors.read_torch(src)
            found = tensors.write_safetensors_from(dst, layout, data(), CONVERTED_METADATA)
            if extras.names:
                result["cleanup"] = {
                    "training_state": {
                        **_shown(extras.names),
                        "tensors": extras.tensors,
                        "long_text": extras.text > MAX_NOTE,
                    }
                }
        elif kind == "safetensors":
            metadata, items = tensors.read_safetensors(src)
            header, _ = headers.read_header(src)
            layout = [
                (
                    name,
                    entry["dtype"],
                    tuple(entry["shape"]),
                    entry["data_offsets"][1] - entry["data_offsets"][0],
                )
                for name, entry in header.items()
                if name != "__metadata__"
            ]
            kept, dropped = keep_metadata(metadata)
            found = tensors.write_safetensors_from(dst, layout, items, kept)
            if dropped:
                field = "dropped_notes" if plain_notes(metadata, dropped) else "dropped_metadata"
                result["cleanup"] = {field: _shown(dropped)}
        elif kind == "gguf":
            parsed = gguf_file.parse(src)
            report = gguf_file.gaps(parsed, src)
            found, cleanup = gguf_file.write_canonical(parsed, src, dst)
            result["cleanup"] = {
                "negative_zero": cleanup.negative_zero,
                "hidden_blocks": cleanup.hidden_blocks,
                "nan_payloads": cleanup.nan_payloads,
                "stale_subblocks": cleanup.stale_subblocks,
                "hidden_padding": report.hidden_padding,
                "trailing": report.trailing,
                "trailing_nonzero": report.trailing_nonzero,
                "dropped_metadata": _shown(cleanup.dropped_metadata),
            }
        elif kind == "onnx":
            data_dst = _inside(out, str(job["data"]))
            if data_dst.parent != dst.parent:
                raise ValueError("external data must sit next to its model")
            sizes = _sizes(files, [str(p) for p in job.get("external", [])])
            model = onnx_file.parse(src)
            try:
                found_onnx, onnx_cleanup, structure = onnx_file.write_canonical(
                    model, source, files, sizes, dst, data_dst
                )
            finally:
                model.close()
            result["ok"] = True
            result["tensors"] = found_onnx
            result["structure"] = structure
            result["cleanup"] = onnx_cleanup
            result["data_written"] = data_dst.is_file()
            return result
        else:
            raise ValueError(f"cannot rebuild {kind!r} files")
    except Errors as exc:
        result["error"] = _message(exc)
        return result
    result["ok"] = True
    result["tensors"] = _hashes(found)
    return result


def hash_one(files: Path, job: dict[str, Any]) -> dict[str, Any]:
    """Hash the tensors of one source file as :func:`rebuild_one` would write them."""
    kind, source, target = str(job["kind"]), str(job["source"]), str(job["target"])
    result: dict[str, Any] = {"source": source, "target": target, "kind": kind, "ok": False}
    try:
        src = _inside(files, source)
        if kind == "pytorch-pickle":
            _, data, _ = tensors.read_torch(src)
            found = {
                name: tensors.tensor_hash(dtype, shape, raw) for name, dtype, shape, raw in data()
            }
        elif kind == "safetensors":
            _, items = tensors.read_safetensors(src)
            found = {
                name: tensors.tensor_hash(dtype, shape, raw) for name, dtype, shape, raw in items
            }
        elif kind == "gguf":
            parsed = gguf_file.parse(src)
            found = {}
            for tensor, raw in gguf_file.read_tensors(parsed, src):
                try:
                    canon, _ = gguf_file.canonical_data(raw, gguf_file.GGML_TYPES[tensor.kind])
                except gguf_file.GgufError as exc:
                    raise gguf_file.GgufError(f"{tensor.name[:100]}: {exc}") from None
                found[tensor.name] = tensors.tensor_hash(tensor.type_name, tensor.dims, canon)
        elif kind == "onnx":
            sizes = _sizes(files, [str(p) for p in job.get("external", [])])
            model = onnx_file.parse(src)
            try:
                report = onnx_file.inspect(model, source, sizes)
                if report.errors:
                    raise onnx_file.OnnxError(report.errors[0])
                result["tensors"] = {
                    t.key: onnx_file.hash_entry(t, onnx_file.tensor_bytes(model, t, files))
                    for t in report.tensors
                }
                result["structure"] = onnx_file.structure_digest(model)
            finally:
                model.close()
            result["ok"] = True
            return result
        else:
            raise ValueError(f"cannot rebuild {kind!r} files")
    except Errors as exc:
        result["error"] = _message(exc)
        return result
    result["ok"] = True
    result["tensors"] = _hashes(found)
    return result


def verify_one(out: Path, job: dict[str, Any]) -> dict[str, Any]:
    target = str(job["target"])
    result: dict[str, Any] = {"target": target, "ok": False}
    try:
        path = _inside(out, target)
        if target.endswith(".safetensors"):
            _, items = tensors.read_safetensors(path)
            found = {
                name: tensors.tensor_hash(dtype, shape, data) for name, dtype, shape, data in items
            }
            problems = _safetensors_layout(path)
        elif target.endswith(".gguf"):
            found, problems = gguf_file.verify_canonical(path)
        elif target.endswith(".onnx"):
            data = [str(job["data"])] if (out / str(job["data"])).is_file() else []
            found_onnx, problems, structure = onnx_file.verify_canonical(
                path, target, out, _sizes(out, data)
            )
            result["structure"] = structure
            result["ok"] = not problems
            result["problems"] = problems[:MAX_ERRORS]
            result["tensors"] = found_onnx
            return result
        else:
            raise ValueError("unknown rebuilt file type")
    except Errors as exc:
        result["error"] = _message(exc)
        return result
    result["ok"] = not problems
    result["problems"] = problems[:MAX_ERRORS]
    result["tensors"] = _hashes(found)
    return result


def _sizes(base: Path, paths: list[str]) -> dict[str, int]:
    return {rel: _inside(base, rel).stat().st_size for rel in paths}


def _shown(keys: list[str]) -> dict[str, Any]:
    """The count of dropped keys and the first few names, cut short."""
    return {"count": len(keys), "keys": [k[:60] for k in keys[:SHOWN_KEYS]]}


def _safetensors_layout(path: Path) -> list[str]:
    """A rebuilt safetensors file holds its tensors in name order, and known metadata only."""
    header, _ = headers.read_header(path)
    names = [n for n in header if n != "__metadata__"]
    starts = [header[n]["data_offsets"][0] for n in sorted(names)]
    problems = [] if starts == sorted(starts) else ["tensors are not stored in name order"]
    _, extra = keep_metadata(header.get("__metadata__"))
    if extra:
        problems.append(f"{len(extra)} metadata key(s) a rebuild leaves out")
    return problems


def _message(exc: BaseException) -> str:
    if isinstance(exc, OSError):
        return f"cannot read or write: {exc.strerror or type(exc).__name__}"
    if isinstance(exc, MemoryError):
        return "out of memory"
    return str(exc)[:500] or type(exc).__name__


def run_jobs(
    jobs: list[dict[str, Any]], one: Callable[[dict[str, Any]], dict[str, Any]]
) -> dict[str, Any]:
    results = [one(job) for job in jobs]
    return {"ok": all(r["ok"] for r in results), "files": results}
