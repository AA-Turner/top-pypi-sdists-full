from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_outcome_in_consent import AdsOutcomeInConsent
from ..models.ads_outcome_in_kind import AdsOutcomeInKind
from ..models.ads_outcome_in_source import AdsOutcomeInSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsOutcomeIn")


@_attrs_define
class AdsOutcomeIn:
    """
    Attributes:
        kind (AdsOutcomeInKind):
        external_ref (str):
        occurred_at (datetime.datetime):
        source (AdsOutcomeInSource | Unset):
        value_minor (int | None | Unset): Integer minor units. A `free_listing` carries none (omit it or send 0; a
            positive value is a 422).
        currency (str | Unset): ISO 4217, any case; must be a currency the engine's money registry knows (the one the
            upload prices minor units with), else a 422.
        gclid (str | Unset):
        gbraid (str | Unset):
        wbraid (str | Unset):
        msclkid (str | Unset):
        twclid (str | Unset): X's click id (za-302), uploaded to X's Conversion API.
        email (str | Unset): Hashed at the door; never stored.
        email_hash (str | Unset):
        referrer (str | Unset): Where the visitor came from (host kept).
        outcome_url (str | Unset): The page the outcome happened on (host kept).
        consent (AdsOutcomeInConsent | Unset):
    """

    kind: AdsOutcomeInKind
    external_ref: str
    occurred_at: datetime.datetime
    source: AdsOutcomeInSource | Unset = UNSET
    value_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    gclid: str | Unset = UNSET
    gbraid: str | Unset = UNSET
    wbraid: str | Unset = UNSET
    msclkid: str | Unset = UNSET
    twclid: str | Unset = UNSET
    email: str | Unset = UNSET
    email_hash: str | Unset = UNSET
    referrer: str | Unset = UNSET
    outcome_url: str | Unset = UNSET
    consent: AdsOutcomeInConsent | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        external_ref = self.external_ref

        occurred_at = self.occurred_at.isoformat()

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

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

        twclid = self.twclid

        email = self.email

        email_hash = self.email_hash

        referrer = self.referrer

        outcome_url = self.outcome_url

        consent: str | Unset = UNSET
        if not isinstance(self.consent, Unset):
            consent = self.consent.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "external_ref": external_ref,
                "occurred_at": occurred_at,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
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
        if twclid is not UNSET:
            field_dict["twclid"] = twclid
        if email is not UNSET:
            field_dict["email"] = email
        if email_hash is not UNSET:
            field_dict["email_hash"] = email_hash
        if referrer is not UNSET:
            field_dict["referrer"] = referrer
        if outcome_url is not UNSET:
            field_dict["outcome_url"] = outcome_url
        if consent is not UNSET:
            field_dict["consent"] = consent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsOutcomeInKind(d.pop("kind"))

        external_ref = d.pop("external_ref")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        _source = d.pop("source", UNSET)
        source: AdsOutcomeInSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = AdsOutcomeInSource(_source)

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

        twclid = d.pop("twclid", UNSET)

        email = d.pop("email", UNSET)

        email_hash = d.pop("email_hash", UNSET)

        referrer = d.pop("referrer", UNSET)

        outcome_url = d.pop("outcome_url", UNSET)

        _consent = d.pop("consent", UNSET)
        consent: AdsOutcomeInConsent | Unset
        if isinstance(_consent, Unset):
            consent = UNSET
        else:
            consent = AdsOutcomeInConsent(_consent)

        ads_outcome_in = cls(
            kind=kind,
            external_ref=external_ref,
            occurred_at=occurred_at,
            source=source,
            value_minor=value_minor,
            currency=currency,
            gclid=gclid,
            gbraid=gbraid,
            wbraid=wbraid,
            msclkid=msclkid,
            twclid=twclid,
            email=email,
            email_hash=email_hash,
            referrer=referrer,
            outcome_url=outcome_url,
            consent=consent,
        )

        ads_outcome_in.additional_properties = d
        return ads_outcome_in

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
