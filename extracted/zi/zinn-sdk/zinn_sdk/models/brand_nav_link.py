from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BrandNavLink")


@_attrs_define
class BrandNavLink:
    """One custom navigation link as the panel renders it.

    ⛔ There is deliberately **no `visibility` field here**, unlike `BrandMenuItem` on the authoring endpoint: this
    payload is filtered server-side, and carrying a staff-only link plus a flag for the app to honour would have
    disclosed it to anybody with a network tab.

        Attributes:
            id (str):
            label (str):
            url (str):
            icon (str):
            new_tab (bool):
            external (bool): Whether it leaves the panel. Computed here rather than derived from the URL by each renderer —
                a second implementation is a second chance to omit `rel="noopener noreferrer"`.
    """

    id: str
    label: str
    url: str
    icon: str
    new_tab: bool
    external: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        url = self.url

        icon = self.icon

        new_tab = self.new_tab

        external = self.external

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "url": url,
                "icon": icon,
                "new_tab": new_tab,
                "external": external,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        url = d.pop("url")

        icon = d.pop("icon")

        new_tab = d.pop("new_tab")

        external = d.pop("external")

        brand_nav_link = cls(
            id=id,
            label=label,
            url=url,
            icon=icon,
            new_tab=new_tab,
            external=external,
        )

        brand_nav_link.additional_properties = d
        return brand_nav_link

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
