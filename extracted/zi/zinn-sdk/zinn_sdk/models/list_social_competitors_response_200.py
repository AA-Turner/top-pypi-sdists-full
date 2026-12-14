from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_competitor import SocialCompetitor


T = TypeVar("T", bound="ListSocialCompetitorsResponse200")


@_attrs_define
class ListSocialCompetitorsResponse200:
    """
    Attributes:
        allowed (bool): Whether the plan includes competitor benchmarks (Pro, Agency and Enterprise). When false the
            panel shows an upgrade prompt; accounts added before stay listed but are not read.
        items (list[SocialCompetitor]):
        cap (int): Most competitors one workspace may add (own accounts do not count).
        networks (list[str]): Networks that can be benchmarked.
    """

    allowed: bool
    items: list[SocialCompetitor]
    cap: int
    networks: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        cap = self.cap

        networks = self.networks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed": allowed,
                "items": items,
                "cap": cap,
                "networks": networks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_competitor import SocialCompetitor  # noqa: PLC0415

        d = dict(src_dict)
        allowed = d.pop("allowed")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SocialCompetitor.from_dict(items_item_data)

            items.append(items_item)

        cap = d.pop("cap")

        networks = cast(list[str], d.pop("networks"))

        list_social_competitors_response_200 = cls(
            allowed=allowed,
            items=items,
            cap=cap,
            networks=networks,
        )

        list_social_competitors_response_200.additional_properties = d
        return list_social_competitors_response_200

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
