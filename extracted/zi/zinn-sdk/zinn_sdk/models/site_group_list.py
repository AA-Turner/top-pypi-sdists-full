from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_group import SiteGroup


T = TypeVar("T", bound="SiteGroupList")


@_attrs_define
class SiteGroupList:
    """
    Attributes:
        items (list[SiteGroup]):
        can_create (bool): Whether any organisation in scope sells `site_groups`. The screen renders the create control
            as ABSENT rather than disabled when this is false — an inert button that never explains itself is a placeholder
            with a tooltip.
        colours (list[str]):
    """

    items: list[SiteGroup]
    can_create: bool
    colours: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        can_create = self.can_create

        colours = self.colours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "can_create": can_create,
                "colours": colours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_group import SiteGroup  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SiteGroup.from_dict(items_item_data)

            items.append(items_item)

        can_create = d.pop("can_create")

        colours = cast(list[str], d.pop("colours"))

        site_group_list = cls(
            items=items,
            can_create=can_create,
            colours=colours,
        )

        site_group_list.additional_properties = d
        return site_group_list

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
