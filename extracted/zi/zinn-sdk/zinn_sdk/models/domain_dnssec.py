from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_dnssec_status import DomainDnssecStatus

if TYPE_CHECKING:
    from ..models.domain_dnssec_ds_records_item import DomainDnssecDsRecordsItem


T = TypeVar("T", bound="DomainDnssec")


@_attrs_define
class DomainDnssec:
    """DNSSEC for one zone at its DNS network (P6e-017).

    Attributes:
        status (DomainDnssecStatus):
        detail (str): What the zone is waiting for, in English (the card translates by status).
        hosted (bool): Whether the zone's DNS is hosted with us (DNSSEC is switched on where the DNS is hosted).
        available (bool):
        unavailable_reason (None | str): Refusal key when not available.
        ds_records (list[DomainDnssecDsRecordsItem]):
        publishes_ds_for_you (bool):
        changed_at (datetime.datetime | None):
        verified_at (datetime.datetime | None): When the parent's DS was last seen matching (status on).
    """

    status: DomainDnssecStatus
    detail: str
    hosted: bool
    available: bool
    unavailable_reason: None | str
    ds_records: list[DomainDnssecDsRecordsItem]
    publishes_ds_for_you: bool
    changed_at: datetime.datetime | None
    verified_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        detail = self.detail

        hosted = self.hosted

        available = self.available

        unavailable_reason: None | str
        unavailable_reason = self.unavailable_reason

        ds_records = []
        for ds_records_item_data in self.ds_records:
            ds_records_item = ds_records_item_data.to_dict()
            ds_records.append(ds_records_item)

        publishes_ds_for_you = self.publishes_ds_for_you

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "detail": detail,
                "hosted": hosted,
                "available": available,
                "unavailable_reason": unavailable_reason,
                "ds_records": ds_records,
                "publishes_ds_for_you": publishes_ds_for_you,
                "changed_at": changed_at,
                "verified_at": verified_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_dnssec_ds_records_item import DomainDnssecDsRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        status = DomainDnssecStatus(d.pop("status"))

        detail = d.pop("detail")

        hosted = d.pop("hosted")

        available = d.pop("available")

        def _parse_unavailable_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        unavailable_reason = _parse_unavailable_reason(d.pop("unavailable_reason"))

        ds_records = []
        _ds_records = d.pop("ds_records")
        for ds_records_item_data in _ds_records:
            ds_records_item = DomainDnssecDsRecordsItem.from_dict(ds_records_item_data)

            ds_records.append(ds_records_item)

        publishes_ds_for_you = d.pop("publishes_ds_for_you")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        domain_dnssec = cls(
            status=status,
            detail=detail,
            hosted=hosted,
            available=available,
            unavailable_reason=unavailable_reason,
            ds_records=ds_records,
            publishes_ds_for_you=publishes_ds_for_you,
            changed_at=changed_at,
            verified_at=verified_at,
        )

        domain_dnssec.additional_properties = d
        return domain_dnssec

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
