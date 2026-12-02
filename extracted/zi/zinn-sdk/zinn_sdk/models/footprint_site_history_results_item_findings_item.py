from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.footprint_site_history_results_item_findings_item_owner import (
    FootprintSiteHistoryResultsItemFindingsItemOwner,
)
from ..models.footprint_site_history_results_item_findings_item_severity import (
    FootprintSiteHistoryResultsItemFindingsItemSeverity,
)

T = TypeVar("T", bound="FootprintSiteHistoryResultsItemFindingsItem")


@_attrs_define
class FootprintSiteHistoryResultsItemFindingsItem:
    """
    Attributes:
        code (str): An opaque finding identifier the dashboard renders.
        severity (FootprintSiteHistoryResultsItemFindingsItemSeverity):
        owner (FootprintSiteHistoryResultsItemFindingsItemOwner):
        count (int): How many sites the finding covered.
        fix_action (str):
    """

    code: str
    severity: FootprintSiteHistoryResultsItemFindingsItemSeverity
    owner: FootprintSiteHistoryResultsItemFindingsItemOwner
    count: int
    fix_action: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity.value

        owner = self.owner.value

        count = self.count

        fix_action = self.fix_action

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "owner": owner,
                "count": count,
                "fix_action": fix_action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        severity = FootprintSiteHistoryResultsItemFindingsItemSeverity(d.pop("severity"))

        owner = FootprintSiteHistoryResultsItemFindingsItemOwner(d.pop("owner"))

        count = d.pop("count")

        fix_action = d.pop("fix_action")

        footprint_site_history_results_item_findings_item = cls(
            code=code,
            severity=severity,
            owner=owner,
            count=count,
            fix_action=fix_action,
        )

        footprint_site_history_results_item_findings_item.additional_properties = d
        return footprint_site_history_results_item_findings_item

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
