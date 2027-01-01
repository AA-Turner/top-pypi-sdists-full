"""The color order and the white LEDs, which Art-Net, DDP and UDP realtime share."""

from itertools import product

import numpy as np
import pytest
from numpy.typing import NDArray

from ledfx_senders import ArtNetSender, DDPSender, UDPRealtimeSender

ORDERS = ("RGB", "RBG", "GRB", "GBR", "BRG", "BGR")
WHITES = ("None", "Zero", "Brighter", "Accurate")
DTYPES = ("uint8", "float32", "float64", "int16", "float16", "longdouble")


def expected(frame: NDArray[np.generic], order: str, white: str) -> bytes:
    """What goes out, one LED at a time, from the levels as whole numbers."""
    sent = bytearray()
    for led in frame:
        levels: dict[str, int] = {n: int(v) for n, v in zip("RGB", led, strict=True)}
        least = min(levels.values())
        taken = least if white == "Accurate" else 0
        sent += bytes(levels[name] - taken for name in order)
        if white != "None":
            sent.append(0 if white == "Zero" else least)
    return bytes(sent)


def frame_of(pixels: int, dtype: str) -> NDArray[np.generic]:
    levels = np.arange(pixels * 3).reshape(pixels, 3) * 71 % 256
    if dtype not in ("uint8", "int16"):
        levels = levels + 0.75
    return levels.astype(dtype)


def ddp(pixels: int, order: str, white: str) -> DDPSender:
    return DDPSender._test_sender(
        pixels * 3,
        destination="127.0.0.1",
        mode="capture",
        rgb_order=order,
        white_mode=white,
    )


def realtime(
    pixels: int, packet_type: str, order: str, white: str
) -> UDPRealtimeSender:
    return UDPRealtimeSender._test_sender(
        destination="127.0.0.1",
        pixel_count=pixels,
        packet_type=packet_type,
        timeout=2,
        minimise_traffic=True,
        rgb_order=order,
        white_mode=white,
        mode="capture",
    )


def sent(sender: DDPSender | UDPRealtimeSender | ArtNetSender) -> list[bytes]:
    return [packet for packet, _ in sender._engine.captures()]


@pytest.mark.parametrize("dtype", DTYPES)
@pytest.mark.parametrize("pixels", [1, 5, 360, 361, 480, 481, 1000])
def test_ddp_sends_the_colors_in_order_and_says_when_they_have_white(
    pixels: int, dtype: str
) -> None:
    frame = frame_of(pixels, dtype)
    for order, white in product(ORDERS, WHITES):
        sender = ddp(pixels, order, white)
        sender.send(frame)
        packets = sent(sender)
        assert b"".join(p[10:] for p in packets) == expected(frame, order, white)
        # 3waylabs.com/ddp: 0 0 TTT SSS, with TTT 1 for RGB and 3 for RGBW, and SSS 3
        # for eight bits. WLED calls them DDP_TYPE_RGB24 and DDP_TYPE_RGBW32.
        assert {p[2] for p in packets} == {0x0B if white == "None" else 0x1B}
        offsets = [int.from_bytes(p[4:8], "big") for p in packets]
        assert offsets == [i * 1440 for i in range(len(packets))]
        assert all(int.from_bytes(p[8:10], "big") == len(p) - 10 for p in packets)
        assert [p[0] for p in packets] == [0x40] * (len(packets) - 1) + [0x41]


def test_every_ddp_packet_has_whole_leds() -> None:
    for white, channels in (("None", 3), ("Zero", 4)):
        sender = ddp(1000, "RGB", white)
        sender.send(bytes(3000))
        assert all((len(p) - 10) % channels == 0 for p in sent(sender))


def test_ddp_wraps_before_it_takes_out_the_white() -> None:
    sender = ddp(2, "GRB", "Accurate")
    sender.send(np.array([[256.5, 300.0, 10.9], [-1.0, 5.0, 4.0]]))
    # 0, 44, 10 and 255, 5, 4
    assert sent(sender)[0][10:] == bytes([44, 0, 10, 0, 1, 251, 0, 4])


