from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_connection_page_plan_source import SyndicationConnectionPagePlanSource

T = TypeVar("T", bound="SyndicationConnectionPagePlan")


@_attrs_define
class SyndicationConnectionPagePlan:
    """The org's Zinn® Social plan. source is plan, free, hosting (a hosting customer on Free, 25% off paid plans), staff
    or none. channels_limit -1 is unlimited.

        Attributes:
            source (SyndicationConnectionPagePlanSource):
            channels_limit (int):
            channels_used (int):
            hosting_discount_percent (int):
    """

    source: SyndicationConnectionPagePlanSource
    channels_limit: int
    channels_used: int
    hosting_discount_percent: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        channels_limit = self.channels_limit

        channels_used = self.channels_used

        hosting_discount_percent = self.hosting_discount_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "channels_limit": channels_limit,
                "channels_used": channels_used,
                "hosting_discount_percent": hosting_discount_percent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = SyndicationConnectionPagePlanSource(d.pop("source"))

        channels_limit = d.pop("channels_limit")

        channels_used = d.pop("channels_used")

        hosting_discount_percent = d.pop("hosting_discount_percent")

        syndication_connection_page_plan = cls(
            source=source,
            channels_limit=channels_limit,
            channels_used=channels_used,
            hosting_discount_percent=hosting_discount_percent,
        )

        syndication_connection_page_plan.additional_properties = d
        return syndication_connection_page_plan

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
