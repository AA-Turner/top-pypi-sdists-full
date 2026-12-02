from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_health_findings_item_record import EmailMarketingSenderHealthFindingsItemRecord
from ..models.email_marketing_sender_health_findings_item_severity import EmailMarketingSenderHealthFindingsItemSeverity
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingSenderHealthFindingsItem")


@_attrs_define
class EmailMarketingSenderHealthFindingsItem:
    """
    Attributes:
        code (str):
        severity (EmailMarketingSenderHealthFindingsItemSeverity):
        record (EmailMarketingSenderHealthFindingsItemRecord):
        name (str | Unset):
        expected (str | Unset):
        found (str | Unset):
    """

    code: str
    severity: EmailMarketingSenderHealthFindingsItemSeverity
    record: EmailMarketingSenderHealthFindingsItemRecord
    name: str | Unset = UNSET
    expected: str | Unset = UNSET
    found: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity.value

        record = self.record.value

        name = self.name

        expected = self.expected

        found = self.found

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "record": record,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if expected is not UNSET:
            field_dict["expected"] = expected
        if found is not UNSET:
            field_dict["found"] = found

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        severity = EmailMarketingSenderHealthFindingsItemSeverity(d.pop("severity"))

        record = EmailMarketingSenderHealthFindingsItemRecord(d.pop("record"))

        name = d.pop("name", UNSET)

        expected = d.pop("expected", UNSET)

        found = d.pop("found", UNSET)

        email_marketing_sender_health_findings_item = cls(
            code=code,
            severity=severity,
            record=record,
            name=name,
            expected=expected,
            found=found,
        )

        email_marketing_sender_health_findings_item.additional_properties = d
        return email_marketing_sender_health_findings_item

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
