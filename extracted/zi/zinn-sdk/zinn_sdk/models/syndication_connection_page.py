from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.syndication_connection import SyndicationConnection
    from ..models.syndication_connection_page_plan import SyndicationConnectionPagePlan


T = TypeVar("T", bound="SyndicationConnectionPage")


@_attrs_define
class SyndicationConnectionPage:
    """
    Attributes:
        items (list[SyndicationConnection]):
        total (int):
        plan (SyndicationConnectionPagePlan | Unset): The org's Zinn® Social plan. source is plan, free, hosting (a
            hosting customer on Free, 25% off paid plans), staff or none. channels_limit -1 is unlimited. workspaces_limit
            is how many client workspaces (client orgs) the org's OWN plan sells: -1 unlimited, 0 none (Free, Creator and
            Pro sell only the customer's own workspace); workspaces_used is how many are open.
    """

    items: list[SyndicationConnection]
    total: int
    plan: SyndicationConnectionPagePlan | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        plan: dict[str, Any] | Unset = UNSET
        if not isinstance(self.plan, Unset):
            plan = self.plan.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
            }
        )
        if plan is not UNSET:
            field_dict["plan"] = plan

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_connection import SyndicationConnection  # noqa: PLC0415
        from ..models.syndication_connection_page_plan import SyndicationConnectionPagePlan  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SyndicationConnection.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        _plan = d.pop("plan", UNSET)
        plan: SyndicationConnectionPagePlan | Unset
        if isinstance(_plan, Unset):
            plan = UNSET
        else:
            plan = SyndicationConnectionPagePlan.from_dict(_plan)

        syndication_connection_page = cls(
            items=items,
            total=total,
            plan=plan,
        )

        syndication_connection_page.additional_properties = d
        return syndication_connection_page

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
