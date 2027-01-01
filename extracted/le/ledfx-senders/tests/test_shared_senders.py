"""Several lights in the same universes: Art-Net and sACN."""

import random
import socket
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import count, permutations, product
from uuid import UUID

import numpy as np
import pytest

from ledfx_senders import (
    ArtNetSender,
    ChannelsTaken,
    E131Sender,
    SharedArtNetSender,
    SharedE131Sender,
    UniverseSettingsDiffer,
)
from ledfx_senders.artnet import ArtNetLayout, ArtNetPart
from ledfx_senders.e131 import ChannelLayout, E131Destinations, E131Part
from ledfx_senders.sharing import UniverseLayout, channels_in, check_can_share

CID = UUID(int=7)
ART_SYNC = b"Art-Net\0\x00\x52\x00\x0e\0\0"


@dataclass
class Output:
    """A shared sender of either protocol, and what it sent."""

    sender: SharedArtNetSender | SharedE131Sender
    seen: int = 0
    packets: list[bytes] = field(default_factory=list)

    def add(
        self,
        leds: int,
        channel: int = 1,
        universe: int = 1,
        size: int = 512,
        *,
        pre_amble: bytes = b"",
        post_amble: bytes = b"",
        rgb_order: str = "RGB",
        white_mode: str = "None",
    ) -> ArtNetPart | E131Part:
        if isinstance(self.sender, SharedArtNetSender):
            return self.sender.add(
                ArtNetLayout(
                    pixel_count=leds,
                    universe=universe,
                    packet_size=size,
                    dmx_start_address=channel,
                    pre_amble=pre_amble,
                    post_amble=post_amble,
                    rgb_order=rgb_order,
                    white_mode=white_mode,
                )
            )
        return self.sender.add(
            ChannelLayout(
                leds * 3,
                universe,
                size,
                channel - 1,
                pre_amble=pre_amble,
                post_amble=post_amble,
                rgb_order=rgb_order,
                white_mode=white_mode,
            )
        )

    def levels(self) -> list[tuple[int, bytes]]:
        """Each universe that was sent since the last call, and its channels."""
        captured = [packet for packet, _ in self.sender._engine.captures()]
        self.packets = captured[self.seen :]
        self.seen = len(captured)
        if isinstance(self.sender, SharedArtNetSender):
            return [
                (int.from_bytes(p[14:16], "little"), p[18:])
                for p in self.packets
                if p != ART_SYNC
            ]
        return [
            (int.from_bytes(p[113:115], "big"), p[126:])
            for p in self.packets
            if len(p) == 638 and not p[112] & 0x40
        ]

    def terminated(self) -> list[int]:
        """The universes whose streams ended, in what levels() looked at."""
        return [
            int.from_bytes(p[113:115], "big")
            for p in self.packets
            if len(p) == 638 and p[112] & 0x40
        ]


def art_net(sync: bool = False) -> Output:
    return Output(
        SharedArtNetSender._test_sender(
            destination="127.0.0.1", sync=sync, mode="capture"
        )
    )


def sacn() -> Output:
    return Output(
        SharedE131Sender._test_sender(
            E131Destinations.multicast(),
            source_name="test",
            cid=CID,
            mode="capture",
            clock=lambda: 0.0,
        )
    )


PROTOCOLS = pytest.mark.parametrize("make", [art_net, sacn])


def channels(*runs: tuple[int, bytes], size: int = 512) -> bytes:
    """A universe with these bytes from these channels on, counted from 1."""
    universe = bytearray(size)
    for first, levels in runs:
        universe[first - 1 : first - 1 + len(levels)] = levels
    return bytes(universe)


@PROTOCOLS
def test_all_lights_go_out_in_one_picture(make: Callable[[], Output]) -> None:
    output = make()
    spots = output.add(2, channel=1, pre_amble=b"\xff")
    strip = output.add(200, channel=11, rgb_order="GRB")
    spots.fill(bytes([1, 2, 3, 4, 5, 6]))
    strip.fill(bytes([7, 8, 9] * 200))
    assert output.levels() == []
    output.sender.send()
    sent = [8, 7, 9] * 200
    first = channels((1, bytes([255, 1, 2, 3, 4, 5, 6])), (11, bytes(sent[:502])))
    assert output.levels() == [(1, first), (2, channels((1, bytes(sent[502:]))))]


