from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_shield_claim_status import AdsShieldClaimStatus

T = TypeVar("T", bound="AdsShieldClaim")


@_attrs_define
class AdsShieldClaim:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        account (str): The Google Ads customer id.
        account_label (str):
        month (str):
        status (AdsShieldClaimStatus):
        clicks (int):
        estimated_cost_minor (int):
        currency (str):
        filed_at (datetime.datetime | None):
        reference (str):
        credited_minor (int | None): Google's invalid-activity credit for the month, integer minor units of `currency`:
            read from the account's invoices, or recorded by a person from Google's answer (`credit_note` =
            `recorded_by_person`). `0` once declined; null = no answer yet.
        credit_checked_at (datetime.datetime | None):
        credit_note (str): `no_monthly_invoicing` when the account has no invoices to read (record Google's answer by
            hand); `no_credit_on_invoices` when the three invoices after the month closed with no credit (declined);
            `recorded_by_person` when a person recorded it.
        google_form_url (str): Google's invalid-click investigation form.
    """

    id: UUID
    connection_id: UUID
    account: str
    account_label: str
    month: str
    status: AdsShieldClaimStatus
    clicks: int
    estimated_cost_minor: int
    currency: str
    filed_at: datetime.datetime | None
    reference: str
    credited_minor: int | None
    credit_checked_at: datetime.datetime | None
    credit_note: str
    google_form_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        account = self.account

        account_label = self.account_label

        month = self.month

        status = self.status.value

        clicks = self.clicks

        estimated_cost_minor = self.estimated_cost_minor

        currency = self.currency

        filed_at: None | str
        if isinstance(self.filed_at, datetime.datetime):
            filed_at = self.filed_at.isoformat()
        else:
            filed_at = self.filed_at

        reference = self.reference

        credited_minor: int | None
        credited_minor = self.credited_minor

        credit_checked_at: None | str
        if isinstance(self.credit_checked_at, datetime.datetime):
            credit_checked_at = self.credit_checked_at.isoformat()
        else:
            credit_checked_at = self.credit_checked_at

        credit_note = self.credit_note

        google_form_url = self.google_form_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "account": account,
                "account_label": account_label,
                "month": month,
                "status": status,
                "clicks": clicks,
                "estimated_cost_minor": estimated_cost_minor,
                "currency": currency,
                "filed_at": filed_at,
                "reference": reference,
                "credited_minor": credited_minor,
                "credit_checked_at": credit_checked_at,
                "credit_note": credit_note,
                "google_form_url": google_form_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        account = d.pop("account")

        account_label = d.pop("account_label")

        month = d.pop("month")

        status = AdsShieldClaimStatus(d.pop("status"))

        clicks = d.pop("clicks")

        estimated_cost_minor = d.pop("estimated_cost_minor")

        currency = d.pop("currency")

        def _parse_filed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                filed_at_type_0 = datetime.datetime.fromisoformat(data)

                return filed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        filed_at = _parse_filed_at(d.pop("filed_at"))

        reference = d.pop("reference")

        def _parse_credited_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credited_minor = _parse_credited_minor(d.pop("credited_minor"))

        def _parse_credit_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credit_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return credit_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        credit_checked_at = _parse_credit_checked_at(d.pop("credit_checked_at"))

        credit_note = d.pop("credit_note")

        google_form_url = d.pop("google_form_url")

        ads_shield_claim = cls(
            id=id,
            connection_id=connection_id,
            account=account,
            account_label=account_label,
            month=month,
            status=status,
            clicks=clicks,
            estimated_cost_minor=estimated_cost_minor,
            currency=currency,
            filed_at=filed_at,
            reference=reference,
            credited_minor=credited_minor,
            credit_checked_at=credit_checked_at,
            credit_note=credit_note,
            google_form_url=google_form_url,
        )

        ads_shield_claim.additional_properties = d
        return ads_shield_claim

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
