from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_word_press_role import SiteWordPressRole


T = TypeVar("T", bound="SiteWordPressRoleList")


@_attrs_define
class SiteWordPressRoleList:
    """The roles a site's WordPress defines — the install's own, including any a plugin added, rather than a hardcoded list
    of WordPress's five defaults.

        Attributes:
            data (list[SiteWordPressRole]): The roles the install defines.
    """

    data: list[SiteWordPressRole]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_role import SiteWordPressRole  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteWordPressRole.from_dict(data_item_data)

            data.append(data_item)

        site_word_press_role_list = cls(
            data=data,
        )

        return site_word_press_role_list