@PROTOCOLS
def test_a_light_without_a_new_frame_shows_its_last(
    make: Callable[[], Output],
) -> None:
    output = make()
    one, other = output.add(1), output.add(1, channel=4)
    one.fill(b"abc")
    other.fill(b"def")
    output.sender.send()
    for frame in (b"ghi", b"jkl", b"mno"):
        one.fill(frame)
        output.sender.send()
    output.sender.send()
    assert [levels[:6] for _, levels in output.levels()] == [
        b"abcdef",
        b"ghidef",
        b"jkldef",
        b"mnodef",
        b"mnodef",
    ]


@PROTOCOLS
def test_a_light_shows_nothing_before_its_first_frame(
    make: Callable[[], Output],
) -> None:
    output = make()
    output.add(1, universe=3, pre_amble=b"\xff")
    output.sender.send()
    assert output.levels() == []
    # Neither does the dimmer channel in front of it, nor a universe of its own.
    output.add(200, channel=5, universe=3, pre_amble=b"\xff")
    output.add(1, channel=400, universe=4).fill(b"abc")
    output.sender.send()
    assert output.levels() == [(4, channels((400, b"abc")))]


@PROTOCOLS
def test_a_frame_that_is_refused_changes_nothing(make: Callable[[], Output]) -> None:
    output = make()
    light = output.add(1)
    light.fill(b"abc")
    for bad in (b"ab", np.array([[1.0, float("nan"), 2.0]])):
        with pytest.raises(ValueError):
            light.fill(bad)
    output.sender.send()
    assert output.levels() == [(1, channels((1, b"abc")))]


@PROTOCOLS
def test_a_removed_light_clears_only_its_own_channels(
    make: Callable[[], Output],
) -> None:
    output = make()
    before = output.add(1, channel=1)
    middle = output.add(340, channel=4)  # up to channel 511 of universe 2
    after = output.add(200, channel=512, universe=2)
    for light, frame in ((before, b"abc"), (middle, b"x" * 1020), (after, b"z" * 600)):
        light.fill(frame)
    output.sender.send()
    output.levels()
    before.fill(b"new")
    middle.remove()
    # At once, and without the frame that waits for the next picture.
    assert output.levels() == [
        (1, channels((1, b"abc"))),
        (2, channels((512, b"z"))),
    ]
    assert output.terminated() == []
    middle.remove()
    assert output.levels() == []
    with pytest.raises(RuntimeError, match="removed"):
        middle.fill(b"x" * 1020)
    output.sender.send()
    assert output.levels()[0] == (1, channels((1, b"new")))
    # Its channels are free again.
    output.add(340, channel=4).fill(b"y" * 1020)
    output.sender.send()
    assert output.levels()[0] == (1, channels((1, b"new" + b"y" * 509)))


@PROTOCOLS
def test_the_packets_keep_their_numbers_while_lights_come_and_go(
    make: Callable[[], Output],
) -> None:
    output = make()
    number = 12 if isinstance(output.sender, SharedArtNetSender) else 111
    numbers: list[int] = []

    def look() -> None:
        output.levels()
        numbers.extend(
            p[number] for p in output.packets if len(p) > 49 and p != ART_SYNC
        )

    for _ in range(5):
        light = output.add(1)
        light.fill(b"abc")
        output.sender.send()
        light.remove()
        look()
    assert len(numbers) >= 10
    assert numbers == list(range(numbers[0], numbers[0] + len(numbers)))


