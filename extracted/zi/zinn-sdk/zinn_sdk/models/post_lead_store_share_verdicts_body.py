from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_lead_store_share_verdicts_body_report_item import PostLeadStoreShareVerdictsBodyReportItem


T = TypeVar("T", bound="PostLeadStoreShareVerdictsBody")


@_attrs_define
class PostLeadStoreShareVerdictsBody:
    """
    Attributes:
        lookup (list[str] | Unset):
        report (list[PostLeadStoreShareVerdictsBodyReportItem] | Unset):
    """

    lookup: list[str] | Unset = UNSET
    report: list[PostLeadStoreShareVerdictsBodyReportItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lookup: list[str] | Unset = UNSET
        if not isinstance(self.lookup, Unset):
            lookup = self.lookup

        report: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.report, Unset):
            report = []
            for report_item_data in self.report:
                report_item = report_item_data.to_dict()
                report.append(report_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if lookup is not UNSET:
            field_dict["lookup"] = lookup
        if report is not UNSET:
            field_dict["report"] = report

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_verdicts_body_report_item import PostLeadStoreShareVerdictsBodyReportItem  # noqa: PLC0415

        d = dict(src_dict)
        lookup = cast(list[str], d.pop("lookup", UNSET))

        _report = d.pop("report", UNSET)
        report: list[PostLeadStoreShareVerdictsBodyReportItem] | Unset = UNSET
        if _report is not UNSET:
            report = []
            for report_item_data in _report:
                report_item = PostLeadStoreShareVerdictsBodyReportItem.from_dict(report_item_data)

                report.append(report_item)

        post_lead_store_share_verdicts_body = cls(
            lookup=lookup,
            report=report,
        )

        post_lead_store_share_verdicts_body.additional_properties = d
        return post_lead_store_share_verdicts_body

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
