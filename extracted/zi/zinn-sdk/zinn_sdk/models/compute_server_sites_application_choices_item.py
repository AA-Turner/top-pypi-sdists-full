from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerSitesApplicationChoicesItem")


@_attrs_define
class ComputeServerSitesApplicationChoicesItem:
    """
    Attributes:
        key (str):
        name (str): The application's proper name; blank for the base stacks except node (Node.js) and python (Python).
        group (str):
        available (bool):
        refusal (None | str):
        needs_licence_key (bool):
    """

    key: str
    name: str
    group: str
    available: bool
    refusal: None | str
    needs_licence_key: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        group = self.group

        available = self.available

        refusal: None | str
        refusal = self.refusal

        needs_licence_key = self.needs_licence_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "group": group,
                "available": available,
                "refusal": refusal,
                "needs_licence_key": needs_licence_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        group = d.pop("group")

        available = d.pop("available")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        needs_licence_key = d.pop("needs_licence_key")

        compute_server_sites_application_choices_item = cls(
            key=key,
            name=name,
            group=group,
            available=available,
            refusal=refusal,
            needs_licence_key=needs_licence_key,
        )

        compute_server_sites_application_choices_item.additional_properties = d
        return compute_server_sites_application_choices_item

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
