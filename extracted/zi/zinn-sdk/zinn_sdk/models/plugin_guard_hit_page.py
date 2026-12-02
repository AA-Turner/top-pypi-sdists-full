from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.plugin_guard_hit import PluginGuardHit
    from ..models.plugin_guard_hit_page_page import PluginGuardHitPagePage


T = TypeVar("T", bound="PluginGuardHitPage")


@_attrs_define
class PluginGuardHitPage:
    """
    Attributes:
        data (list[PluginGuardHit]):
        page (PluginGuardHitPagePage):
    """

    data: list[PluginGuardHit]
    page: PluginGuardHitPagePage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_guard_hit import PluginGuardHit  # noqa: PLC0415
        from ..models.plugin_guard_hit_page_page import PluginGuardHitPagePage  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = PluginGuardHit.from_dict(data_item_data)

            data.append(data_item)

        page = PluginGuardHitPagePage.from_dict(d.pop("page"))

        plugin_guard_hit_page = cls(
            data=data,
            page=page,
        )

        plugin_guard_hit_page.additional_properties = d
        return plugin_guard_hit_page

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