def test_an_sacn_source_stays_the_same_while_lights_come_and_go() -> None:
    output = sacn()
    source = output.sender
    assert isinstance(source, SharedE131Sender)
    first = output.add(1, universe=1)
    second = output.add(200, channel=4, universe=1)

    def announced(now: float) -> list[int]:
        output.levels()
        source.service(now)
        output.levels()
        (packet,) = (
            p
            for p in output.packets
            if p[18:22] == b"\0\0\0\x08" and p[40:44] == b"\0\0\0\x02"
        )
        assert packet[22:38] == CID.bytes
        found = packet[120:]
        return [
            int.from_bytes(found[i : i + 2], "big") for i in range(0, len(found), 2)
        ]

    first.fill(b"abc")
    second.fill(b"x" * 600)
    output.sender.send()
    assert announced(0.0) == [1, 2]
    second.remove()
    output.levels()
    assert output.terminated() == [2, 2, 2]
    assert {p[22:38] for p in output.packets} == {CID.bytes}
    assert announced(20.0) == [1]
    third = output.add(1, universe=9)
    third.fill(b"def")
    output.sender.send()
    assert announced(40.0) == [1, 9]
    first.remove()
    third.remove()
    output.levels()
    assert output.terminated() == [1, 1, 1, 9, 9, 9]


@PROTOCOLS
def test_closing_turns_all_lights_dark(make: Callable[[], Output]) -> None:
    output = make()
    lights = [output.add(1, channel=1 + 3 * i, universe=1 + i) for i in range(3)]
    for light in lights:
        light.fill(b"abc")
    output.sender.send()
    output.levels()
    output.sender.close()
    assert output.sender.closed
    assert output.levels()[:3] == [(u, bytes(512)) for u in (1, 2, 3)]
    output.sender.close()
    lights[0].remove()
    for call in (
        output.sender.send,
        lambda: lights[1].fill(b"abc"),
        lambda: output.add(1, universe=8),
    ):
        with pytest.raises(RuntimeError, match="closed"):
            call()


@PROTOCOLS
@pytest.mark.parametrize(
    "leds,channel,universe,taken",
    [
        (3, 1, 1, None),
        (4, 1, 1, (1, 11, 512)),
        (1, 9, 1, (1, 11, 512)),
        (1, 512, 1, (1, 11, 512)),
        (1, 200, 2, (2, 1, 512)),
        (1, 96, 3, (3, 1, 96)),
        (1, 97, 3, None),
        (200, 97, 3, None),
        (1000, 500, 0, (1, 11, 512)),
    ],
)
def test_channels_of_another_light_are_refused(
    make: Callable[[], Output],
    leds: int,
    channel: int,
    universe: int,
    taken: tuple[int, int, int] | None,
) -> None:
    if universe == 0 and make is sacn:
        pytest.skip("sACN has no universe 0")
    output = make()
    strip = output.add(370, channel=11)
    if taken is None:
        output.add(leds, channel, universe).fill(bytes(leds * 3))
        return
    with pytest.raises(ChannelsTaken) as refused:
        output.add(leds, channel, universe)
    error = refused.value
    assert error.layout is strip.layout
    assert (error.universe, error.first, error.last) == taken
    first, last = taken[1:]
    assert str(error) == f"channels {first} to {last} of universe {taken[0]} are taken"
    # Nothing is left of the refused light.
    strip.fill(b"x" * 1110)
    output.sender.send()
    assert [universe for universe, _ in output.levels()] == [1, 2, 3]


@PROTOCOLS
@pytest.mark.parametrize("order", list(permutations(range(3))))
def test_lights_with_other_universe_sizes_share_universes(
    make: Callable[[], Output], order: tuple[int, ...]
) -> None:
    """Each goes on in the next universe at its own size, whoever joins first."""
    output = make()
    # The first light ends at channel 390 of universe 2, where the second begins. That
    # ends at channel 266 of universe 4.
    places = [(300, 1, 1, 510), (300, 391, 2, 512), (1, 509, 4, 511)]
    lights = {}
    for i in order:
        leds, channel, universe, size = places[i]
        lights[i] = output.add(leds, channel, universe, size)
        lights[i].fill(b"abc"[i : i + 1] * leds * 3)
        output.sender.send()

    def shown() -> dict[int, bytes]:
        return {number: levels.ljust(512, b"\0") for number, levels in output.levels()}

    third = channels((509, b"ccc"))
    assert shown() == {
        1: channels((1, b"a" * 510)),
        2: b"a" * 390 + b"b" * 122,
        3: b"b" * 512,
        4: b"b" * 266 + third[266:],
    }
    lights[1].remove()
    assert shown() == {2: channels((1, b"a" * 390)), 3: bytes(512), 4: third}
    output.sender.send()
    assert shown() == {
        1: channels((1, b"a" * 510)),
        2: channels((1, b"a" * 390)),
        4: third,
    }


