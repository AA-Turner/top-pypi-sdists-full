from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectionProbeRequest")


@_attrs_define
class ConnectionProbeRequest:
    """
    Attributes:
        zone_hint (str | Unset): The domain to test the zone-scoped permissions against. Optional — see
            `ConnectTokenRequest.zone_hint`.
    """

    zone_hint: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        zone_hint = self.zone_hint

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if zone_hint is not UNSET:
            field_dict["zone_hint"] = zone_hint

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone_hint = d.pop("zone_hint", UNSET)

        connection_probe_request = cls(
            zone_hint=zone_hint,
        )

        return connection_probe_request
