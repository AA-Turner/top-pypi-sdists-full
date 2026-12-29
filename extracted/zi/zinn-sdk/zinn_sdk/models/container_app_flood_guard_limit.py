from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerAppFloodGuardLimit")


@_attrs_define
class ContainerAppFloodGuardLimit:
    """What Flood Guard allows one visitor at most, roughly. A client that sends everything over one connection can be
    slowed down sooner. People who share one internet connection count as one visitor, and so does a server that calls
    the app.

        Attributes:
            requests_per_second (int):
            burst (int):
    """

    requests_per_second: int
    burst: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        requests_per_second = self.requests_per_second

        burst = self.burst

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "requests_per_second": requests_per_second,
                "burst": burst,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        requests_per_second = d.pop("requests_per_second")

        burst = d.pop("burst")

        container_app_flood_guard_limit = cls(
            requests_per_second=requests_per_second,
            burst=burst,
        )

        container_app_flood_guard_limit.additional_properties = d
        return container_app_flood_guard_limit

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
