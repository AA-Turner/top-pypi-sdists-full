from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_vet_summary import DomainVetSummary


T = TypeVar("T", bound="DomainVetBulkRequested")


@_attrs_define
class DomainVetBulkRequested:
    """
    Attributes:
        reports (list[DomainVetSummary]):
        created (int): New reports started (each took one credit).
        reused (int): Recent reports returned free.
    """

    reports: list[DomainVetSummary]
    created: int
    reused: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        created = self.created

        reused = self.reused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reports": reports,
                "created": created,
                "reused": reused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_vet_summary import DomainVetSummary  # noqa: PLC0415

        d = dict(src_dict)
        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = DomainVetSummary.from_dict(reports_item_data)

            reports.append(reports_item)

        created = d.pop("created")

        reused = d.pop("reused")

        domain_vet_bulk_requested = cls(
            reports=reports,
            created=created,
            reused=reused,
        )

        domain_vet_bulk_requested.additional_properties = d
        return domain_vet_bulk_requested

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