def packet_lengths(output: Output) -> list[int]:
    """How many channels the Art-Net packets have, which they also say themselves."""
    lengths = [len(levels) for _, levels in output.levels()]
    assert lengths == [int.from_bytes(p[16:18], "big") for p in output.packets]
    return lengths


@pytest.mark.parametrize(
    "sizes,length",
    [
        # One light alone.
        ([(1, False)], 2),
        ([(510, True)], 510),
        ([(511, False)], 511),
        ([(511, True)], 512),
        # The longest counts, and it is even if one of them wants that.
        ([(510, True), (512, True)], 512),
        ([(509, False), (511, False)], 511),
        ([(510, False), (511, False)], 511),
        ([(509, True), (511, False)], 512),
        ([(509, True), (507, False), (511, False)], 512),
        ([(100, False), (107, False), (511, True)], 512),
    ],
)
def test_art_net_packets_are_as_long_as_the_longest_light_needs(
    sizes: list[tuple[int, bool]], length: int
) -> None:
    for order in permutations(range(len(sizes))):
        output = art_net()
        sender = output.sender
        assert isinstance(sender, SharedArtNetSender)
        for i in order:
            size, even = sizes[i]
            layout = ArtNetLayout(
                pixel_count=1,
                packet_size=size,
                even_packet_size=even,
                dmx_start_address=1 + 3 * i,
            )
            sender.add(layout).fill(b"abc")
        sender.send()
        assert set(packet_lengths(output)) == {length}


def test_an_art_net_packet_stays_long_until_its_last_light_goes() -> None:
    output = art_net()
    short = output.add(1, size=510)
    short.fill(b"abc")
    output.sender.send()
    long = output.add(1, channel=510, size=512)
    # The short light has no new frame, and the long one never had any.
    output.sender.send()
    long.fill(b"xyz")
    output.sender.send()
    assert packet_lengths(output) == [510, 512, 512]
    # The receiver hears that the last two channels are dark again.
    long.remove()
    output.sender.send()
    assert output.levels() == [(1, channels((1, b"abc")))] * 2
    short.remove()
    output.levels()
    output.add(1, size=510).fill(b"abc")
    output.sender.send()
    assert packet_lengths(output) == [510]


def test_lights_of_a_universe_agree_on_its_priority() -> None:
    source = sacn().sender
    assert isinstance(source, SharedE131Sender)
    strip = source.add(ChannelLayout(3), priority=100)
    with pytest.raises(UniverseSettingsDiffer) as refused:
        source.add(ChannelLayout(3, channel_offset=3), priority=101)
    assert (refused.value.layout, refused.value.universe) == (strip.layout, 1)
    source.add(ChannelLayout(3, universe=2), priority=101).fill(b"abc")
    source.send()
    packets = [p for p, _ in source._engine.captures()]
    assert [p[108] for p in packets if len(p) == 638] == [101]


def test_an_art_sync_follows_the_whole_picture() -> None:
    output = art_net(sync=True)
    lights = [output.add(1, universe=u) for u in range(3)]
    output.sender.send()
    assert output.levels() == []
    assert output.packets == []
    for light in lights:
        light.fill(b"abc")
    output.sender.send()
    output.levels()
    assert [p == ART_SYNC for p in output.packets] == [False, False, False, True]


