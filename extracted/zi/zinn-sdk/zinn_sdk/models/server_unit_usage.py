from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.server_unit_usage_kind import ServerUnitUsageKind

T = TypeVar("T", bound="ServerUnitUsage")


@_attrs_define
class ServerUnitUsage:
    """
    Attributes:
        kind (ServerUnitUsageKind):
        used (float):
        limit (float):
        used_fraction (float | None):
        estimated (bool): True when `limit` is estimated from the server's measured RAM at the fleet's declared sites-
            per-RAM ratio (a worker with no declared capacity), never alerted on.
    """

    kind: ServerUnitUsageKind
    used: float
    limit: float
    used_fraction: float | None
    estimated: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        used = self.used

        limit = self.limit

        used_fraction: float | None
        used_fraction = self.used_fraction

        estimated = self.estimated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "used": used,
                "limit": limit,
                "used_fraction": used_fraction,
                "estimated": estimated,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ServerUnitUsageKind(d.pop("kind"))

        used = d.pop("used")

        limit = d.pop("limit")

        def _parse_used_fraction(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        used_fraction = _parse_used_fraction(d.pop("used_fraction"))

        estimated = d.pop("estimated")

        server_unit_usage = cls(
            kind=kind,
            used=used,
            limit=limit,
            used_fraction=used_fraction,
            estimated=estimated,
        )

        server_unit_usage.additional_properties = d
        return server_unit_usage

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
