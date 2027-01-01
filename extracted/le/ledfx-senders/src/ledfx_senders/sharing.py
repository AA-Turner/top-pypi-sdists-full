"""Which lights can share Art-Net or sACN universes: each has channels of its own."""

from typing import Protocol


class UniverseLayout(Protocol):
    """What ArtNetLayout and ChannelLayout have in common."""

    @property
    def universes(self) -> tuple[int, ...]: ...

    @property
    def channel_positions(self) -> range:
        """All channels of the light, counted from the first one of universe 0."""
        ...

    @property
    def universe_size(self) -> int:
        """How many channels the light uses in a universe before it goes on in the
        next one."""
        ...


class ChannelsTaken(ValueError):
    """Another light has some of the channels.

    layout is the other light's. In universe, the first one where the two meet, it has
    the channels from first to last, counted from 1.
    """

    def __init__(
        self, layout: UniverseLayout, universe: int, first: int, last: int
    ) -> None:
        super().__init__(f"channels {first} to {last} of universe {universe} are taken")
        self.layout = layout
        self.universe = universe
        self.first = first
        self.last = last


class UniverseSettingsDiffer(ValueError):
    """Another light has the universe with another sACN priority.

    layout is the other light's, and universe the first one where the two meet.
    """

    def __init__(self, layout: UniverseLayout, universe: int) -> None:
        super().__init__(f"universe {universe} has other settings already")
        self.layout = layout
        self.universe = universe


def channels_in(layout: UniverseLayout, universe: int) -> range:
    """The light's channels in a universe, counted from 1. Empty if it has none."""
    size = layout.universe_size
    before = universe * size
    positions = layout.channel_positions
    first = max(positions.start - before, 0) + 1
    return range(first, max(first, min(positions.stop - before, size) + 1))


def shared_universes(layout: UniverseLayout, other: UniverseLayout) -> range:
    return range(
        max(layout.universes[0], other.universes[0]),
        min(layout.universes[-1], other.universes[-1]) + 1,
    )


def check_can_share(layout: UniverseLayout, other: UniverseLayout) -> None:
    """Raise ChannelsTaken if both have a channel in common.

    Each goes on in the next universe after its own universe_size.
    """
    for universe in shared_universes(layout, other):
        mine, theirs = channels_in(layout, universe), channels_in(other, universe)
        if max(mine.start, theirs.start) < min(mine.stop, theirs.stop):
            raise ChannelsTaken(other, universe, theirs[0], theirs[-1])
