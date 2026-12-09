from __future__ import absolute_import

__all__ = ["Platform", "KNOWN_PLATFORMS", "platform_for_hardware", "compatible_directories"]

import struct

from .hardware import PebbleHardware


class Platform(object):
    """
    What an SDK platform is like. Watches report it, and each binary of a pbw says which it was
    built for, so the two can be matched without a table of the platforms there are.

    :param name: The platform's name, which is also its directory in a pbw.
    :type name: str
    :param width: Display width in pixels.
    :type width: int
    :param height: Display height in pixels.
    :type height: int
    :param shape: Shape of the display, ``"rect"`` or ``"round"``. A flexible binary built for both
                  has ``"any"``.
    :type shape: str
    :param color: Whether the display has colour. A flexible binary built for colour and black and
                  white displays has ``"any"``.
    :type color: bool
    :param app_memory: Bytes an app is given for its code and memory.
    :type app_memory: int
    :param abi: What app binaries are compiled for.
    :type abi: str
    :param features: Names of what the watch has, e.g. ``"microphone"``.
    :type features: tuple
    :param flexible: Whether this is a binary built for every display of a shape and colour
                     depth, or of both. It has no ``width`` and ``height``.
    :type flexible: bool
    :param requires: Names of the features a flexible binary cannot run without.
    :type requires: tuple
    :param max_width: The widest display a flexible binary draws to, or ``None`` for any.
    :type max_width: int
    :param max_height: The highest display a flexible binary draws to, or ``None`` for any.
    :type max_height: int
    """
    FEATURES = ("microphone", "smartstrap", "smartstrap_power", "health", "compass", "touch",
                "rgb_backlight", "speaker", "barometer")
    ABIS = {1: "armv7m"}
    SHAPES = {0: "rect", 1: "round"}
    #: The shape and the colour of a flexible binary built for both.
    ANY = "any"

    #: Capability of a watch's version response: the platform's description ends it.
    CAPABILITY = 1 << 30
    _WATCH_INFO = struct.Struct('>BBBBHHIHBB16s')

    def __init__(self, name, width, height, shape="rect", color=False, app_memory=0x10000,
                 abi="armv7m", features=(), flexible=False, requires=(), max_width=None,
                 max_height=None):
        self.name = name
        self.width = width
        self.height = height
        self.shape = shape
        self.color = color
        self.app_memory = app_memory
        self.abi = abi
        self.features = tuple(features)
        self.flexible = flexible
        self.requires = tuple(requires)
        self.max_width = max_width or None
        self.max_height = max_height or None

    @classmethod
    def from_manifest(cls, platform):
        """The platform a pbw directory's manifest.json describes, or ``None`` if it does not
        describe one that can be read."""
        try:
            display = platform['display']
            color = display['color']
            if platform.get('flexible') is True:
                return cls(str(platform['name']), None, None, str(display['shape']),
                           color if color == cls.ANY else bool(color),
                           int(platform['limits']['app_memory']),
                           str(platform['abi']), flexible=True,
                           requires=[str(f) for f in platform.get('requires', ())],
                           max_width=int(display.get('maxWidth') or 0),
                           max_height=int(display.get('maxHeight') or 0))
            return cls(str(platform['name']), int(display['width']), int(display['height']),
                       str(display['shape']), color if color == cls.ANY else bool(color),
                       int(platform['limits']['app_memory']), str(platform['abi']),
                       platform.get('features', ()))
        except (KeyError, TypeError, ValueError):
            return None

    @classmethod
    def from_watch(cls, capabilities, info):
        """
        The platform a watch describes in its version response, or ``None`` if it describes none.

        :param capabilities: The response's capabilities.
        :type capabilities: int
        :param info: What follows the fields of the response older firmware sends.
        :type info: bytes
        """
        if not (capabilities or 0) & cls.CAPABILITY or info is None or len(info) < cls._WATCH_INFO.size:
            return None
        # Later versions only add fields, which the length is there to skip.
        (version, length, abi, shape, width, height, features, app_memory_kib, color_depth, _,
         name) = cls._WATCH_INFO.unpack_from(bytes(info))
        if version == 0 or length < cls._WATCH_INFO.size or width == 0 or height == 0:
            return None
        return cls(name.split(b'\0')[0].decode('utf-8', 'replace'), width, height,
                   cls.SHAPES.get(shape, 'unknown'), color_depth > 1, app_memory_kib * 1024,
                   cls.ABIS.get(abi, 'unknown'),
                   [f for bit, f in enumerate(cls.FEATURES) if features & (1 << bit)])

    def drawn(self, watch):
        """What a binary built for this platform draws to on a watch, as (width, height): a
        flexible one all of the display, up to the largest it draws to."""
        if not self.flexible:
            return self.width, self.height
        return (min(watch.width, self.max_width or watch.width),
                min(watch.height, self.max_height or watch.height))

    def fits(self, watch):
        """Whether a watch of the given platform runs a binary built for this one: the same ABI
        and shape, a display no larger than the watch's, no colour on a black and white display
        and no more app memory than the watch gives. A flexible binary has no display size, and
        the watch has to have every feature it requires. One built for both shapes or both colour
        depths fits either. A display larger than a flexible binary draws to shows it in a part
        of itself, which a round one cannot: that one it does not fit."""
        shape, color = self.shape, self.color
        if self.flexible and watch.shape in self.SHAPES.values() and shape == self.ANY:
            shape = watch.shape
        if self.flexible and color == self.ANY:
            color = watch.color
        if not (self.abi == watch.abi and self.abi in self.ABIS.values()
                and shape == watch.shape and shape in self.SHAPES.values()
                and color in (True, False) and (watch.color or not color)
                and self.app_memory <= watch.app_memory):
            return False
        if self.flexible:
            if watch.shape == 'round' and self.drawn(watch) != (watch.width, watch.height):
                return False
            # A feature this library does not know is one the watch does not have.
            return set(self.requires) <= set(watch.features)
        return self.width <= watch.width and self.height <= watch.height

    def same_display(self, other):
        return (not self.flexible and not other.flexible
                and (self.width, self.height, self.shape, self.color)
                == (other.width, other.height, other.shape, other.color))

    def __eq__(self, other):
        return isinstance(other, Platform) and self.__dict__ == other.__dict__

    def __ne__(self, other):
        return not self == other

    def __repr__(self):
        if self.flexible:
            return "Platform({!r}, flexible, {}, {}, {} bytes, {}, requires {})".format(
                self.name, self.shape,
                self.ANY if self.color == self.ANY else 'color' if self.color else 'bw',
                self.app_memory, self.abi, list(self.requires))
        return "Platform({!r}, {}x{}, {}, {}, {} bytes, {})".format(
            self.name, self.width, self.height, self.shape, 'color' if self.color else 'bw',
            self.app_memory, self.abi)


