from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_origin_host_record_type import SiteOriginHostRecordType

T = TypeVar("T", bound="SiteOriginHostRecord")


@_attrs_define
class SiteOriginHostRecord:
    """
    Attributes:
        name (str): The record name to add (a full hostname).
        type_ (SiteOriginHostRecordType):
        value (str): The origin server address.
        answering (bool): Whether public DNS answers `name` with `value` right now.
    """

    name: str
    type_: SiteOriginHostRecordType
    value: str
    answering: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        answering = self.answering

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
                "answering": answering,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = SiteOriginHostRecordType(d.pop("type"))

        value = d.pop("value")

        answering = d.pop("answering")

        site_origin_host_record = cls(
            name=name,
            type_=type_,
            value=value,
            answering=answering,
        )

        site_origin_host_record.additional_properties = d
        return site_origin_host_record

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
