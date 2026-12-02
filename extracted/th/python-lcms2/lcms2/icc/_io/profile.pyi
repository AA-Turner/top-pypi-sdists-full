import datetime as _dt
from collections.abc import Sequence
from dataclasses import dataclass
from os import PathLike

HEADER_SIZE: int

@dataclass
class ICCHeader:
    size: int
    cmm: bytes
    version_major: int
    version_minor: int
    version_bugfix: int
    device_class: bytes
    data_colour_space: bytes
    pcs: bytes
    created: _dt.datetime
    primary_platform: bytes
    flags: int
    manufacturer: bytes
    model: bytes
    attributes: int
    rendering_intent: int
    pcs_illuminant: tuple
    creator: bytes
    profile_id: bytes

    @property
    def version(self) -> tuple: ...
    @property
    def version_tuple_str(self) -> str: ...

class ICCProfile:
    header: ICCHeader
    tags: dict[bytes, bytes]
    raw: bytes

    def __init__(
        self,
        header: ICCHeader,
        tags: dict[bytes, bytes],
        raw: bytes,
    ) -> None: ...
    @classmethod
    def load(cls, path_or_bytes: str | PathLike[str] | bytes | bytearray) -> ICCProfile: ...
    @classmethod
    def from_bytes(cls, data: bytes) -> ICCProfile: ...
    def get_tag(self, sig4: bytes) -> bytes | None: ...
    def has_tag(self, sig4: bytes) -> bool: ...
    def __repr__(self) -> str: ...
    @staticmethod
    def build_bytes(
        *,
        version: Sequence[int] = (4, 4, 0),
        device_class: bytes = b'spac',
        data_colour_space: bytes = b'RGB ',
        pcs: bytes = b'XYZ ',
        rendering_intent: int = 1,
        pcs_illuminant: Sequence[float] = ...,
        cmm: bytes = b'\x00\x00\x00\x00',
        primary_platform: bytes = b'\x00\x00\x00\x00',
        manufacturer: bytes = b'\x00\x00\x00\x00',
        model: bytes = b'\x00\x00\x00\x00',
        attributes: int = 0,
        flags: int = 0,
        creator: bytes = b'lcms',
        created: _dt.datetime | None = None,
        tags: dict[bytes, bytes] | None = None,
    ) -> bytes: ...