def layouts(seed: int) -> tuple[ArtNetLayout, ChannelLayout]:
    """The same light for both protocols."""
    pick = random.Random(seed)
    size = pick.choice([1, 7, 510, 511, 512])
    leds = pick.choice([1, 2, 5, 170, 171, 400])
    offset = pick.randrange(512)
    each = pick.choice([0, 0, 1, 2, 3, 50, 1000])
    pre, post = pick.randbytes(pick.randrange(4)), pick.randbytes(pick.randrange(3))
    order = pick.choice(["RGB", "GRB", "BGR"])
    white = pick.choice(["None", "Zero", "Brighter", "Accurate"])
    return (
        ArtNetLayout(
            pixel_count=leds,
            universe=1,
            packet_size=size,
            even_packet_size=False,
            dmx_start_address=offset + 1,
            pixels_per_device=each,
            pre_amble=pre,
            post_amble=post,
            rgb_order=order,
            white_mode=white,
        ),
        ChannelLayout(
            leds * 3,
            universe_size=size,
            channel_offset=offset,
            pixels_per_device=each,
            pre_amble=pre,
            post_amble=post,
            rgb_order=order,
            white_mode=white,
        ),
    )


@pytest.mark.parametrize("seed", range(80))
def test_sacn_places_a_light_where_art_net_does(seed: int) -> None:
    ours, theirs = layouts(seed)
    size = ours.packet_size
    assert ours.universes == theirs.universes
    assert ours.channel_positions == theirs.channel_positions
    frame = np.random.default_rng(seed).integers(0, 256, (ours.pixel_count, 3), "uint8")
    art = SharedArtNetSender._test_sender(destination="127.0.0.1", mode="capture")
    art.add(ours).fill(frame)
    art.send()
    source = E131Sender._test_sender(
        theirs, E131Destinations.multicast(), source_name="test", mode="capture"
    )
    source.send(frame)
    wanted = b"".join(p[18 : 18 + size] for p, _ in art._engine.captures())
    packets = [p for p, _ in source._engine.captures() if len(p) == 638]
    assert b"".join(p[126 : 126 + size] for p in packets) == wanted
    assert all(not any(p[126 + size :]) for p in packets)


@pytest.mark.parametrize("seed", range(80))
def test_a_layout_knows_its_channels(seed: int) -> None:
    layout = layouts(seed)[1]
    lit = ChannelLayout(
        layout.channel_count,
        universe_size=layout.universe_size,
        channel_offset=layout.channel_offset,
        pixels_per_device=layout.pixels_per_device,
        pre_amble=b"\xff" * len(layout.pre_amble),
        post_amble=b"\xff" * len(layout.post_amble),
        white_mode="None" if layout.white_mode == "None" else "Brighter",
    )
    sender = E131Sender._test_sender(
        lit, E131Destinations.multicast(), source_name="test", mode="capture"
    )
    sender.send(b"\xff" * layout.channel_count)
    packets = [p[126:] for p, _ in sender._engine.captures() if len(p) == 638]
    assert len(packets) == len(layout.universes)
    for universe, levels in zip(layout.universes, packets, strict=True):
        found = [i + 1 for i, level in enumerate(levels) if level]
        assert found == list(channels_in(layout, universe))
    assert len(channels_in(layout, layout.universes[-1] + 1)) == 0


def test_layouts_can_be_checked_without_a_sender() -> None:
    def spots(first: int) -> list[UniverseLayout]:
        return [
            ArtNetLayout(pixel_count=2, universe=1, dmx_start_address=first),
            ChannelLayout(6, channel_offset=first - 1),
        ]

    for one, next_to_it, over_it in zip(spots(1), spots(7), spots(6), strict=True):
        check_can_share(one, next_to_it)
        with pytest.raises(ChannelsTaken, match="channels 1 to 6 of universe 1"):
            check_can_share(over_it, one)


