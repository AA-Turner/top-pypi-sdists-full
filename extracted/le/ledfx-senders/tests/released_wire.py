"""What the senders put on the wire, as digests that two versions can compare.

tests/fixtures/released/0.9.1.json comes from the released 0.9.1 wheel: install it in
an environment of its own, and run this file with that environment's Python.
"""

import hashlib
import json
from collections.abc import Iterator
from itertools import product
from uuid import UUID

import numpy as np
from numpy.typing import NDArray

from ledfx_senders import ArtNetSender, DDPSender, E131Sender, UDPRealtimeSender
from ledfx_senders.e131 import ChannelLayout, E131Destinations

RECEIVER = "192.0.2.10"
DTYPES = ("uint8", "float32", "float64", "int16", "float16")
ART_NET_SEQUENCE = 12


def frames(pixels: int, dtype: str) -> list[NDArray[np.generic]]:
    """Three frames: all levels, the same again, and one with a few LEDs changed."""
    levels = np.arange(pixels * 3) * 37 % 256
    if dtype.startswith("float"):
        levels = levels * 0.997 + 0.3
    first = levels.reshape(pixels, 3).astype(dtype)
    third = first.copy()
    third[:: max(1, pixels // 3)] = 7
    return [first, first, third]


def digest(packets: list[tuple[bytes, str]], *, numbered: bool = True) -> str:
    """One digest of every packet and its address; numbered=False leaves out Art-Net's
    sequence numbers."""
    result = hashlib.sha256()
    for packet, destination in packets:
        if not numbered:
            packet = packet[:ART_NET_SEQUENCE] + b"\0" + packet[ART_NET_SEQUENCE + 1 :]
        result.update(f"{destination} {len(packet)} ".encode() + packet)
    return result.hexdigest()


def art_net() -> Iterator[tuple[str, str]]:
    layouts = [
        # pixels, universe, packet size, even, first channel, LEDs each, before, after
        (1, 0, 510, True, 1, 0, b"", b""),
        (170, 3, 510, True, 1, 0, b"", b""),
        (171, 254, 512, True, 1, 0, b"", b""),
        (1000, 32000, 510, True, 9, 0, b"\xff\x80", b"\x40"),
        (13, 1, 1, True, 1, 0, b"", b""),
        (13, 1, 1, False, 1, 0, b"", b""),
        (400, 7, 511, True, 512, 7, b"\xff\x80", b"\x40"),
        (400, 7, 511, False, 512, 7, b"", b"\x40"),
        (60, 2, 512, True, 100, 1, b"\x01\x02\x03\x04\x05\x06\x07", b"\x08\x09"),
    ]
    colors = [
        ("RGB", "None"),
        ("GRB", "None"),
        ("RGB", "Zero"),
        ("BGR", "Brighter"),
        ("BRG", "Accurate"),
    ]
    for (number, layout), (order, white), dtype in product(
        enumerate(layouts), colors, DTYPES
    ):
        pixels, universe, size, even, start, group, before, after = layout
        sender = ArtNetSender._test_sender(
            destination=RECEIVER,
            port=6454,
            universe=universe,
            packet_size=size,
            even_packet_size=even,
            dmx_start_address=start,
            pixel_count=pixels,
            pixels_per_device=group,
            pre_amble=before,
            post_amble=after,
            rgb_order=order,
            white_mode=white,
            broadcast=False,
            mode="capture",
        )
        for frame in frames(pixels, dtype):
            sender.send(frame)
        sender.close()
        yield (
            f"art-net layout {number} {order} {white} {dtype}",
            digest(sender._engine.captures(), numbered=False),
        )


def ddp() -> Iterator[tuple[str, str]]:
    for pixels, identifier, dtype in product((1, 480, 481, 1500), (1, 249), DTYPES):
        sender = DDPSender._test_sender(
            pixels * 3,
            destination=RECEIVER,
            destination_id=identifier,
            mode="capture",
        )
        for frame in frames(pixels, dtype):
            sender.send(frame)
        yield (
            f"ddp {pixels} to {identifier} {dtype}",
            digest(sender._engine.captures()),
        )
    # Channels need not be whole LEDs.
    sender = DDPSender._test_sender(1444, destination=RECEIVER, mode="capture")
    sender.send(bytes(range(256)) * 5 + bytes(164))
    yield "ddp 1444 channels", digest(sender._engine.captures())


def udp_realtime() -> Iterator[tuple[str, str]]:
    for pixels, packet_type, minimise, dtype in product(
        (1, 200, 364, 365, 1000),
        (
            "DRGB",
            "WARLS",
            "DRGBW",
            "DNRGB",
            "adaptive_smallest",
            "RGB (HyperHDR)",
        ),
        (True, False),
        DTYPES,
    ):
        sender = UDPRealtimeSender._test_sender(
            destination=RECEIVER,
            pixel_count=pixels,
            packet_type=packet_type,
            timeout=2,
            minimise_traffic=minimise,
            mode="capture",
        )
        for now, frame in enumerate([*frames(pixels, dtype), bytes(pixels * 3)]):
            sender.send(frame, now * 0.7)
        yield (
            f"realtime {pixels} {packet_type} minimise={minimise} {dtype}",
            digest(sender._engine.captures()),
        )


def e131() -> Iterator[tuple[str, str]]:
    destinations = {
        "unicast": E131Destinations.unicast(RECEIVER),
        "broadcast": E131Destinations.broadcast("192.0.2.255", 6000),
        "multicast": E131Destinations.multicast(),
    }
    layouts = [
        # pixels, universe, universe size, channels to skip
        (1, 1, 510, 0),
        (171, 63000, 510, 0),
        (171, 5, 512, 7),
        (20, 9, 1, 2),
        (300, 2, 100, 250),
    ]
    for (name, to), layout, dtype in product(destinations.items(), layouts, DTYPES):
        pixels, universe, size, offset = layout
        sender = E131Sender._test_sender(
            ChannelLayout(pixels * 3, universe, size, offset),
            to,
            source_name="LedFx",
            priority=101,
            cid=UUID(int=0x1234),
            mode="capture",
            clock=lambda: 0.0,
        )
        for frame in frames(pixels, dtype):
            sender.send(frame)
        sender.service(0.5)
        sender.service(1.5)
        sender.close()
        yield f"e1.31 {name} {layout} {dtype}", digest(sender._engine.captures())
    # Channels need not be whole LEDs.
    sender = E131Sender._test_sender(
        ChannelLayout(514),
        destinations["unicast"],
        source_name="LedFx",
        cid=UUID(int=0x1234),
        mode="capture",
        clock=lambda: 0.0,
    )
    sender.send(bytes(range(256)) * 2 + b"\x01\x02")
    sender.close(False)
    yield "e1.31 514 channels", digest(sender._engine.captures())


def digests() -> dict[str, str]:
    return dict([*art_net(), *ddp(), *udp_realtime(), *e131()])


if __name__ == "__main__":
    print(json.dumps(digests(), indent=1))
