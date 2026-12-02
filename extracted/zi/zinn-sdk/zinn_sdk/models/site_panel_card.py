from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePanelCard")


@_attrs_define
class SitePanelCard:
    """One card the platform is currently showing on hosted sites' dashboards.

    Attributes:
        id (str): The card's stable slug.
        title (str):
        body (str):
        cta_label (str):
        cta_url (str):
    """

    id: str
    title: str
    body: str
    cta_label: str
    cta_url: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        title = self.title

        body = self.body

        cta_label = self.cta_label

        cta_url = self.cta_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "title": title,
                "body": body,
                "cta_label": cta_label,
                "cta_url": cta_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        title = d.pop("title")

        body = d.pop("body")

        cta_label = d.pop("cta_label")

        cta_url = d.pop("cta_url")

        site_panel_card = cls(
            id=id,
            title=title,
            body=body,
            cta_label=cta_label,
            cta_url=cta_url,
        )

        return site_panel_card
