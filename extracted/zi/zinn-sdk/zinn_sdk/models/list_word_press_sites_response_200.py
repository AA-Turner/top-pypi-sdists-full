from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.word_press_fleet_site import WordPressFleetSite


T = TypeVar("T", bound="ListWordPressSitesResponse200")


@_attrs_define
class ListWordPressSitesResponse200:
    """
    Attributes:
        data (list[WordPressFleetSite]):
        page (PageMeta):
    """

    data: list[WordPressFleetSite]
    page: PageMeta

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.word_press_fleet_site import WordPressFleetSite  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = WordPressFleetSite.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        list_word_press_sites_response_200 = cls(
            data=data,
            page=page,
        )

        return list_word_press_sites_response_200
