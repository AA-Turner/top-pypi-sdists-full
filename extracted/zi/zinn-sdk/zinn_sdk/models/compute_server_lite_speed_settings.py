from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerLiteSpeedSettings")


@_attrs_define
class ComputeServerLiteSpeedSettings:
    """The four LiteSpeed Enterprise settings the tuning card sets (CP-LSWS r10).

    Attributes:
        cache (bool): The server-level LSCache engine on or off.
        workers (int): LiteSpeed worker processes.
        max_connections (int): The most connections LiteSpeed holds open at once.
        compression (bool): Gzip compression of static and dynamic responses on or off.
    """

    cache: bool
    workers: int
    max_connections: int
    compression: bool

    def to_dict(self) -> dict[str, Any]:
        cache = self.cache

        workers = self.workers

        max_connections = self.max_connections

        compression = self.compression

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cache": cache,
                "workers": workers,
                "max_connections": max_connections,
                "compression": compression,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cache = d.pop("cache")

        workers = d.pop("workers")

        max_connections = d.pop("max_connections")

        compression = d.pop("compression")

        compute_server_lite_speed_settings = cls(
            cache=cache,
            workers=workers,
            max_connections=max_connections,
            compression=compression,
        )

        return compute_server_lite_speed_settings