def channels_one_by_one(layout: ArtNetLayout) -> set[tuple[int, int]]:
    """Each channel of a light with its universe, counted from 1."""
    group = layout.pixels_per_device
    if not 0 < group <= layout.pixel_count:
        group = layout.pixel_count
    leds = group * (3 if layout.white_mode == "None" else 4)
    placed = len(layout.pre_amble) + leds + len(layout.post_amble)
    universe, channel = layout.universe, layout.dmx_start_address
    found = set()
    while channel > layout.packet_size:
        universe, channel = universe + 1, channel - layout.packet_size
    for _ in range(layout.pixel_count // group * placed):
        found.add((universe, channel))
        channel += 1
        if channel > layout.packet_size:
            universe, channel = universe + 1, 1
    return found


def test_random_lights_share_exactly_when_no_channel_is_in_both() -> None:
    pick = random.Random(1)

    def light() -> ArtNetLayout:
        return ArtNetLayout(
            pixel_count=pick.randint(1, 9),
            universe=pick.randint(0, 5),
            packet_size=pick.choice([20, 19]),
            dmx_start_address=pick.randint(1, 50),
            pixels_per_device=pick.randint(0, 4),
            pre_amble=bytes(pick.randint(0, 3)),
            post_amble=bytes(pick.randint(0, 2)),
            white_mode=pick.choice(["None", "Zero"]),
        )

    seen: Counter[tuple[str, bool]] = Counter()
    for _ in range(5000):
        one, other = light(), light()
        mine, theirs = channels_one_by_one(one), channels_one_by_one(other)
        first = max(one.universe, other.universe)
        meet = first <= min(max(mine)[0], max(theirs)[0])
        both = mine & theirs
        if both:
            with pytest.raises(ChannelsTaken) as refused:
                check_can_share(one, other)
            error = refused.value
            universe = min(both)[0]
            taken = [channel for where, channel in theirs if where == universe]
            assert error.layout is other
            assert (error.universe, error.first, error.last) == (
                universe,
                min(taken),
                max(taken),
            )
            seen["taken", one.packet_size == other.packet_size] += 1
        else:
            check_can_share(one, other)
            seen[
                "side by side" if meet else "apart",
                one.packet_size == other.packet_size,
            ] += 1
    assert len(seen) == 6
    assert min(seen.values()) > 100


def test_sacn_counts_in_leds_only_when_it_has_to() -> None:
    assert ChannelLayout(4).universes == (1,)
    assert ChannelLayout(4, pre_amble=b"a").channel_positions == range(510, 515)
    with pytest.raises(ValueError, match="three channels"):
        ChannelLayout(4, rgb_order="GRB")
    with pytest.raises(ValueError, match="three channels"):
        ChannelLayout(4, white_mode="Zero")
    with pytest.raises(ValueError, match="three channels"):
        ChannelLayout(4, pixels_per_device=1)
    with pytest.raises(ValueError, match="universe range"):
        ChannelLayout(510, universe=63999, white_mode="Zero")


@PROTOCOLS
def test_every_picture_has_whole_frames_when_threads_fill_it(
    make: Callable[[], Output],
) -> None:
    output = make()
    lights = [
        output.add(300),
        output.add(100, channel=389, universe=2),
        output.add(50, channel=200, universe=3),
    ]
    failures: list[BaseException] = []

    def fill(light: ArtNetPart | E131Part, leds: int) -> None:
        try:
            for level in range(1, 201):
                light.fill(bytes([level]) * leds * 3)
        except BaseException as error:  # noqa: BLE001 - shown by the test itself
            failures.append(error)

    threads = [
        threading.Thread(target=fill, args=(light, leds))
        for light, leds in zip(lights, (300, 100, 50), strict=True)
    ]
    for light, leds in zip(lights, (300, 100, 50), strict=True):
        light.fill(bytes([1]) * leds * 3)
    for thread in threads:
        thread.start()
    while any(thread.is_alive() for thread in threads):
        output.sender.send()
    for thread in threads:
        thread.join()
    assert not failures
    sent = output.levels()
    for (_, first), (_, second), (_, third) in zip(*[iter(sent)] * 3, strict=True):
        assert len(set(first + second[:388])) == 1
        assert len(set(second[388:] + third[:176])) == 1
        assert len(set(third[199:349])) == 1
        assert not any(third[176:199]) and not any(third[349:])


@PROTOCOLS
def test_lights_come_and_go_while_others_are_filled_and_sent(
    make: Callable[[], Output],
) -> None:
    output = make()
    sender = output.sender
    steady = output.add(300)  # to channel 388 of universe 2
    steady.fill(b"\x01" * 900)
    sender.send()
    closing = threading.Event()
    failures: list[BaseException] = []
    rounds = Counter[int]()

    def fill(level: int) -> None:
        steady.fill(bytes([level]) * 900)

    def come_and_go(universe: int, channel: int) -> Callable[[int], None]:
        def once(level: int) -> None:
            light = output.add(20, channel, universe)
            light.fill(bytes([level]) * 60)
            light.remove()
            rounds[universe] += 1

        return once

    def repeat(work: Callable[[int], None]) -> None:
        try:
            for i in count():
                work(i % 255 + 1)
        except BaseException as error:  # noqa: BLE001 - shown by the test itself
            if not (closing.is_set() and "sender closed" in str(error)):
                failures.append(error)

    threads = [
        threading.Thread(target=repeat, args=(work,))
        for work in (fill, come_and_go(2, 389), come_and_go(3, 1))
    ]
    for thread in threads:
        thread.start()
    try:
        for i in count():
            sender.send()
            if isinstance(sender, SharedE131Sender):
                sender.service()
            if failures or (i > 200 and min(rounds[2], rounds[3]) > 20):
                break
    finally:
        closing.set()
        sender.close()
        for thread in threads:
            thread.join()
    assert not failures
    sent = output.levels()
    for universe, levels in sent:
        runs = {
            1: [levels],
            2: [levels[:388], levels[388:448]],
            3: [levels[:60]],
        }[universe]
        assert all(len(set(run)) == 1 for run in runs)
        assert not any(levels[sum(map(len, runs)) :])
    # Only the close turned the steady light dark.
    dark = [i for i, (_, levels) in enumerate(sent) if not levels[0]]
    first = [i for i in dark if sent[i][0] == 1]
    assert len(first) == 1
    assert all(universe == 3 for universe, _ in (sent[i] for i in dark if i < first[0]))


def test_a_universe_can_come_back_with_another_priority() -> None:
    output = sacn()
    source = output.sender
    assert isinstance(source, SharedE131Sender)
    numbers: list[int] = []
    for priority in (100, 150, 100):
        light = source.add(ChannelLayout(3), priority=priority)
        light.fill(b"abc")
        source.send()
        light.remove()
        levels = [levels[:3] for _, levels in output.levels()]
        assert levels == [b"abc", bytes(3)]
        data = [p for p in output.packets if len(p) == 638]
        assert {p[108] for p in data} == {priority}
        numbers += [p[111] for p in data]
    assert numbers == list(range(15))


def listen(port: int = 0) -> socket.socket:
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.bind(("127.0.0.1", port))
    receiver.settimeout(3)
    return receiver


# These need a packet that fails for certain. On macOS it often did not fail, even 50 ms
# after the packet before it found the port closed.
only_linux_reports_at_once = pytest.mark.skipif(
    sys.platform != "linux", reason="needs a closed port to be reported at once"
)


def lose_the_receiver(
    protocol: str,
) -> tuple[SharedArtNetSender | SharedE131Sender, list[ArtNetPart | E131Part], int]:
    """A sender whose two lights are lit, and whose next packet fails."""
    sender: SharedArtNetSender | SharedE131Sender
    with listen() as receiver:
        port = receiver.getsockname()[1]
        if protocol == "Art-Net":
            sender = SharedArtNetSender(destination="127.0.0.1", port=port)
        else:
            sender = SharedE131Sender(
                E131Destinations.unicast("127.0.0.1", port), source_name="test"
            )
            # Nothing may leave this computer.
            sender._engine._test_loopback_multicast()
        output = Output(sender)
        lights = [output.add(1), output.add(1, channel=4)]
        for light in lights:
            light.fill(b"abc")
        sender.send()
        assert receiver.recv(2048)
    # The OS tells of the closed port with a packet after the one that found it.
    for _ in range(200):
        try:
            sender.send()
        except ConnectionRefusedError:
            break
        time.sleep(0.01)
    else:
        pytest.fail("a closed receiver was never reported")
    # It may tell between two packets of a picture. Once a picture went out whole, the
    # next packet fails. Where it always tells at once, none does, and the second fails.
    for _ in range(100):
        try:
            sender.send()
        except ConnectionRefusedError:
            continue
        break
    time.sleep(0.05)
    return sender, lights, port


def cleanup_warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    messages = [record.getMessage() for record in caplog.records]
    return [message for message in messages if "cleanup failed" in message]


@only_linux_reports_at_once
@pytest.mark.parametrize("protocol,levels", [("Art-Net", 18), ("E1.31", 126)])
def test_a_light_that_could_not_go_dark_does_so_with_the_next_picture(
    protocol: str, levels: int, caplog: pytest.LogCaptureFixture
) -> None:
    sender, lights, port = lose_the_receiver(protocol)
    try:
        lights[0].remove()
        (warning,) = cleanup_warnings(caplog)
        assert warning.startswith(f"{protocol} cleanup failed: ")
        with listen(port) as receiver:
            sender.send()
            # The sync packet of the attempt before may still arrive.
            while len(packet := receiver.recv(2048)) < 100:
                pass
            assert packet[levels : levels + 6] == b"\0\0\0abc"
    finally:
        sender.close()


@only_linux_reports_at_once
@pytest.mark.parametrize("protocol", ["Art-Net", "E1.31"])
def test_a_close_that_fails_is_logged_once(
    protocol: str, caplog: pytest.LogCaptureFixture
) -> None:
    sender, lights, _ = lose_the_receiver(protocol)
    sender.close()
    assert len(cleanup_warnings(caplog)) == 1
    for light in lights:
        light.remove()
    sender.close()
    assert len(cleanup_warnings(caplog)) == 1


def test_shared_senders_over_a_socket() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver:
        receiver.bind(("127.0.0.1", 0))
        receiver.settimeout(3)
        port = receiver.getsockname()[1]
        art = SharedArtNetSender(destination="127.0.0.1", port=port, sync=True)
        art_lights = [
            art.add(ArtNetLayout(pixel_count=1, dmx_start_address=c)) for c in (1, 4)
        ]
        source = SharedE131Sender(
            E131Destinations.unicast("127.0.0.1", port), source_name="test"
        )
        source_lights = [source.add(ChannelLayout(3, channel_offset=c)) for c in (0, 3)]
        for shared, lights, start in (
            (art, art_lights, 18),
            (source, source_lights, 126),
        ):
            for light, frame in zip(lights, (b"abc", b"def"), strict=True):
                light.fill(frame)
            shared.send()
            assert receiver.recv(2048)[start : start + 7] == b"abcdef\0"
            assert len(receiver.recv(2048)) == (14 if shared is art else 49)
            lights[0].remove()
            assert receiver.recv(2048)[start : start + 7] == b"\0\0\0def\0"
            assert len(receiver.recv(2048)) == (14 if shared is art else 49)
            shared.close(blackout=False)


def test_one_light_alone_is_an_ordinary_sender() -> None:
    for order, white in product(("RGB", "BGR"), ("None", "Accurate")):
        layout = ArtNetLayout(pixel_count=400, rgb_order=order, white_mode=white)
        frame = np.random.default_rng(3).random((400, 3)) * 255
        shared = SharedArtNetSender._test_sender(
            destination="127.0.0.1", mode="capture"
        )
        shared.add(layout).fill(frame)
        shared.send()
        alone = ArtNetSender._test_sender(
            destination="127.0.0.1",
            port=6454,
            universe=0,
            packet_size=510,
            even_packet_size=True,
            dmx_start_address=1,
            pixel_count=400,
            pixels_per_device=0,
            pre_amble=b"",
            post_amble=b"",
            rgb_order=order,
            white_mode=white,
            broadcast=False,
            mode="capture",
        )
        alone.send(frame)
        assert alone._engine.captures() == shared._engine.captures()
