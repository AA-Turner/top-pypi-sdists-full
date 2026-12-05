from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_forward_reading_forward_type_0_status_code import DomainForwardReadingForwardType0StatusCode

T = TypeVar("T", bound="DomainForwardReadingForwardType0")


@_attrs_define
class DomainForwardReadingForwardType0:
    """
    Attributes:
        target_url (str):
        status_code (DomainForwardReadingForwardType0StatusCode):
        preserve_path (bool):
        updated_at (datetime.datetime):
    """

    target_url: str
    status_code: DomainForwardReadingForwardType0StatusCode
    preserve_path: bool
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_url = self.target_url

        status_code = self.status_code.value

        preserve_path = self.preserve_path

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_url": target_url,
                "status_code": status_code,
                "preserve_path": preserve_path,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_url = d.pop("target_url")

        status_code = DomainForwardReadingForwardType0StatusCode(d.pop("status_code"))

        preserve_path = d.pop("preserve_path")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        domain_forward_reading_forward_type_0 = cls(
            target_url=target_url,
            status_code=status_code,
            preserve_path=preserve_path,
            updated_at=updated_at,
        )

        domain_forward_reading_forward_type_0.additional_properties = d
        return domain_forward_reading_forward_type_0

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
