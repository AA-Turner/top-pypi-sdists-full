from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerSiteChoicesDataItem")


@_attrs_define
class ComputeServerSiteChoicesDataItem:
    """
    Attributes:
        server_id (UUID):
        name (str):
        site_count (int):
        can_deploy (bool):
    """

    server_id: UUID
    name: str
    site_count: int
    can_deploy: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        name = self.name

        site_count = self.site_count

        can_deploy = self.can_deploy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "server_id": server_id,
                "name": name,
                "site_count": site_count,
                "can_deploy": can_deploy,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        name = d.pop("name")

        site_count = d.pop("site_count")

        can_deploy = d.pop("can_deploy")

        compute_server_site_choices_data_item = cls(
            server_id=server_id,
            name=name,
            site_count=site_count,
            can_deploy=can_deploy,
        )

        compute_server_site_choices_data_item.additional_properties = d
        return compute_server_site_choices_data_item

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
