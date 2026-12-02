from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetDesiredFleetWorkersResponse200WorkersAdditionalProperty")


@_attrs_define
class GetDesiredFleetWorkersResponse200WorkersAdditionalProperty:
    """
    Attributes:
        pool (str):
        location (str):
        server_type (str | Unset): Present ONLY when the worker or request names a size. Its absence is meaningful and
            is not the same as an empty string: the Terraform root defaults `server_type`, and that default carries the
            `cx23` refusal, so a missing key means "use the root's default" while `""` would fail every plan for every other
            box too.
    """

    pool: str
    location: str
    server_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pool = self.pool

        location = self.location

        server_type = self.server_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pool": pool,
                "location": location,
            }
        )
        if server_type is not UNSET:
            field_dict["server_type"] = server_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pool = d.pop("pool")

        location = d.pop("location")

        server_type = d.pop("server_type", UNSET)

        get_desired_fleet_workers_response_200_workers_additional_property = cls(
            pool=pool,
            location=location,
            server_type=server_type,
        )

        get_desired_fleet_workers_response_200_workers_additional_property.additional_properties = d
        return get_desired_fleet_workers_response_200_workers_additional_property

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
