from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_seo_overview_summary import AgencySeoOverviewSummary
    from ..models.agency_seo_site import AgencySeoSite
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="AgencySeoOverview")


@_attrs_define
class AgencySeoOverview:
    """
    Attributes:
        data (list[AgencySeoSite]):
        page (PageMeta):
        summary (AgencySeoOverviewSummary):
    """

    data: list[AgencySeoSite]
    page: PageMeta
    summary: AgencySeoOverviewSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_seo_overview_summary import AgencySeoOverviewSummary  # noqa: PLC0415
        from ..models.agency_seo_site import AgencySeoSite  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AgencySeoSite.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        summary = AgencySeoOverviewSummary.from_dict(d.pop("summary"))

        agency_seo_overview = cls(
            data=data,
            page=page,
            summary=summary,
        )

        agency_seo_overview.additional_properties = d
        return agency_seo_overview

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
