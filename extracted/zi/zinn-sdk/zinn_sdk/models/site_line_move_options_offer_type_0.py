from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteLineMoveOptionsOfferType0")


@_attrs_define
class SiteLineMoveOptionsOfferType0:
    """P1-135: we suggested moving this Footprint-Free site to Mainstream because it passed `threshold` human page views
    over 30 days. `null` when never offered or dismissed.

        Attributes:
            page_views_30d (int):
            threshold (int):
            offered_at (datetime.datetime):
    """

    page_views_30d: int
    threshold: int
    offered_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        page_views_30d = self.page_views_30d

        threshold = self.threshold

        offered_at = self.offered_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "page_views_30d": page_views_30d,
                "threshold": threshold,
                "offered_at": offered_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        page_views_30d = d.pop("page_views_30d")

        threshold = d.pop("threshold")

        offered_at = datetime.datetime.fromisoformat(d.pop("offered_at"))

        site_line_move_options_offer_type_0 = cls(
            page_views_30d=page_views_30d,
            threshold=threshold,
            offered_at=offered_at,
        )

        site_line_move_options_offer_type_0.additional_properties = d
        return site_line_move_options_offer_type_0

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
