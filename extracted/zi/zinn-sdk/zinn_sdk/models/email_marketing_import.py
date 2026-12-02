from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_import_basis import EmailMarketingImportBasis

if TYPE_CHECKING:
    from ..models.email_marketing_import_rejected_sample_item import EmailMarketingImportRejectedSampleItem


T = TypeVar("T", bound="EmailMarketingImport")


@_attrs_define
class EmailMarketingImport:
    """
    Attributes:
        id (UUID):
        source_name (str):
        basis (EmailMarketingImportBasis):
        attestation (str):
        attested_by (str):
        rows_total (int):
        rows_added (int):
        rows_updated (int):
        rows_suppressed (int):
        rows_rejected (int):
        rejected_sample (list[EmailMarketingImportRejectedSampleItem]):
        created_at (datetime.datetime):
    """

    id: UUID
    source_name: str
    basis: EmailMarketingImportBasis
    attestation: str
    attested_by: str
    rows_total: int
    rows_added: int
    rows_updated: int
    rows_suppressed: int
    rows_rejected: int
    rejected_sample: list[EmailMarketingImportRejectedSampleItem]
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        source_name = self.source_name

        basis = self.basis.value

        attestation = self.attestation

        attested_by = self.attested_by

        rows_total = self.rows_total

        rows_added = self.rows_added

        rows_updated = self.rows_updated

        rows_suppressed = self.rows_suppressed

        rows_rejected = self.rows_rejected

        rejected_sample = []
        for rejected_sample_item_data in self.rejected_sample:
            rejected_sample_item = rejected_sample_item_data.to_dict()
            rejected_sample.append(rejected_sample_item)

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source_name": source_name,
                "basis": basis,
                "attestation": attestation,
                "attested_by": attested_by,
                "rows_total": rows_total,
                "rows_added": rows_added,
                "rows_updated": rows_updated,
                "rows_suppressed": rows_suppressed,
                "rows_rejected": rows_rejected,
                "rejected_sample": rejected_sample,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_import_rejected_sample_item import EmailMarketingImportRejectedSampleItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source_name = d.pop("source_name")

        basis = EmailMarketingImportBasis(d.pop("basis"))

        attestation = d.pop("attestation")

        attested_by = d.pop("attested_by")

        rows_total = d.pop("rows_total")

        rows_added = d.pop("rows_added")

        rows_updated = d.pop("rows_updated")

        rows_suppressed = d.pop("rows_suppressed")

        rows_rejected = d.pop("rows_rejected")

        rejected_sample = []
        _rejected_sample = d.pop("rejected_sample")
        for rejected_sample_item_data in _rejected_sample:
            rejected_sample_item = EmailMarketingImportRejectedSampleItem.from_dict(rejected_sample_item_data)

            rejected_sample.append(rejected_sample_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        email_marketing_import = cls(
            id=id,
            source_name=source_name,
            basis=basis,
            attestation=attestation,
            attested_by=attested_by,
            rows_total=rows_total,
            rows_added=rows_added,
            rows_updated=rows_updated,
            rows_suppressed=rows_suppressed,
            rows_rejected=rows_rejected,
            rejected_sample=rejected_sample,
            created_at=created_at,
        )

        email_marketing_import.additional_properties = d
        return email_marketing_import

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
