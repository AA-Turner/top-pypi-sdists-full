from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_section_key import ClientReportSectionKey

if TYPE_CHECKING:
    from ..models.client_report_allowance import ClientReportAllowance


T = TypeVar("T", bound="ClientReportsOverview")


@_attrs_define
class ClientReportsOverview:
    """
    Attributes:
        allowance (ClientReportAllowance):
        sections (list[ClientReportSectionKey]): Every section a report can carry, in print order.
        sections_with_data (list[ClientReportSectionKey]):
    """

    allowance: ClientReportAllowance
    sections: list[ClientReportSectionKey]
    sections_with_data: list[ClientReportSectionKey]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowance = self.allowance.to_dict()

        sections = []
        for sections_item_data in self.sections:
            sections_item = sections_item_data.value
            sections.append(sections_item)

        sections_with_data = []
        for sections_with_data_item_data in self.sections_with_data:
            sections_with_data_item = sections_with_data_item_data.value
            sections_with_data.append(sections_with_data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowance": allowance,
                "sections": sections,
                "sections_with_data": sections_with_data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_report_allowance import ClientReportAllowance  # noqa: PLC0415

        d = dict(src_dict)
        allowance = ClientReportAllowance.from_dict(d.pop("allowance"))

        sections = []
        _sections = d.pop("sections")
        for sections_item_data in _sections:
            sections_item = ClientReportSectionKey(sections_item_data)

            sections.append(sections_item)

        sections_with_data = []
        _sections_with_data = d.pop("sections_with_data")
        for sections_with_data_item_data in _sections_with_data:
            sections_with_data_item = ClientReportSectionKey(sections_with_data_item_data)

            sections_with_data.append(sections_with_data_item)

        client_reports_overview = cls(
            allowance=allowance,
            sections=sections,
            sections_with_data=sections_with_data,
        )

        client_reports_overview.additional_properties = d
        return client_reports_overview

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
