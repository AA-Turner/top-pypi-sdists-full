"""Base-independent checks of kept weights in the read-only worker."""

from __future__ import annotations

import hashlib
import math
import re
import statistics
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from lazaret_ml.formats import gguf_file, headers, modelopt, onnx_file
from lazaret_ml.formats.tensors import TensorError
from lazaret_ml.tensor_findings import (
    COPY_COSINE,
    FAILS,
    MIN_ELEMENTS,
    MIN_LAYERS,
    MIN_SCALES,
    MIN_TEXT,
    MIN_WIDTH,
    PEAK_GAP,
    PEAK_KIN,
    PEAK_LIMIT,
    PEAK_TOP,
    RMS_LIMIT,
    SCALE_ALPHABET,
    SCALE_PRODUCT_LIMIT,
    SPREAD_LIMIT,
    TEXT_RUN,
    WHOLE_BLOCKS,
    Code,
    Location,
    TensorFinding,
)
from lazaret_ml.worker import divergence, gguf_values, modelopt_values, weightdiff

MAX_EXAMPLES = 200
MAX_MATRICES = 100_000
LAYER = re.compile(r"\b(layers|layer|blocks|block|blk|h)\.([0-9]+)\.")
# Config-derived constant buffers (rotary tables, attention masks) can legitimately
# hold non-finite values: GPT-NeoX stores its attention mask as a -inf `masked_bias`.
# They are computed from the config, not trained. Kept in step with the same list in
# steps/weight_diff.py, which ignores these buffers in the weight diff.
BUFFER = re.compile(r"(^|\.)(inv_freq|rotary_emb\.[^.]+|rotary_pos_emb\.[^.]+|masked_bias)$")


@dataclass(frozen=True)
class Peak:
    """The largest weights of a matrix whose peak is at least PEAK_LIMIT times its RMS."""

    # The peak divided by the smallest of the PEAK_TOP largest weights. Unlike the RMS, a
    # few planted values cannot move that one, however large they are.
    size: float
    apart: bool
    # (axis, index) pairs that every value standing apart shares, or the peak alone when
    # none does. Only axes wide enough to be a model's channels.
    channels: frozenset[tuple[int, int]]


@dataclass(frozen=True)
class Matrix:
    location: Location
    dtype: str
    digest: bytes
    log_rms: float
    peak: Peak | None = None


def _add(
    rows: list[TensorFinding],
    location: Location,
    code: Code,
    observed: float | str,
    threshold: float | str,
    peer: Location | None = None,
) -> None:
    if len(rows) >= MAX_EXAMPLES:
        raise TensorError("tensor finding limit exceeded")
    rows.append(
        TensorFinding(
            path=location.path,
            tensor=location.tensor,
            code=code,
            severity="failed" if code in FAILS else "warning",
            observed=observed,
            threshold=threshold,
            peer=peer,
        )
    )


def _is_mask(chunk: np.ndarray[Any, Any]) -> bool:
    """Whether every value is 0 or -inf, the shape of a config-derived attention mask. A
    non-zero finite value, a NaN, or a +inf all make it not mask-like."""
    return bool(np.all((chunk == 0) | np.isneginf(chunk)))