_OLD = ("microphone", "smartstrap", "smartstrap_power", "health", "compass")

#: The platforms a pbw and a watch may name without describing, oldest first.
_PLATFORMS = (
    Platform('aplite', 144, 168, app_memory=0x6000, features=("compass",)),
    Platform('basalt', 144, 168, color=True, features=_OLD),
    Platform('chalk', 180, 180, shape="round", color=True, features=_OLD),
    Platform('diorite', 144, 168, features=("microphone", "smartstrap", "health")),
    Platform('emery', 200, 228, color=True, app_memory=0x20000, features=Platform.FEATURES[:8]),
    Platform('flint', 144, 168,
             features=("microphone", "health", "compass", "speaker", "barometer")),
    Platform('gabbro', 260, 260, shape="round", color=True, app_memory=0x20000,
             features=("microphone", "health", "compass", "touch")),
)
KNOWN_PLATFORMS = {p.name: p for p in _PLATFORMS}
_AGE = [p.name for p in _PLATFORMS]


def platform_for_hardware(hardware):
    """The platform of a watch that does not describe one, from its hardware revision, or
    ``None`` for hardware this library does not know."""
    return KNOWN_PLATFORMS.get(PebbleHardware.hardware_platform(hardware))


def compatible_directories(watch, directories):
    """
    The directories of a pbw a watch can take an app from, best first: that of its own platform,
    then one for its very display, a flexible binary of its colour depth and then one built for
    both colour depths (of several the one that requires the most features), the largest display
    (of a flexible binary as much of the watch's as it draws to),
    a flexible binary of its shape before one built for both, its colour depth, the newest
    platform.

    :param watch: The watch's platform.
    :type watch: Platform
    :param directories: The platform each directory of the pbw is for, by directory prefix
                        (``"emery/"``; ``""`` for a binary at the root).
    :type directories: dict[str, Platform]
    :rtype: list[str]
    """
    def rank(item):
        prefix, platform = item
        width, height = platform.drawn(watch)
        return (
            platform.name != watch.name,
            not platform.same_display(watch),
            # One built for the watch's colour depth before one that asks for it, and that before
            # one that draws in black and white.
            0 if platform.flexible and platform.color == watch.color
            else 1 if platform.flexible and platform.color == Platform.ANY else 2,
            -len(platform.requires),
            -(width * height),
            # One built for the watch's shape before one that asks for it.
            platform.flexible and platform.shape != watch.shape,
            platform.color != watch.color,
            # A platform this library has not heard of is newer than those it has.
            -(_AGE.index(platform.name) if platform.name in _AGE else len(_AGE)),
            platform.name,
            prefix == '',                             # a directory over the root
        )

    eligible = [(d, p) for d, p in directories.items() if p.fits(watch)]
    return [d for d, _ in sorted(eligible, key=rank)]
