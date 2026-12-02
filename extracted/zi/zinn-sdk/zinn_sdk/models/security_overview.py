from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.security_overview_row import SecurityOverviewRow
    from ..models.security_summary import SecuritySummary


T = TypeVar("T", bound="SecurityOverview")


@_attrs_define
class SecurityOverview:
    """One page of the triage queue. `data` preserves the server's infected → scanning → clean ordering, which is part of
    the contract.

        Attributes:
            summary (SecuritySummary): Counts over **every** site on the platform, not over the returned page. `suspended`
                counts only sites this ladder suspended.
            data (list[SecurityOverviewRow]):
            page (PageMeta):
    """

    summary: SecuritySummary
    data: list[SecurityOverviewRow]
    page: PageMeta
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        summary = self.summary.to_dict()

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "summary": summary,
                "data": data,
                "page": page,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.security_overview_row import SecurityOverviewRow  # noqa: PLC0415
        from ..models.security_summary import SecuritySummary  # noqa: PLC0415

        d = dict(src_dict)
        summary = SecuritySummary.from_dict(d.pop("summary"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SecurityOverviewRow.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        security_overview = cls(
            summary=summary,
            data=data,
            page=page,
        )

        security_overview.additional_properties = d
        return security_overview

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
