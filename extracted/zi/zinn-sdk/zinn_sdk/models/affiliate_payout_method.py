from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_payout_method_rail import AffiliatePayoutMethodRail
from ..models.affiliate_payout_method_state import AffiliatePayoutMethodState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliatePayoutMethod")


@_attrs_define
class AffiliatePayoutMethod:
    """An affiliate's CASH payout destination, always masked (AF-1-09).

    Attributes:
        id (UUID):
        rail (AffiliatePayoutMethodRail):
        masked (str): e.g. PayPal p***@example.com, Crypto p***@example.com or Bank ****5555
        state (AffiliatePayoutMethodState):
        payable (bool):
        confirm_email_masked (str | Unset):
        confirm_sent_at (datetime.datetime | None | Unset):
        confirmed_at (datetime.datetime | None | Unset):
        hold_until (datetime.datetime | None | Unset):
        currency (str | Unset):
        country (str | Unset):
    """

    id: UUID
    rail: AffiliatePayoutMethodRail
    masked: str
    state: AffiliatePayoutMethodState
    payable: bool
    confirm_email_masked: str | Unset = UNSET
    confirm_sent_at: datetime.datetime | None | Unset = UNSET
    confirmed_at: datetime.datetime | None | Unset = UNSET
    hold_until: datetime.datetime | None | Unset = UNSET
    currency: str | Unset = UNSET
    country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        rail = self.rail.value

        masked = self.masked

        state = self.state.value

        payable = self.payable

        confirm_email_masked = self.confirm_email_masked

        confirm_sent_at: None | str | Unset
        if isinstance(self.confirm_sent_at, Unset):
            confirm_sent_at = UNSET
        elif isinstance(self.confirm_sent_at, datetime.datetime):
            confirm_sent_at = self.confirm_sent_at.isoformat()
        else:
            confirm_sent_at = self.confirm_sent_at

        confirmed_at: None | str | Unset
        if isinstance(self.confirmed_at, Unset):
            confirmed_at = UNSET
        elif isinstance(self.confirmed_at, datetime.datetime):
            confirmed_at = self.confirmed_at.isoformat()
        else:
            confirmed_at = self.confirmed_at

        hold_until: None | str | Unset
        if isinstance(self.hold_until, Unset):
            hold_until = UNSET
        elif isinstance(self.hold_until, datetime.datetime):
            hold_until = self.hold_until.isoformat()
        else:
            hold_until = self.hold_until

        currency = self.currency

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "rail": rail,
                "masked": masked,
                "state": state,
                "payable": payable,
            }
        )
        if confirm_email_masked is not UNSET:
            field_dict["confirm_email_masked"] = confirm_email_masked
        if confirm_sent_at is not UNSET:
            field_dict["confirm_sent_at"] = confirm_sent_at
        if confirmed_at is not UNSET:
            field_dict["confirmed_at"] = confirmed_at
        if hold_until is not UNSET:
            field_dict["hold_until"] = hold_until
        if currency is not UNSET:
            field_dict["currency"] = currency
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        rail = AffiliatePayoutMethodRail(d.pop("rail"))

        masked = d.pop("masked")

        state = AffiliatePayoutMethodState(d.pop("state"))

        payable = d.pop("payable")

        confirm_email_masked = d.pop("confirm_email_masked", UNSET)

        def _parse_confirm_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                confirm_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return confirm_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        confirm_sent_at = _parse_confirm_sent_at(d.pop("confirm_sent_at", UNSET))

        def _parse_confirmed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                confirmed_at_type_0 = datetime.datetime.fromisoformat(data)

                return confirmed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        confirmed_at = _parse_confirmed_at(d.pop("confirmed_at", UNSET))

        def _parse_hold_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                hold_until_type_0 = datetime.datetime.fromisoformat(data)

                return hold_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        hold_until = _parse_hold_until(d.pop("hold_until", UNSET))

        currency = d.pop("currency", UNSET)

        country = d.pop("country", UNSET)

        affiliate_payout_method = cls(
            id=id,
            rail=rail,
            masked=masked,
            state=state,
            payable=payable,
            confirm_email_masked=confirm_email_masked,
            confirm_sent_at=confirm_sent_at,
            confirmed_at=confirmed_at,
            hold_until=hold_until,
            currency=currency,
            country=country,
        )

        affiliate_payout_method.additional_properties = d
        return affiliate_payout_method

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
