from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_server_event_in_consent import AdsServerEventInConsent
from ..models.ads_server_event_in_kind import AdsServerEventInKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsServerEventIn")


@_attrs_define
class AdsServerEventIn:
    """
    Attributes:
        event_id (str): Your own id for this conversion (the order / trial / lead id). The dedupe key: per organisation
            here, and the transaction / event id at every network.
        kind (AdsServerEventInKind):
        occurred_at (datetime.datetime):
        value_minor (int | None | Unset): Integer minor units (4999 = 49.99). A `free_listing` carries none.
        currency (str | Unset): ISO 4217; required with `value_minor`.
        gclid (str | Unset):
        gbraid (str | Unset):
        wbraid (str | Unset):
        msclkid (str | Unset):
        fbclid (str | Unset): Meta's click id (the `fbclid` query parameter).
        twclid (str | Unset): X's click id (the `twclid` query parameter).
        email (str | Unset): Hashed at the door (SHA-256 of the normalised address); never stored.
        email_hash (str | Unset): SHA-256 of the lower-cased, trimmed address, if you hash it yourself.
        consent (AdsServerEventInConsent | Unset):
    """

    event_id: str
    kind: AdsServerEventInKind
    occurred_at: datetime.datetime
    value_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    gclid: str | Unset = UNSET
    gbraid: str | Unset = UNSET
    wbraid: str | Unset = UNSET
    msclkid: str | Unset = UNSET
    fbclid: str | Unset = UNSET
    twclid: str | Unset = UNSET
    email: str | Unset = UNSET
    email_hash: str | Unset = UNSET
    consent: AdsServerEventInConsent | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event_id = self.event_id

        kind = self.kind.value

        occurred_at = self.occurred_at.isoformat()

        value_minor: int | None | Unset
        if isinstance(self.value_minor, Unset):
            value_minor = UNSET
        else:
            value_minor = self.value_minor

        currency = self.currency

        gclid = self.gclid

        gbraid = self.gbraid

        wbraid = self.wbraid

        msclkid = self.msclkid

        fbclid = self.fbclid

        twclid = self.twclid

        email = self.email

        email_hash = self.email_hash

        consent: str | Unset = UNSET
        if not isinstance(self.consent, Unset):
            consent = self.consent.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event_id": event_id,
                "kind": kind,
                "occurred_at": occurred_at,
            }
        )
        if value_minor is not UNSET:
            field_dict["value_minor"] = value_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if gclid is not UNSET:
            field_dict["gclid"] = gclid
        if gbraid is not UNSET:
            field_dict["gbraid"] = gbraid
        if wbraid is not UNSET:
            field_dict["wbraid"] = wbraid
        if msclkid is not UNSET:
            field_dict["msclkid"] = msclkid
        if fbclid is not UNSET:
            field_dict["fbclid"] = fbclid
        if twclid is not UNSET:
            field_dict["twclid"] = twclid
        if email is not UNSET:
            field_dict["email"] = email
        if email_hash is not UNSET:
            field_dict["email_hash"] = email_hash
        if consent is not UNSET:
            field_dict["consent"] = consent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        event_id = d.pop("event_id")

        kind = AdsServerEventInKind(d.pop("kind"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        def _parse_value_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        value_minor = _parse_value_minor(d.pop("value_minor", UNSET))

        currency = d.pop("currency", UNSET)

        gclid = d.pop("gclid", UNSET)

        gbraid = d.pop("gbraid", UNSET)

        wbraid = d.pop("wbraid", UNSET)

        msclkid = d.pop("msclkid", UNSET)

        fbclid = d.pop("fbclid", UNSET)

        twclid = d.pop("twclid", UNSET)

        email = d.pop("email", UNSET)

        email_hash = d.pop("email_hash", UNSET)

        _consent = d.pop("consent", UNSET)
        consent: AdsServerEventInConsent | Unset
        if isinstance(_consent, Unset):
            consent = UNSET
        else:
            consent = AdsServerEventInConsent(_consent)

        ads_server_event_in = cls(
            event_id=event_id,
            kind=kind,
            occurred_at=occurred_at,
            value_minor=value_minor,
            currency=currency,
            gclid=gclid,
            gbraid=gbraid,
            wbraid=wbraid,
            msclkid=msclkid,
            fbclid=fbclid,
            twclid=twclid,
            email=email,
            email_hash=email_hash,
            consent=consent,
        )

        ads_server_event_in.additional_properties = d
        return ads_server_event_in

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
