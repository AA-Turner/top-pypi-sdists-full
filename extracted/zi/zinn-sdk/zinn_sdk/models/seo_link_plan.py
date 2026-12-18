from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_link_plan_month import SeoLinkPlanMonth
    from ..models.seo_planned_link import SeoPlannedLink


T = TypeVar("T", bound="SeoLinkPlan")


@_attrs_define
class SeoLinkPlan:
    """
    Attributes:
        policy_id (UUID):
        domain (str):
        brand (str):
        active (bool):
        paused (bool):
        bookmark_channel_ready (bool): True when this brand has a ready Pinterest or Bluesky channel in Zinn® Social,
            which posts its social bookmarks. False means the dashboard asks the customer to connect one; its bookmarks wait
            until then.
        months (list[str]): Built months, newest first.
        month (None | SeoLinkPlanMonth):
        links (list[SeoPlannedLink]):
    """

    policy_id: UUID
    domain: str
    brand: str
    active: bool
    paused: bool
    bookmark_channel_ready: bool
    months: list[str]
    month: None | SeoLinkPlanMonth
    links: list[SeoPlannedLink]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_link_plan_month import SeoLinkPlanMonth  # noqa: PLC0415

        policy_id = str(self.policy_id)

        domain = self.domain

        brand = self.brand

        active = self.active

        paused = self.paused

        bookmark_channel_ready = self.bookmark_channel_ready

        months = self.months

        month: dict[str, Any] | None
        if isinstance(self.month, SeoLinkPlanMonth):
            month = self.month.to_dict()
        else:
            month = self.month

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "policy_id": policy_id,
                "domain": domain,
                "brand": brand,
                "active": active,
                "paused": paused,
                "bookmark_channel_ready": bookmark_channel_ready,
                "months": months,
                "month": month,
                "links": links,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_link_plan_month import SeoLinkPlanMonth  # noqa: PLC0415
        from ..models.seo_planned_link import SeoPlannedLink  # noqa: PLC0415

        d = dict(src_dict)
        policy_id = UUID(d.pop("policy_id"))

        domain = d.pop("domain")

        brand = d.pop("brand")

        active = d.pop("active")

        paused = d.pop("paused")

        bookmark_channel_ready = d.pop("bookmark_channel_ready")

        months = cast(list[str], d.pop("months"))

        def _parse_month(data: object) -> None | SeoLinkPlanMonth:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                month_type_1 = SeoLinkPlanMonth.from_dict(data)

                return month_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoLinkPlanMonth, data)

        month = _parse_month(d.pop("month"))

        links = []
        _links = d.pop("links")
        for links_item_data in _links:
            links_item = SeoPlannedLink.from_dict(links_item_data)

            links.append(links_item)

        seo_link_plan = cls(
            policy_id=policy_id,
            domain=domain,
            brand=brand,
            active=active,
            paused=paused,
            bookmark_channel_ready=bookmark_channel_ready,
            months=months,
            month=month,
            links=links,
        )

        seo_link_plan.additional_properties = d
        return seo_link_plan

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
