"""Owned frame buffers and explicit E1.31 channel conversion policy."""

from dataclasses import dataclass, field
from typing import cast

import numpy as np
from numpy.typing import NDArray

from ledfx_senders import _native as _e131
from ledfx_senders._validation import _color, _placed_channels, _placement
from ledfx_senders.e131_packet import data_template
from ledfx_senders.frames import Frame

__all__ = ["ChannelLayout", "Frame", "PacketBanks", "normalize_frame"]


@dataclass(frozen=True)
class ChannelLayout:
    """The channels of one light, and what it wants in them.

    channel_count is the size of a frame, and channel_offset how many channels of the
    first universe come before the light. The other settings are those of ArtNetSender:
    pre_amble and post_amble stand before and after each pixels_per_device LEDs, or all
    of them with 0. An incomplete last group of LEDs is left out. These, rgb_order and
    white_mode count in LEDs, so a frame has three channels for each: red, green, blue.

    spans has the runs of a frame's bytes, in the color order and with white: which of
    the universes, the first byte, the slot it goes to, and how many bytes.
    """

    channel_count: int
    universe: int = 1
    universe_size: int = 510
    channel_offset: int = 0
    pixels_per_device: int = 0
    pre_amble: bytes = b""
    post_amble: bytes = b""
    rgb_order: str = "RGB"
    white_mode: str = "None"
    universes: tuple[int, ...] = field(init=False)
    spans: tuple[tuple[int, int, int, int], ...] = field(init=False)

    def __post_init__(self) -> None:
        for name in ("channel_count", "universe", "universe_size", "channel_offset"):
            if type(getattr(self, name)) is not int:
                raise TypeError(f"{name} must be an integer")
        if self.channel_count < 1 or self.channel_offset < 0:
            raise ValueError("channel_count must be positive and offset nonnegative")
        if not 1 <= self.universe_size <= 512 or not 1 <= self.universe <= 63999:
            raise ValueError("invalid universe or universe_size")
        _placement(self.pixels_per_device, self.pre_amble, self.post_amble)
        _color(self.rgb_order, self.white_mode)
        by_led = self.pixels_per_device or self.rgb_order != "RGB"
        if (by_led or self.white_mode != "None") and self.channel_count % 3:
            raise ValueError("channel_count must be three channels for each LED")
        last = (self.channel_positions.stop - 1) // self.universe_size
        if last > 63999:
            raise ValueError("layout exceeds E1.31 universe range")
        spans = _e131.channel_spans(
            self.channel_count,
            self.rgb_order,
            self.white_mode,
            min(self.pixels_per_device, self.channel_count),
            self.channel_offset,
            self.universe_size,
            self.pre_amble,
            self.post_amble,
        )
        object.__setattr__(self, "universes", tuple(range(self.universe, last + 1)))
        object.__setattr__(self, "spans", tuple(spans))

    @property
    def channel_positions(self) -> range:
        """All channels of the light, counted from the first one of universe 0."""
        first = self.universe * self.universe_size + self.channel_offset
        if self.channel_count % 3:
            placed = len(self.pre_amble) + self.channel_count + len(self.post_amble)
        else:
            placed = _placed_channels(
                self.channel_count // 3,
                self.pixels_per_device,
                self.pre_amble,
                self.post_amble,
                self.white_mode,
            )
        return range(first, first + placed)


def normalize_frame(frame: Frame, channel_count: int) -> Frame:
    """Validate uncommon formats before narrowing; common buffers pass through.

    Float levels must be finite and strictly between -1 and 256, and truncate
    toward zero. Callers must not mutate input until the native copy returns.
    """
    if isinstance(frame, (bytes, bytearray, memoryview)):
        try:
            view = memoryview(frame)
            if not view.c_contiguous or view.format != "B" or view.itemsize != 1:
                raise ValueError("frame must be a contiguous unsigned-byte buffer")
            if view.nbytes != channel_count:
                raise ValueError("wrong channel count")
        except (ValueError, TypeError) as exc:
            raise ValueError("invalid byte buffer") from exc
        return frame
    if not isinstance(frame, np.ndarray):
        raise TypeError("frame must be an ndarray or byte buffer")
    if frame.size != channel_count:
        raise ValueError("wrong channel count")
    dtype = frame.dtype
    if dtype.kind not in "buif":
        raise ValueError("unsupported channel dtype")
    # Dtype equality is not buffer-format identity: on some platforms
    # longdouble equals float64 but exports PEP 3118 'g', not native f64 'd'.
    if dtype.isnative and dtype.char in ("B", "f", "d"):
        return (
            frame
            if frame.flags.c_contiguous and frame.flags.aligned
            else np.require(frame, requirements=["C", "A"])
        )
    numeric = cast(NDArray[np.number | np.bool_], frame)
    if dtype.kind == "f":
        valid = np.isfinite(numeric) & (numeric > -1) & (numeric < 256)
    else:
        valid = (numeric >= 0) & (numeric <= 255)
    if not np.all(valid):
        raise ValueError("channels must be finite and strictly between -1 and 256")
    return np.ascontiguousarray(frame, dtype=np.uint8)


class PacketBanks:
    """Setup facade; native storage is exposed for the subsequent sender engine."""

    def __init__(self, layout: ChannelLayout, *, fill: int = 0) -> None:
        self.layout = layout
        templates = []
        for universe in layout.universes:
            packet = data_template(
                universe,
                cid=bytes(16),
                source_name="LedFx",
                priority=100,
                sync_universe=0,
            )
            packet[126:] = bytes([fill]) * 512
            templates.append(bytes(packet))
        self.native = _e131.PacketBanks(templates, layout.spans, layout.channel_count)

    def update(self, frame: Frame) -> None:
        self.native.update(normalize_frame(frame, self.layout.channel_count))

    def snapshot(self) -> tuple[bytes, ...]:
        return self.native.snapshot()

    def capacities(self) -> tuple[int, ...]:
        return tuple(self.native.capacities())