@dataclass
class _Largest:
    """The PEAK_TOP largest magnitudes so far, in ascending order, and where they are."""

    values: np.ndarray[Any, Any]
    places: np.ndarray[Any, Any]
    seen: int = 0

    def add(self, chunk: np.ndarray[Any, Any]) -> None:
        values = np.abs(chunk).ravel()
        start, self.seen = self.seen, self.seen + values.size
        if self.values.size == PEAK_TOP:
            places = np.flatnonzero(values > self.values[0])
        elif values.size > PEAK_TOP:
            places = np.argpartition(values, values.size - PEAK_TOP)[-PEAK_TOP:]
        else:
            places = np.arange(values.size)
        if not places.size:
            return
        merged = np.concatenate([self.values, values[places].astype(np.float64)])
        where = np.concatenate([self.places, places + start])
        order = np.argsort(merged, kind="stable")[-PEAK_TOP:]
        self.values, self.places = merged[order], where[order]

    def peak(self, shape: tuple[int, ...]) -> Peak:
        """Whether a few values are far above all the others, not the top of a long tail,
        and the channels those few share."""
        gaps = np.flatnonzero(self.values[1:] / PEAK_GAP >= self.values[:-1])
        first = int(gaps[0]) + 1 if gaps.size else self.values.size - 1
        axes = np.unravel_index(self.places[first:], shape)
        shared = frozenset(
            (axis, int(index[0]))
            for axis, index in enumerate(axes)
            if shape[axis] >= MIN_WIDTH and np.all(index == index[0])
        )
        low, high = float(self.values[0]), float(self.values[-1])
        with np.errstate(over="ignore"):
            size = float(np.float64(high) / low) if low else math.inf
        return Peak(size, bool(gaps.size), shared)


_PRINTABLE = re.compile(rb"[\x20-\x7e\t\r\n]+")
_PRINTABLE_BYTE = np.array([_PRINTABLE.fullmatch(bytes([b])) is not None for b in range(256)])


