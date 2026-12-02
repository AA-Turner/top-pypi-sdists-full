from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_own_domain_diagnosis_expected_records_item import SiteOwnDomainDiagnosisExpectedRecordsItem


T = TypeVar("T", bound="SiteOwnDomainDiagnosisExpected")


@_attrs_define
class SiteOwnDomainDiagnosisExpected:
    """
    Attributes:
        nameservers (list[str] | Unset):
        records (list[SiteOwnDomainDiagnosisExpectedRecordsItem] | Unset):
    """

    nameservers: list[str] | Unset = UNSET
    records: list[SiteOwnDomainDiagnosisExpectedRecordsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        records: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.records, Unset):
            records = []
            for records_item_data in self.records:
                records_item = records_item_data.to_dict()
                records.append(records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if records is not UNSET:
            field_dict["records"] = records

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_domain_diagnosis_expected_records_item import SiteOwnDomainDiagnosisExpectedRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        _records = d.pop("records", UNSET)
        records: list[SiteOwnDomainDiagnosisExpectedRecordsItem] | Unset = UNSET
        if _records is not UNSET:
            records = []
            for records_item_data in _records:
                records_item = SiteOwnDomainDiagnosisExpectedRecordsItem.from_dict(records_item_data)

                records.append(records_item)

        site_own_domain_diagnosis_expected = cls(
            nameservers=nameservers,
            records=records,
        )

        site_own_domain_diagnosis_expected.additional_properties = d
        return site_own_domain_diagnosis_expected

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
