"""Quantized linear weight layouts in safetensors, read inside the sandbox.

:func:`layers` validates a layout the config selects (``scan.modelopt``) and raises on
anything else. :func:`bind` needs no config: it recognizes NVFP4 and FP8 weights by their
names, dtypes and shapes, so the value checks can decode them in any model.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from pathlib import Path

from lazaret_ml.formats import headers, scales


@dataclass(frozen=True)
class _Tensor:
    path: Path
    dtype: str
    shape: tuple[int, ...]
    start: int
    length: int


def _scale(entry: _Tensor | None, shape: tuple[int, ...] | None = None) -> bool:
    if entry is None:
        return False
    if shape is None:
        if entry.dtype != "F32" or entry.shape not in ((), (1,)):
            return False
    elif entry.dtype != "F8_E4M3" or entry.shape != shape:
        return False
    with entry.path.open("rb") as f:
        f.seek(entry.start)
        left = entry.length
        while left:
            size = min(left, 65536)
            data = f.read(size)
            if len(data) != size:
                raise OSError("incomplete scale read")
            if shape is None:
                value = struct.unpack("<f", data)[0]
                return math.isfinite(value) and value > 0
            if not scales.valid_values(entry.dtype, data):
                return False
            left -= size
    return True


@dataclass(frozen=True)
class Linear:
    weight: _Tensor
    scale: _Tensor
    global_scale: _Tensor | None
    # compressed-tensors divides by its global scale; ModelOpt multiplies.
    inverse: bool = False


def validate(root: Path, files: list[str], profile: str) -> int:
    return len(layers(root, files, profile))


def layers(root: Path, files: list[str], profile: str) -> dict[tuple[Path, str], Linear]:
    """Bind each weight to validated scales, possibly from another shard."""
    if profile not in ("nvfp4", "fp8"):
        raise ValueError("unsupported ModelOpt profile")
    by_name: dict[tuple[Path, str], _Tensor] = {}
    for rel in files:
        path = (root / rel).resolve()
        if not path.is_relative_to(root.resolve()) or not rel.endswith(".safetensors"):
            raise ValueError("invalid checkpoint path")
        for name, tensor in _tensors(path).items():
            key = (path.parent, name)
            if key in by_name:
                raise ValueError(f"duplicate tensor {name[:100]}")
            by_name[key] = tensor
    used = set()
    checked: dict[tuple[Path, str], Linear] = {}
    for (folder, name), weight in by_name.items():
        if name.rsplit(".", 1)[-1] != "weight" or weight.dtype not in {"U8", "F8_E4M3", "F8_E5M2"}:
            continue
        if len(weight.shape) != 2 or not all(weight.shape):
            raise ValueError(f"{name[:100]} requires a nonempty matrix")
        rows, width = weight.shape
        scale = (folder, name + "_scale")
        secondary = None
        if profile == "nvfp4":
            if (
                weight.dtype != "U8"
                or width % 8
                or not _scale(by_name.get(scale), (rows, width // 8))
            ):
                raise ValueError(f"{name[:100]} invalid NVFP4 weight or block scales")
            global_scale = (folder, name + "_scale_2")
            if not _scale(by_name.get(global_scale)):
                raise ValueError(f"{name[:100]} invalid global weight scale")
            used.add(global_scale)
            secondary = by_name[global_scale]
        elif weight.dtype != "F8_E4M3" or not _scale(by_name.get(scale)):
            raise ValueError(f"{name[:100]} invalid FP8 weight or scale")
        activation = (folder, name.removesuffix("weight") + "input_scale")
        if activation in by_name and not _scale(by_name[activation]):
            raise ValueError(f"{name[:100]} invalid input scale")
        used.add(scale)
        checked[weight.path, name] = Linear(weight, by_name[scale], secondary)
    for key in by_name:
        if key[1].rsplit(".", 1)[-1] in {"weight_scale", "weight_scale_2"} and key not in used:
            raise ValueError(f"unmatched scale {key[1][:100]}")
    if not checked:
        raise ValueError("no matching quantized linear weights")
    return checked


@dataclass(frozen=True)
class Bound:
    """Quantized weights found in a set of safetensors files, by (file, tensor name)."""

    layers: dict[tuple[Path, str], Linear]
    # Weights with NVFP4 block scales that do not fit them, and how.
    seams: dict[tuple[Path, str], str]

    def block_scales(self) -> set[tuple[Path, int]]:
        """Where each E4M3 scale used to decode a weight starts."""
        return {
            (x.scale.path, x.scale.start)
            for x in self.layers.values()
            if x.global_scale is not None
        }


# Weight tensor -> its global scale, and whether that scale divides.
_NVFP4_NAMES = {
    "weight": (("weight_scale_2", False), ("global_scale", False)),
    "weight_packed": (("weight_global_scale", True),),
}
F8_TYPES = frozenset({"F8_E4M3", "F8_E5M2"})


def bind(root: Path, files: list[str]) -> Bound:
    """Match packed and 8-bit float weights to their scales by name and shape.

    A scale is looked up in the weight's own file first, then in the other files of its
    folder, since shards share one namespace. Nothing is raised for a tensor that fits no
    layout: other quantizers use U8 too.
    """
    by_file: dict[Path, dict[str, _Tensor]] = {}
    for rel in sorted(files):
        path = (root / rel).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("invalid checkpoint path")
        by_file[path] = _tensors(path)
    folders: dict[tuple[Path, str], _Tensor] = {}
    for path, tensors in by_file.items():
        for name, tensor in tensors.items():
            folders.setdefault((path.parent, name), tensor)

    found: dict[tuple[Path, str], Linear] = {}
    seams: dict[tuple[Path, str], str] = {}
    for path, tensors in by_file.items():
        for name, weight in tensors.items():
            prefix, dot, leaf = name.rpartition(".")
            if leaf not in _NVFP4_NAMES or not weight.length:
                continue

            def near(
                other: str,
                stem: str = prefix + dot,
                own: dict[str, _Tensor] = tensors,
                folder: Path = path.parent,
            ) -> _Tensor | None:
                return own.get(stem + other) or folders.get((folder, stem + other))

            scale = near("weight_scale")
            if scale is None:
                continue
            if weight.dtype == "U8" and scale.dtype == "F8_E4M3":
                pair = next(((g, d) for n, d in _NVFP4_NAMES[leaf] if (g := near(n))), None)
                problem = _seam(weight, scale, pair[0] if pair else None)
                if problem or pair is None:
                    seams[path, name] = problem or "no global scale"
                else:
                    found[path, name] = Linear(weight, scale, *pair)
            elif weight.dtype == "F8_E4M3" and _scalar(scale) and len(weight.shape) == 2:
                found[path, name] = Linear(weight, scale, None)
    return Bound(found, seams)


def _scalar(entry: _Tensor) -> bool:
    return entry.dtype == "F32" and math.prod(entry.shape) == 1


def _seam(weight: _Tensor, scale: _Tensor, global_scale: _Tensor | None) -> str | None:
    grid = scales.nvfp4_grid(weight.shape)
    if grid is None:
        return "rows are not complete blocks"
    if math.prod(scale.shape) != math.prod(grid):
        return "one scale per block is missing"
    if global_scale is None or not _scalar(global_scale):
        return "no global scale"
    return None


def quantized_counts(root: Path, files: list[str]) -> dict[Path, tuple[int, int]]:
    """How many tensors of each file the value scan checks beyond the ordinary floats:
    8-bit floats and packed weights. Then how many block scales are read along with one."""
    bound = bind(root, files)
    used = bound.block_scales()
    counts: dict[Path, tuple[int, int]] = {}
    for rel in files:
        path = (root / rel).resolve()
        tensors = _tensors(path)
        values = sum(
            bool(t.length)
            and (
                (t.dtype in F8_TYPES and (path, t.start) not in used)
                or (t.dtype == "U8" and ((path, n) in bound.layers or (path, n) in bound.seams))
            )
            for n, t in tensors.items()
        )
        counts[path] = (
            values,
            sum(bool(t.length) and (path, t.start) in used for t in tensors.values()),
        )
    return counts


def _tensors(path: Path) -> dict[str, _Tensor]:
    data, size = headers.read_header(path)
    errors: list[str] = []
    names = headers.check_header(data, size, errors)
    if errors:
        raise ValueError(errors[0])
    start = path.stat().st_size - size
    found = {}
    for name in names:
        lo, hi = data[name]["data_offsets"]
        found[name] = _Tensor(
            path, data[name]["dtype"], tuple(data[name]["shape"]), start + lo, hi - lo
        )
    return found


def is_twin(name: str, bound: str) -> bool:
    """Whether a tensor's name says it is another copy of a quantized weight: the same path
    with one more part ("mlp.up_proj.parent.weight"), or one part with a suffix or prefix
    added ("mlp.up_proj_orig.weight"). Siblings such as gate_proj are not copies."""
    a, b = name.split("."), bound.split(".")
    if len(a) == len(b) + 1:
        return any(a[:i] + a[i + 1 :] == b for i in range(len(a)))
    if len(a) != len(b):
        return False
    pairs = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
    if len(pairs) != 1:
        return False
    long, short = pairs[0]
    extra = long.removeprefix(short) if long.startswith(short) else long.removesuffix(short)
    return extra != long and any(c.isalpha() for c in extra)
