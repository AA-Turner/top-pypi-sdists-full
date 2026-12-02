# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine-agnostic specifications for per-layer latent cache streams."

from __future__ import annotations

import enum
from dataclasses import dataclass, field


class StreamKind(enum.Enum):
    RING = "ring"
    APPEND = "append"


def _cdiv(a: int, b: int) -> int:
    return -(-a // b)


@dataclass(frozen=True)
class StreamSpec:
    name: str
    kind: StreamKind
    #: Any object with ``slot_bytes`` (``LatentSlotLayout`` / ``TrainedLatent``).
    layout: object
    #: RING: the window length. APPEND: tokens per entry.
    window: int = 0
    ratio: int = 1
    #: Layer whose storage this layer reads; ``None`` = this layer owns it.
    source: int | None = None

    def __post_init__(self) -> None:
        if self.kind is StreamKind.RING and self.window <= 0:
            raise ValueError(f"StreamSpec {self.name}: a RING stream needs window > 0")
        if self.kind is StreamKind.APPEND and self.ratio <= 0:
            raise ValueError(f"StreamSpec {self.name}: an APPEND stream needs ratio > 0")

    @property
    def owned(self) -> bool:
        return self.source is None

    def rows(self, context: int) -> int:
        """Entries a request at ``context`` tokens holds."""
        if self.kind is StreamKind.RING:
            return min(self.window, context) if context else 0
        return context // self.ratio

    def capacity(self, max_context: int) -> int:
        """Rows to reserve per slot for ``max_context`` tokens."""
        if self.kind is StreamKind.RING:
            return self.window
        return _cdiv(max_context, self.ratio)

    @property
    def slot_bytes(self) -> int:
        return int(self.layout.slot_bytes)


@dataclass(frozen=True)
class PartialGroupSpec:
    "Specification for partial-group state feeding a stream."

    stream: str
    span: int
    width: int

    @property
    def bytes(self) -> int:
        return 2 * 4 * self.span * self.width


@dataclass(frozen=True)
class LayerStreams:
    layer: int
    streams: tuple[StreamSpec, ...]
    partials: tuple[PartialGroupSpec, ...] = field(default=())

    def __post_init__(self) -> None:
        names = [s.name for s in self.streams]
        if len(set(names)) != len(names):
            raise ValueError(f"LayerStreams {self.layer}: duplicate stream names {names}")
        for p in self.partials:
            stream = self.stream(p.stream)
            if not stream.owned:
                raise ValueError(
                    f"LayerStreams {self.layer}: partial state for {p.stream}, which this "
                    f"layer does not own (source {stream.source})"
                )
        for s in self.streams:
            if s.source is not None and s.source >= self.layer:
                raise ValueError(
                    f"LayerStreams {self.layer}: {s.name} reads layer {s.source}, which is not "
                    f"an earlier layer"
                )

    def stream(self, name: str) -> StreamSpec:
        for s in self.streams:
            if s.name == name:
                return s
        raise KeyError(f"layer {self.layer} has no stream {name!r}")

    def owned_bytes_per_slot(self, max_context: int) -> int:
        """Bytes this layer itself stores per slot at ``max_context`` (aliases excluded)."""
        return sum(s.capacity(max_context) * s.slot_bytes for s in self.streams if s.owned) + sum(
            p.bytes for p in self.partials
        )


def validate_stream_sets(layers: list[LayerStreams]) -> None:
    """Every alias names an earlier layer that owns a stream of the same name and format."""
    by_layer = {ls.layer: ls for ls in layers}
    for ls in layers:
        for s in ls.streams:
            if s.source is None:
                continue
            owner = by_layer.get(s.source)
            if owner is None:
                raise ValueError(f"layer {ls.layer}: {s.name} source {s.source} has no streams")
            o = owner.stream(s.name)
            if not o.owned:
                raise ValueError(
                    f"layer {ls.layer}: {s.name} source {s.source} does not own it either"
                )
            if (o.kind, o.window, o.ratio, o.slot_bytes) != (
                s.kind,
                s.window,
                s.ratio,
                s.slot_bytes,
            ):
                raise ValueError(
                    f"layer {ls.layer}: {s.name} disagrees with its source layer {s.source}"
                )


__all__ = [
    "LayerStreams",
    "PartialGroupSpec",
    "StreamKind",
    "StreamSpec",
    "validate_stream_sets",
]
