from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_bought_link import SeoBoughtLink
    from ..models.seo_link_plan import SeoLinkPlan


T = TypeVar("T", bound="SeoLinkPlanList")


@_attrs_define
class SeoLinkPlanList:
    """
    Attributes:
        plans (list[SeoLinkPlan]):
        bought_links (list[SeoBoughtLink]): Links you bought on Zinn Hub® for these domains (all of them with no
            `domain`), newest first.
    """

    plans: list[SeoLinkPlan]
    bought_links: list[SeoBoughtLink]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        bought_links = []
        for bought_links_item_data in self.bought_links:
            bought_links_item = bought_links_item_data.to_dict()
            bought_links.append(bought_links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plans": plans,
                "bought_links": bought_links,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_bought_link import SeoBoughtLink  # noqa: PLC0415
        from ..models.seo_link_plan import SeoLinkPlan  # noqa: PLC0415

        d = dict(src_dict)
        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = SeoLinkPlan.from_dict(plans_item_data)

            plans.append(plans_item)

        bought_links = []
        _bought_links = d.pop("bought_links")
        for bought_links_item_data in _bought_links:
            bought_links_item = SeoBoughtLink.from_dict(bought_links_item_data)

            bought_links.append(bought_links_item)

        seo_link_plan_list = cls(
            plans=plans,
            bought_links=bought_links,
        )

        seo_link_plan_list.additional_properties = d
        return seo_link_plan_list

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
