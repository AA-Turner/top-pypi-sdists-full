from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePanelLink")


@_attrs_define
class SitePanelLink:
    """A link under the plan widget, or an item in the admin bar's Hosting menu.

    Attributes:
        id (str):
        label (str):
        url (str):
    """

    id: str
    label: str
    url: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        url = self.url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "label": label,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        url = d.pop("url")

        site_panel_link = cls(
            id=id,
            label=label,
            url=url,
        )

        return site_panel_link
