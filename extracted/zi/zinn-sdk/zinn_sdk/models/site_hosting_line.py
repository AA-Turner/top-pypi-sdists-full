from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteHostingLine")


@_attrs_define
class SiteHostingLine:
    """One product line a **site** can be created on. Present iff some purchasable plan on the line grants a positive or
    unlimited `max_sites` — see `listSiteHostingLines`.

        Attributes:
            code (str): The line code, e.g. `footprint_free`. Localise on this first.
            name (str): The catalogue display name, for a client with no translation for `code`.
            description (str): The catalogue's own one-line description. May be empty.
    """

    code: str
    name: str
    description: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "description": description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        description = d.pop("description")

        site_hosting_line = cls(
            code=code,
            name=name,
            description=description,
        )

        site_hosting_line.additional_properties = d
        return site_hosting_line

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
