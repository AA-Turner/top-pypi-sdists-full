from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_watch_source import DomainWatchSource
from ..models.domain_watch_unregistrable_reason_type_1 import DomainWatchUnregistrableReasonType1
from ..models.domain_watch_unregistrable_reason_type_2_type_1 import DomainWatchUnregistrableReasonType2Type1
from ..models.domain_watch_unregistrable_reason_type_3_type_1 import DomainWatchUnregistrableReasonType3Type1
from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainWatch")


@_attrs_define
class DomainWatch:
    """One domain on a customer's watchlist, with the registry's last answer.

    Attributes:
        id (UUID):
        fqdn (str): Normalised lowercase punycode.
        source (DomainWatchSource): How it came to be watched. `registered` — we hold it. `hosting` — it is attached to
            a hosting account with us, whoever registered it. `manual` — the customer added it. ⛔ A domain that is several
            of these is ONE row carrying the strongest claim, not several rows: two rows would alert twice and could
            disagree about the mute.
        muted (bool): Whether alerts are currently suppressed.
        created_at (datetime.datetime):
        domain_id (None | Unset | UUID): The `Domain` row, when the watched name is one of ours.
        site_id (None | Unset | UUID):
        muted_until (datetime.datetime | None | Unset):
        expires_at (datetime.datetime | None | Unset): ⛔ `null` is **"the registry did not say"**, never "it does not
            expire". Render it as unknown; a client that treats it as a far-future date shows a customer a reassuring answer
            we never received.
        days_until_expiry (int | None | Unset): Whole days, or `null` when `expires_at` is unknown.
        certificate_expires_at (datetime.datetime | None | Unset): When the HTTPS security certificate the name serves
            runs out, from a verified handshake at the last check. `null` means no verifying certificate answered (no
            website on the name, or an invalid certificate), never "expired".
        registrar (str | Unset): As the registry reports it. Empty when redacted or not yet read.
        nameservers (list[str] | Unset):
        status (list[str] | Unset): The EPP status set — `clientHold`, `redemptionPeriod`, `pendingDelete`, …
        last_checked_at (datetime.datetime | None | Unset): When the registry last answered. ⛔ Every value on this row
            is a snapshot of the outside world taken at this instant, so it is never rendered without this beside it.
        check_failing (bool | Unset): True when the most recent attempt to read the registry failed. Every registry
            value above is then a stale snapshot, and the domain is shown as "cannot check", never as healthy.
        not_registered (bool | Unset): True when the last reading was a definite "no such registration": the registry
            answered that it holds no record of the name (RDAP 404 or a port-43 "no match"), or the name's ending does not
            exist. Shown as "Not registered", never as "cannot check"; cleared by the next successful read (PLAN-P5B r63).
        unregistrable_reason (DomainWatchUnregistrableReasonType1 | DomainWatchUnregistrableReasonType2Type1 |
            DomainWatchUnregistrableReasonType3Type1 | None | Unset): Why the name can never be registered, from the name
            alone (no registry call), or `null` when it could be. `no_such_tld` is a typo on an ending that does not exist
            (`shop.mybrand` instead of `shop.mybrand.com`): the customer is told so, so they can fix it (PLAN-P5B r63).
        registry_restricted (bool | Unset): The registry for this name answers only checkers it has approved (`.es`) and
            runs no RDAP service, so it cannot be read by us: `check_failing` stays true and is the registry's policy, not a
            fault. Shown as "Registry restricts checks" (PLAN-P5B r69).
    """

    id: UUID
    fqdn: str
    source: DomainWatchSource
    muted: bool
    created_at: datetime.datetime
    domain_id: None | Unset | UUID = UNSET
    site_id: None | Unset | UUID = UNSET
    muted_until: datetime.datetime | None | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    days_until_expiry: int | None | Unset = UNSET
    certificate_expires_at: datetime.datetime | None | Unset = UNSET
    registrar: str | Unset = UNSET
    nameservers: list[str] | Unset = UNSET
    status: list[str] | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    check_failing: bool | Unset = UNSET
    not_registered: bool | Unset = UNSET
    unregistrable_reason: (
        DomainWatchUnregistrableReasonType1
        | DomainWatchUnregistrableReasonType2Type1
        | DomainWatchUnregistrableReasonType3Type1
        | None
        | Unset
    ) = UNSET
    registry_restricted: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        fqdn = self.fqdn

        source = self.source.value

        muted = self.muted

        created_at = self.created_at.isoformat()

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        muted_until: None | str | Unset
        if isinstance(self.muted_until, Unset):
            muted_until = UNSET
        elif isinstance(self.muted_until, datetime.datetime):
            muted_until = self.muted_until.isoformat()
        else:
            muted_until = self.muted_until

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        days_until_expiry: int | None | Unset
        if isinstance(self.days_until_expiry, Unset):
            days_until_expiry = UNSET
        else:
            days_until_expiry = self.days_until_expiry

        certificate_expires_at: None | str | Unset
        if isinstance(self.certificate_expires_at, Unset):
            certificate_expires_at = UNSET
        elif isinstance(self.certificate_expires_at, datetime.datetime):
            certificate_expires_at = self.certificate_expires_at.isoformat()
        else:
            certificate_expires_at = self.certificate_expires_at

        registrar = self.registrar

        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        status: list[str] | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        check_failing = self.check_failing

        not_registered = self.not_registered

        unregistrable_reason: None | str | Unset
        if isinstance(self.unregistrable_reason, Unset):
            unregistrable_reason = UNSET
        elif isinstance(self.unregistrable_reason, DomainWatchUnregistrableReasonType1):
            unregistrable_reason = self.unregistrable_reason.value
        elif isinstance(self.unregistrable_reason, DomainWatchUnregistrableReasonType2Type1):
            unregistrable_reason = self.unregistrable_reason.value
        elif isinstance(self.unregistrable_reason, DomainWatchUnregistrableReasonType3Type1):
            unregistrable_reason = self.unregistrable_reason.value
        else:
            unregistrable_reason = self.unregistrable_reason

        registry_restricted = self.registry_restricted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "fqdn": fqdn,
                "source": source,
                "muted": muted,
                "created_at": created_at,
            }
        )
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if muted_until is not UNSET:
            field_dict["muted_until"] = muted_until
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if days_until_expiry is not UNSET:
            field_dict["days_until_expiry"] = days_until_expiry
        if certificate_expires_at is not UNSET:
            field_dict["certificate_expires_at"] = certificate_expires_at
        if registrar is not UNSET:
            field_dict["registrar"] = registrar
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if status is not UNSET:
            field_dict["status"] = status
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if check_failing is not UNSET:
            field_dict["check_failing"] = check_failing
        if not_registered is not UNSET:
            field_dict["not_registered"] = not_registered
        if unregistrable_reason is not UNSET:
            field_dict["unregistrable_reason"] = unregistrable_reason
        if registry_restricted is not UNSET:
            field_dict["registry_restricted"] = registry_restricted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        fqdn = d.pop("fqdn")

        source = DomainWatchSource(d.pop("source"))

        muted = d.pop("muted")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_muted_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                muted_until_type_0 = datetime.datetime.fromisoformat(data)

                return muted_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        muted_until = _parse_muted_until(d.pop("muted_until", UNSET))

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        def _parse_days_until_expiry(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        days_until_expiry = _parse_days_until_expiry(d.pop("days_until_expiry", UNSET))

        def _parse_certificate_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                certificate_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return certificate_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        certificate_expires_at = _parse_certificate_expires_at(d.pop("certificate_expires_at", UNSET))

        registrar = d.pop("registrar", UNSET)

        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        status = cast(list[str], d.pop("status", UNSET))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        check_failing = d.pop("check_failing", UNSET)

        not_registered = d.pop("not_registered", UNSET)

        def _parse_unregistrable_reason(
            data: object,
        ) -> (
            DomainWatchUnregistrableReasonType1
            | DomainWatchUnregistrableReasonType2Type1
            | DomainWatchUnregistrableReasonType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unregistrable_reason_type_1 = DomainWatchUnregistrableReasonType1(data)

                return unregistrable_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unregistrable_reason_type_2_type_1 = DomainWatchUnregistrableReasonType2Type1(data)

                return unregistrable_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unregistrable_reason_type_3_type_1 = DomainWatchUnregistrableReasonType3Type1(data)

                return unregistrable_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                DomainWatchUnregistrableReasonType1
                | DomainWatchUnregistrableReasonType2Type1
                | DomainWatchUnregistrableReasonType3Type1
                | None
                | Unset,
                data,
            )

        unregistrable_reason = _parse_unregistrable_reason(d.pop("unregistrable_reason", UNSET))

        registry_restricted = d.pop("registry_restricted", UNSET)

        domain_watch = cls(
            id=id,
            fqdn=fqdn,
            source=source,
            muted=muted,
            created_at=created_at,
            domain_id=domain_id,
            site_id=site_id,
            muted_until=muted_until,
            expires_at=expires_at,
            days_until_expiry=days_until_expiry,
            certificate_expires_at=certificate_expires_at,
            registrar=registrar,
            nameservers=nameservers,
            status=status,
            last_checked_at=last_checked_at,
            check_failing=check_failing,
            not_registered=not_registered,
            unregistrable_reason=unregistrable_reason,
            registry_restricted=registry_restricted,
        )

        domain_watch.additional_properties = d
        return domain_watch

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
