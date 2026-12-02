from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.managed_host import ManagedHost
    from ..models.managed_host_estate_summary import ManagedHostEstateSummary
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="ManagedHostList")


@_attrs_define
class ManagedHostList:
    """Cursor-paginated. `summary` is present on the **first** page only, so the tiles describe the estate rather than
    changing as you scroll.

        Attributes:
            data (list[ManagedHost]):
            page (PageMeta):
            summary (ManagedHostEstateSummary | Unset): Estate-wide counts for the tiles above the table — the estate, not
                the first page.
    """

    data: list[ManagedHost]
    page: PageMeta
    summary: ManagedHostEstateSummary | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.managed_host import ManagedHost  # noqa: PLC0415
        from ..models.managed_host_estate_summary import ManagedHostEstateSummary  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ManagedHost.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        _summary = d.pop("summary", UNSET)
        summary: ManagedHostEstateSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = ManagedHostEstateSummary.from_dict(_summary)

        managed_host_list = cls(
            data=data,
            page=page,
            summary=summary,
        )

        managed_host_list.additional_properties = d
        return managed_host_list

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
