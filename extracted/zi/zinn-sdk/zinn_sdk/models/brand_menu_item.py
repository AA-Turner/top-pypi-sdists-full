from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_menu_item_visibility import BrandMenuItemVisibility

T = TypeVar("T", bound="BrandMenuItem")


@_attrs_define
class BrandMenuItem:
    """One custom navigation link you add to your clients' panel.

    ⛔ `url` is an **allow-list** of `https://`, `http://` and same-origin paths beginning `/` — never a deny-list of
    dangerous schemes. Your clients click these from inside an authenticated panel on your hostname, so the failure is
    not a broken link, it is a link that runs script in the origin holding their session.

        Attributes:
            id (str):
            label (str):
            url (str):
            icon (str): A design-system icon name from `icons`, or `""` for a label-only item.
            position (int): Sort key. Ties break on the label, so the order is total and stable.
            new_tab (bool): Renders `target="_blank"`. The panel pairs it with `rel="noopener noreferrer"` unconditionally —
                that is set on **every** external item, not only the new-tab ones, because `Referer` leaks either way and the
                panel's URL names a client's organisation.
            visibility (BrandMenuItemVisibility): Who sees it. Filtered **server-side** on `GET /v1/branding`: a payload
                carrying a staff-only link that the app hides has already disclosed it to anybody with a network tab, which on a
                white-label panel is your client.
            external (bool): Whether the link leaves the panel. Computed here so every renderer agrees.
    """

    id: str
    label: str
    url: str
    icon: str
    position: int
    new_tab: bool
    visibility: BrandMenuItemVisibility
    external: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        url = self.url

        icon = self.icon

        position = self.position

        new_tab = self.new_tab

        visibility = self.visibility.value

        external = self.external

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "url": url,
                "icon": icon,
                "position": position,
                "new_tab": new_tab,
                "visibility": visibility,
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

        position = d.pop("position")

        new_tab = d.pop("new_tab")

        visibility = BrandMenuItemVisibility(d.pop("visibility"))

        external = d.pop("external")

        brand_menu_item = cls(
            id=id,
            label=label,
            url=url,
            icon=icon,
            position=position,
            new_tab=new_tab,
            visibility=visibility,
            external=external,
        )

        brand_menu_item.additional_properties = d
        return brand_menu_item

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
