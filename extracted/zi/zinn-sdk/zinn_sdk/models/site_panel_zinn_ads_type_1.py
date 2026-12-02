from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePanelZinnAdsType1")


@_attrs_define
class SitePanelZinnAdsType1:
    """
    Attributes:
        url (str):  Example: https://zinndigital.com/pl/oprogramowanie-do-zarzadzania-reklamami.
    """

    url: str

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        site_panel_zinn_ads_type_1 = cls(
            url=url,
        )

        return site_panel_zinn_ads_type_1
