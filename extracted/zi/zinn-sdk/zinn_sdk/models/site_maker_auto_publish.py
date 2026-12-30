from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_maker_publish_wish import SiteMakerPublishWish


T = TypeVar("T", bound="SiteMakerAutoPublish")


@_attrs_define
class SiteMakerAutoPublish:
    """Whether this draft goes online by itself on a site created with `ai_build_id`, and how far the newest such request
    is.

        Attributes:
            offered (bool): Whether this organisation can send `ai_build_id` when it creates a site.
            wish (None | SiteMakerPublishWish):
    """

    offered: bool
    wish: None | SiteMakerPublishWish
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_maker_publish_wish import SiteMakerPublishWish  # noqa: PLC0415

        offered = self.offered

        wish: dict[str, Any] | None
        if isinstance(self.wish, SiteMakerPublishWish):
            wish = self.wish.to_dict()
        else:
            wish = self.wish

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered": offered,
                "wish": wish,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_publish_wish import SiteMakerPublishWish  # noqa: PLC0415

        d = dict(src_dict)
        offered = d.pop("offered")

        def _parse_wish(data: object) -> None | SiteMakerPublishWish:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                wish_type_0 = SiteMakerPublishWish.from_dict(data)

                return wish_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMakerPublishWish, data)

        wish = _parse_wish(d.pop("wish"))

        site_maker_auto_publish = cls(
            offered=offered,
            wish=wish,
        )

        site_maker_auto_publish.additional_properties = d
        return site_maker_auto_publish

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