def _varied(windows: np.ndarray[Any, np.dtype[np.uint8]], size: int) -> bool:
    """Whether some row of bytes varies at every byte position of a ``size`` byte value."""
    ok = np.ones(len(windows), dtype=bool)
    for lane in range(size):
        values = np.sort(windows[:, lane::size], axis=1)
        distinct = 1 + np.count_nonzero(values[:, 1:] != values[:, :-1], axis=1)
        ok &= distinct >= max(2, values.shape[1] // 4 + 1)
    return bool(ok.any())


class _Text:
    """The longest readable text among a tensor's stored bytes, read in chunks. ``size`` is
    the bytes of one value."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.found = 0
        self._tail = b""
        self._whole: bytes | None = b""

    def update(self, raw: bytes) -> None:
        if self._whole is not None:
            self._whole = self._whole + raw if len(self._whole) + len(raw) <= 4096 else None
        data = self._tail + raw
        self._tail = data[-(TEXT_RUN - 1) :]
        # Any run of TEXT_RUN bytes covers this many bytes in a row of every fourth one.
        hits = _PRINTABLE_BYTE[np.frombuffer(data, dtype=np.uint8)[::4]]
        step = 1
        while step < TEXT_RUN // 4 and hits.size > step:
            hits = hits[:-step] & hits[step:]
            step *= 2
        if step < TEXT_RUN // 4:
            return
        end = 0
        for place in np.flatnonzero(hits):
            at = int(place) * 4
            if at < end:
                continue
            start = at
            while start and _PRINTABLE_BYTE[data[start - 1]]:
                start -= 1
            match = _PRINTABLE.match(data, start)
            if match is None:
                continue
            end = match.end()
            if end - start >= TEXT_RUN:
                self._keep(match[0])

    def _keep(self, text: bytes) -> None:
        if len(text) <= self.found:
            return
        data = np.frombuffer(text, dtype=np.uint8)
        width = min(TEXT_RUN, len(data))
        for start in {0, width // 2, len(data) % width}:
            rows = data[start : start + (len(data) - start) // width * width].reshape(-1, width)
            if len(rows) and _varied(rows, self.size):
                self.found = len(text)
                return

    def length(self) -> int:
        """Bytes of text, or 0. A short tensor has to be text from end to end."""
        text = (self._whole or b"").rstrip(b"\0")
        if len(text) >= MIN_TEXT and _PRINTABLE.fullmatch(text):
            self._keep(text)
        return self.found


def _inspect(
    entry: weightdiff.Entry,
    location: Location,
    compare: bool,
    rows: list[TensorFinding],
    layer: modelopt.Linear | None = None,
) -> Matrix | None:
    count = math.prod(entry.shape)
    matrix = len(entry.shape) >= 2 and count >= MIN_ELEMENTS
    digest = hashlib.sha256()
    low, high = math.inf, -math.inf
    peak = squares = 0.0
    largest = _Largest(np.empty(0, dtype=np.float64), np.empty(0, dtype=np.int64))
    update = digest.update if compare and matrix else None
    text = _Text(weightdiff.FLOATS.get(entry.dtype, 1))
    if layer is not None:
        _scales(layer, location, rows)
        chunks = modelopt_values.chunks(layer, update)
    elif entry.dtype in modelopt_values.F8:
        chunks = modelopt_values.raw_chunks(entry, update)
    elif entry.dtype in gguf_values.QUANTS:
        chunks = gguf_values.chunks(entry, update)
    else:

        def read(raw: bytes) -> None:
            text.update(raw)
            if update is not None:
                update(raw)

        chunks = weightdiff.float_chunks(entry, update=read)
    buffer = bool(location.tensor and BUFFER.search(location.tensor))
    mask_so_far = True  # every value of this buffer seen so far is 0 or -inf
    for chunk in chunks:
        finite = np.isfinite(chunk)
        if not finite.all():
            # A config-derived mask buffer (GPT-NeoX stores its attention mask as 0 and
            # -inf under a `masked_bias` name) is exempt only when every value really is 0
            # or -inf. Reading the rest means a payload cannot hide behind a leading -inf:
            # any other value leaves it a non-finite tensor that fails, not a silent skip.
            if text.length():
                _add(rows, location, "readable_text", float(text.length()), MIN_TEXT)
            if (
                buffer
                and mask_so_far
                and _is_mask(chunk)
                and all(_is_mask(rest) for rest in chunks)
            ):
                return None
            bad = float(chunk[int(np.argmin(finite))])
            value = "NaN" if math.isnan(bad) else ("+infinity" if bad > 0 else "-infinity")
            _add(rows, location, "nonfinite", value, "finite")
            return None
        if buffer and mask_so_far:
            mask_so_far = bool(np.all(chunk == 0))
        if not matrix:
            continue
        lo, hi = float(np.min(chunk)), float(np.max(chunk))
        low, high = min(low, lo), max(high, hi)
        largest.add(chunk)
        # Scale before squaring, including when the largest value arrives late.
        scale = max(abs(lo), abs(hi))
        if scale > peak:
            squares *= (peak / scale) ** 2
            peak = scale
        if scale:
            chunk /= peak
            squares += float(np.sum(np.square(chunk)))
    if text.length():
        _add(rows, location, "readable_text", float(text.length()), MIN_TEXT)
    if not matrix:
        return None
    if low == high:
        _add(rows, location, "all_zero" if high == 0 else "constant", high, MIN_ELEMENTS)
        return None
    # Divide first: the difference of two large values of opposite sign may overflow.
    spread = high / peak - low / peak
    if 0 < spread < SPREAD_LIMIT:
        _add(rows, location, "near_constant", spread, SPREAD_LIMIT)
    ratio = math.sqrt(count / squares)
    top = None
    if ratio >= PEAK_LIMIT:
        # GGUF lists the dimension that varies fastest first.
        shape = entry.shape[::-1] if location.path.endswith(".gguf") else entry.shape
        top = largest.peak(shape)
        if top.apart:  # _channel_peaks may take it back
            _add(rows, location, "peak_rms", ratio, PEAK_LIMIT)
    if not compare:
        return None
    log_rms = math.log(peak) - math.log(ratio)
    return Matrix(location, entry.dtype, digest.digest(), log_rms, top)


def _scales(layer: modelopt.Linear, location: Location, rows: list[TensorFinding]) -> None:
    """What a quantized weight's scales hide or do, whatever its values look like."""
    facts = modelopt_values.scale_facts(layer)
    if facts.hidden:
        _add(rows, location, "zero_scale", float(facts.hidden), 0.0)
    if facts.count >= MIN_SCALES and facts.distinct <= SCALE_ALPHABET:
        _add(rows, location, "scale_alphabet", float(facts.distinct), float(SCALE_ALPHABET))
    # A product that is not finite shows up in the decoded values, as a failure.
    if math.isfinite(facts.top) and facts.top > SCALE_PRODUCT_LIMIT:
        _add(rows, location, "scale_product", facts.top, SCALE_PRODUCT_LIMIT)


def _twins(
    floats: list[tuple[Path, str, Location, tuple[int, ...]]],
    quantized: list[tuple[Path, str, Location, tuple[int, ...]]],
    rows: list[TensorFinding],
) -> None:
    """Full precision copies left beside a quantized weight. A loader reads one of the two,
    so nothing else would notice what the other holds."""
    by_shape: dict[tuple[Path, tuple[int, ...]], list[tuple[str, Location]]] = defaultdict(list)
    for scope, name, location, shape in floats:
        by_shape[scope, shape].append((name, location))
    for scope, name, location, shape in quantized:
        for other, where in by_shape.get((scope, shape), []):
            if modelopt.is_twin(other, name):
                _add(rows, where, "quant_twin", "full precision", "one copy", location)


def _channel_peaks(group: list[Matrix], rows: list[TensorFinding]) -> None:
    """Take back the peak findings that a sibling layer explains.

    Many trained models have one channel with very large weights in several layers. In some
    of them the values fall off step by step, in others only the largest is left. So a peak
    that stands apart is ordinary when everything that stands apart is in one channel, and
    another layer has a peak in that channel that does fall off and is of similar size."""
    peaks = [(m.location, m.peak) for m in group if m.peak is not None]
    explained = {
        location
        for location, peak in peaks
        if peak.apart
        and any(
            not other.apart
            and peak.channels & other.channels
            and math.isfinite(peak.size)
            and peak.size <= PEAK_KIN * other.size
            for _, other in peaks
        )
    }
    if explained:
        rows[:] = [
            r
            for r in rows
            if r.code != "peak_rms" or Location(path=r.path, tensor=r.tensor) not in explained
        ]


def _compare(group: list[Matrix], rows: list[TensorFinding]) -> None:
    # Header validation returns a set. Pick the same reference on every rescan.
    group.sort(key=lambda item: (item.location.path, item.location.tensor))
    seen: dict[tuple[str, bytes], Location] = {}
    for item in group:
        key = item.dtype, item.digest
        if key in seen:
            _add(rows, item.location, "duplicate", "identical", "exact match", seen[key])
        else:
            seen[key] = item.location
    if len(group) < MIN_LAYERS:
        return
    median = statistics.median(m.log_rms for m in group)
    dtype, count = Counter(m.dtype for m in group).most_common(1)[0]
    for item in group:
        # Stay in log space even when the ratio exceeds float64 range.
        distance = (item.log_rms - median) / math.log(2)
        if abs(distance) > math.log2(RMS_LIMIT):
            _add(rows, item.location, "layer_rms", distance, math.log2(RMS_LIMIT))
        if count > len(group) // 2 and item.dtype != dtype:
            _add(rows, item.location, "minority_dtype", item.dtype, dtype)


def _entries(
    root: Path, path: str, external: list[str]
) -> Iterator[tuple[str, str, weightdiff.Entry | None, bool]]:
    """Use graph positions for unnamed constants and repeated names in subgraphs."""
    if path.endswith(".gguf"):
        for label, name, entry in gguf_values.entries(root, path):
            yield label, name, entry, not entry.nbytes
    elif path.endswith(".onnx"):
        for tensor in weightdiff.onnx_tensors(root, path, external):
            top = tensor.where.startswith("graph/initializer[")
            yield (
                tensor.key,
                tensor.name if top else "",
                weightdiff.onnx_entry(root, path, tensor),
                0 in tensor.dims,
            )
    else:
        for name, entry in weightdiff.index(root, [path]).items():
            yield name, name, entry, not entry.nbytes


def scan(
    root: Path, files: list[str], external: list[str] | None = None, profile: str | None = None
) -> dict[str, Any]:
    """Scan each file separately so independent submodels may repeat tensor names."""
    rows: list[TensorFinding] = []
    coverage: dict[str, list[int]] = {}
    skips: dict[str, Counter[str]] = {}
    groups: dict[tuple[Path, str, tuple[int, ...]], list[Matrix]] = defaultdict(list)
    layers: set[tuple[Path, str]] = set()
    matrices = 0
    try:
        shards = [p for p in files if p.endswith(".safetensors")]
        if profile:
            modelopt.layers(root, shards, profile)  # raises unless the layout is as selected
        bound = modelopt.bind(root, shards)
        block_scales = bound.block_scales()
        floats: list[tuple[Path, str, Location, tuple[int, ...]]] = []
        quantized: list[tuple[Path, str, Location, tuple[int, ...]]] = []
        for path in sorted(files):
            source = (root / path).resolve() if path.endswith(".safetensors") else None
            checked = 0
            reasons: Counter[str] = Counter()
            # Shards share a namespace. Independent ONNX and GGUF exports never do.
            scope = Path(path) if path.endswith((".onnx", ".gguf")) else Path(path).parent
            for label_name, name, entry, empty in _entries(root, path, external or []):
                location = Location(path=path, tensor=label_name)
                seam = bound.seams.get((source, name)) if source else None
                if seam:
                    checked += 1
                    _add(rows, location, "block_seam", seam, WHOLE_BLOCKS)
                    continue
                layer = bound.layers.get((source, name)) if source else None
                used = bool(source and entry and (source, entry.offset) in block_scales)
                if layer and entry is not None:
                    height, width = entry.shape
                    if layer.global_scale is not None:
                        entry = replace(entry, dtype="NVFP4", shape=(height, 2 * width))
                    else:
                        entry = replace(entry, dtype="FP8")
                if (
                    entry is None
                    or used
                    or (
                        layer is None
                        and entry.dtype not in modelopt_values.F8
                        and entry.dtype not in weightdiff.FLOATS
                        and entry.dtype not in gguf_values.QUANTS
                    )
                    or not entry.nbytes
                ):
                    if empty:
                        reasons["empty"] += 1
                    elif used:  # read along with the weight it scales
                        reasons["block_scale"] += 1
                    else:
                        reasons["unsupported_dtype"] += 1
                    continue
                checked += 1
                if source and layer is not None:
                    quantized.append((scope, name, location, entry.shape))
                elif source and len(entry.shape) >= 2 and entry.dtype in weightdiff.FLOATS:
                    floats.append((scope, name, location, entry.shape))
                role, matched = LAYER.subn(r"\1.#.", name, count=1)
                result = _inspect(entry, location, bool(matched), rows, layer)
                if result:
                    # Two exports of the same layer are not sibling layers.
                    identity = scope, name
                    if identity in layers:
                        continue
                    layers.add(identity)
                    matrices += 1
                    if matrices > MAX_MATRICES:
                        raise TensorError("too many comparable matrices")
                    groups[scope, role, entry.shape].append(result)
            coverage[path] = [checked, reasons.total()]
            if reasons:
                skips[path] = reasons
        _twins(floats, quantized, rows)
        for path, tensor, other, name, cosine in divergence.compare(root, files):
            _add(
                rows,
                Location(path=path, tensor=tensor),
                "divergence",
                cosine,
                COPY_COSINE,
                Location(path=other, tensor=name),
            )
        for group in groups.values():
            _channel_peaks(group, rows)
            _compare(group, rows)
        rows.sort(key=lambda r: (r.severity, r.path, r.tensor, r.code))
        problems = [r.message() for r in rows if r.severity == "failed"]
        warnings = [r.message() for r in rows if r.severity == "warning"]
        evidence = [r.model_dump() for r in rows]
    except (
        OSError,
        ValueError,
        gguf_file.GgufError,
        headers.HeaderError,
        onnx_file.OnnxError,
        TensorError,
    ) as exc:
        return {"ok": False, "error": str(exc)[:300]}
    return {
        "ok": True,
        "coverage": coverage,
        "skip_reasons": skips,
        "problems": problems,
        "warnings": warnings,
        "tensor_findings": evidence,
    }
