from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_import_status import EmailMarketingColdImportStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_address_check import EmailMarketingColdAddressCheck
    from ..models.email_marketing_cold_import_verdict import EmailMarketingColdImportVerdict
    from ..models.email_marketing_cold_import_verdict_counts import EmailMarketingColdImportVerdictCounts


T = TypeVar("T", bound="EmailMarketingColdImport")


@_attrs_define
class EmailMarketingColdImport:
    """
    Attributes:
        id (UUID):
        status (EmailMarketingColdImportStatus):
        rows_total (int):
        rows_checked (int):
        rows_added (int):
        rows_updated (int):
        rows_refused (int):
        verdict_counts (EmailMarketingColdImportVerdictCounts): One count per verdict.
        refused (list[EmailMarketingColdImportVerdict]):
        created_at (datetime.datetime):
        source_name (str | Unset):
        source (str | Unset): `gmail_addon` for people saved from a Gmail message, else empty.
        receiver_agreed (bool | Unset): The customer confirmed that these people agreed to receive emails.
        attested_by (str | Unset):
        finished_at (datetime.datetime | None | Unset):
        address_check (EmailMarketingColdAddressCheck | Unset): The address check of this import's leads (one GET of one
            import only). It runs with the org's own ZeroBounce key, one credit per address. The run is org-wide, so
            org_pending and to_check cover every pending lead of the org (not only this import); to_check is exactly what
            the next run sends to ZeroBounce (pending leads minus addresses with a fresh verdict).
        pool_opt_in (bool | Unset): CB-D3 the import shares to the shared lead pool.
        pool_labels (list[str] | Unset):
    """

    id: UUID
    status: EmailMarketingColdImportStatus
    rows_total: int
    rows_checked: int
    rows_added: int
    rows_updated: int
    rows_refused: int
    verdict_counts: EmailMarketingColdImportVerdictCounts
    refused: list[EmailMarketingColdImportVerdict]
    created_at: datetime.datetime
    source_name: str | Unset = UNSET
    source: str | Unset = UNSET
    receiver_agreed: bool | Unset = UNSET
    attested_by: str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    address_check: EmailMarketingColdAddressCheck | Unset = UNSET
    pool_opt_in: bool | Unset = UNSET
    pool_labels: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        rows_total = self.rows_total

        rows_checked = self.rows_checked

        rows_added = self.rows_added

        rows_updated = self.rows_updated

        rows_refused = self.rows_refused

        verdict_counts = self.verdict_counts.to_dict()

        refused = []
        for refused_item_data in self.refused:
            refused_item = refused_item_data.to_dict()
            refused.append(refused_item)

        created_at = self.created_at.isoformat()

        source_name = self.source_name

        source = self.source

        receiver_agreed = self.receiver_agreed

        attested_by = self.attested_by

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        address_check: dict[str, Any] | Unset = UNSET
        if not isinstance(self.address_check, Unset):
            address_check = self.address_check.to_dict()

        pool_opt_in = self.pool_opt_in

        pool_labels: list[str] | Unset = UNSET
        if not isinstance(self.pool_labels, Unset):
            pool_labels = self.pool_labels

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "rows_total": rows_total,
                "rows_checked": rows_checked,
                "rows_added": rows_added,
                "rows_updated": rows_updated,
                "rows_refused": rows_refused,
                "verdict_counts": verdict_counts,
                "refused": refused,
                "created_at": created_at,
            }
        )
        if source_name is not UNSET:
            field_dict["source_name"] = source_name
        if source is not UNSET:
            field_dict["source"] = source
        if receiver_agreed is not UNSET:
            field_dict["receiver_agreed"] = receiver_agreed
        if attested_by is not UNSET:
            field_dict["attested_by"] = attested_by
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if address_check is not UNSET:
            field_dict["address_check"] = address_check
        if pool_opt_in is not UNSET:
            field_dict["pool_opt_in"] = pool_opt_in
        if pool_labels is not UNSET:
            field_dict["pool_labels"] = pool_labels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_address_check import EmailMarketingColdAddressCheck  # noqa: PLC0415
        from ..models.email_marketing_cold_import_verdict import EmailMarketingColdImportVerdict  # noqa: PLC0415
        from ..models.email_marketing_cold_import_verdict_counts import EmailMarketingColdImportVerdictCounts  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = EmailMarketingColdImportStatus(d.pop("status"))

        rows_total = d.pop("rows_total")

        rows_checked = d.pop("rows_checked")

        rows_added = d.pop("rows_added")

        rows_updated = d.pop("rows_updated")

        rows_refused = d.pop("rows_refused")

        verdict_counts = EmailMarketingColdImportVerdictCounts.from_dict(d.pop("verdict_counts"))

        refused = []
        _refused = d.pop("refused")
        for refused_item_data in _refused:
            refused_item = EmailMarketingColdImportVerdict.from_dict(refused_item_data)

            refused.append(refused_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        source_name = d.pop("source_name", UNSET)

        source = d.pop("source", UNSET)

        receiver_agreed = d.pop("receiver_agreed", UNSET)

        attested_by = d.pop("attested_by", UNSET)

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        _address_check = d.pop("address_check", UNSET)
        address_check: EmailMarketingColdAddressCheck | Unset
        if isinstance(_address_check, Unset):
            address_check = UNSET
        else:
            address_check = EmailMarketingColdAddressCheck.from_dict(_address_check)

        pool_opt_in = d.pop("pool_opt_in", UNSET)

        pool_labels = cast(list[str], d.pop("pool_labels", UNSET))

        email_marketing_cold_import = cls(
            id=id,
            status=status,
            rows_total=rows_total,
            rows_checked=rows_checked,
            rows_added=rows_added,
            rows_updated=rows_updated,
            rows_refused=rows_refused,
            verdict_counts=verdict_counts,
            refused=refused,
            created_at=created_at,
            source_name=source_name,
            source=source,
            receiver_agreed=receiver_agreed,
            attested_by=attested_by,
            finished_at=finished_at,
            address_check=address_check,
            pool_opt_in=pool_opt_in,
            pool_labels=pool_labels,
        )

        email_marketing_cold_import.additional_properties = d
        return email_marketing_cold_import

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