@pytest.mark.parametrize("dtype", DTYPES)
@pytest.mark.parametrize("pixels", [1, 5, 364])
def test_drgbw_sends_white(pixels: int, dtype: str) -> None:
    frame = frame_of(pixels, dtype)
    for order, white in product(ORDERS, WHITES):
        sender = realtime(pixels, "DRGBW", order, white)
        sender.send(frame, 0.0)
        # DRGBW always has a fourth channel: without white LEDs it is 0, as ever.
        channels = expected(frame, order, "Zero" if white == "None" else white)
        assert sent(sender) == [bytes([3, 2]) + channels]


@pytest.mark.parametrize("white", WHITES)
@pytest.mark.parametrize(
    "packet_type,pixels,header,first",
    [
        ("DRGB", 300, 2, b"\x02\x02"),
        ("DNRGB", 300, 4, b"\x04\x02\x00\x00"),
        ("RGB (HyperHDR)", 300, 0, b""),
        ("adaptive_smallest", 200, 2, b"\x02\x02"),
        ("DRGBW", 365, 2, b"\x02\x02"),
    ],
)
def test_a_packet_without_white_has_the_whole_color(
    packet_type: str, pixels: int, header: int, first: bytes, white: str
) -> None:
    frame = frame_of(pixels, "uint8")
    sender = realtime(pixels, packet_type, "BRG", white)
    sender.send(frame, 0.0)
    [packet] = sent(sender)
    assert packet[:header] == first
    assert packet[header:] == expected(frame, "BRG", "None")


def test_warls_sends_the_changed_leds_in_order() -> None:
    sender = realtime(4, "WARLS", "GRB", "Accurate")
    frame = np.zeros((4, 3), dtype=np.uint8)
    sender.send(frame, 0.0)
    frame[2] = (10, 20, 30)
    sender.send(frame, 0.1)
    assert sent(sender)[1] == bytes([1, 2, 2, 20, 10, 30])


def test_the_same_frame_is_still_left_out() -> None:
    sender = realtime(4, "DRGBW", "GRB", "Brighter")
    frame = frame_of(4, "float64")
    sender.send(frame, 0.0)
    sender.send(frame.copy(), 0.1)
    assert len(sent(sender)) == 1
    sender.send(frame, 1.5)
    assert sent(sender)[0] == sent(sender)[1]


def test_ddp_and_drgbw_light_an_led_as_art_net_does() -> None:
    frame = frame_of(100, "uint8")
    for order, white in product(ORDERS, WHITES[1:]):
        art_net = ArtNetSender._test_sender(
            destination="127.0.0.1",
            port=6454,
            universe=0,
            packet_size=512,
            even_packet_size=True,
            dmx_start_address=1,
            pixel_count=100,
            pixels_per_device=0,
            pre_amble=b"",
            post_amble=b"",
            rgb_order=order,
            white_mode=white,
            broadcast=False,
            mode="capture",
        )
        art_net.send(frame)
        by_ddp, by_drgbw = (
            ddp(100, order, white),
            realtime(100, "DRGBW", order, white),
        )
        by_ddp.send(frame)
        by_drgbw.send(frame, 0.0)
        channels = sent(art_net)[0][18 : 18 + 400]
        assert sent(by_ddp)[0][10:] == channels
        assert sent(by_drgbw)[0][2:] == channels


@pytest.mark.parametrize(
    "order,white,message",
    [("RGBW", "None", "invalid RGB order"), ("RGB", "none", "invalid white mode")],
)
def test_unknown_settings_are_refused(order: str, white: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        DDPSender(3, destination="127.0.0.1", rgb_order=order, white_mode=white)
    with pytest.raises(ValueError, match=message):
        UDPRealtimeSender(
            destination="127.0.0.1",
            pixel_count=1,
            packet_type="DRGBW",
            timeout=1,
            minimise_traffic=True,
            rgb_order=order,
            white_mode=white,
        )


def test_only_whole_leds_have_an_order_or_white() -> None:
    DDPSender(4, destination="127.0.0.1").close()
    for order, white in (("GRB", "None"), ("RGB", "Zero")):
        with pytest.raises(ValueError, match="three channels for each LED"):
            DDPSender(4, destination="127.0.0.1", rgb_order=order, white_mode=white)
