from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.reseller_client import ResellerClient
    from ..models.reseller_client_counts import ResellerClientCounts


T = TypeVar("T", bound="ResellerClientPage")


@_attrs_define
class ResellerClientPage:
    """
    Attributes:
        data (list[ResellerClient]):
        page (PageMeta):
        counts (ResellerClientCounts): How many of your clients are in each status, across the whole list.
    """

    data: list[ResellerClient]
    page: PageMeta
    counts: ResellerClientCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.reseller_client import ResellerClient  # noqa: PLC0415
        from ..models.reseller_client_counts import ResellerClientCounts  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ResellerClient.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        counts = ResellerClientCounts.from_dict(d.pop("counts"))

        reseller_client_page = cls(
            data=data,
            page=page,
            counts=counts,
        )

        reseller_client_page.additional_properties = d
        return reseller_client_page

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
