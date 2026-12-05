from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RegistryProfile")


@_attrs_define
class RegistryProfile:
    """A domain's public registry record, read over RDAP. The WHOIS card — and it answers for a domain registered at a
    registrar we hold no account with, which is the whole reason it is a separate resource from `Domain`.

    ⛔⛔ **`null` means the registry did not publish the field.** It never means the domain lacks the thing. The two
    fields where that distinction has a victim are `transfer_locked` and `dnssec`: rendering either `null` as `false`
    tells a customer their domain is unprotected and sends them to change something that is already correct.

    ⛔ Contact data is deliberately absent — see the endpoint description.

        Attributes:
            fqdn (str): The name this record is about, normalised to lower case. Example: ntcloudhosting.com.
            checked_at (datetime.datetime): When we read the registry. Answers are cached for a few hours, so this is the
                age of the reading and not the time of the request.
            registrar (None | str): The registrar of record, as the registry publishes it. Example: Tucows Domains Inc..
            registrar_iana_id (None | str): The registrar's IANA id — stable where the display name is not. Example: 69.
            registered_at (datetime.datetime | None): When the domain was first registered.
            expires_at (datetime.datetime | None): When the registration lapses. ⭐ This is the **registry's** date, not our
                billing date, and on a domain the customer renews elsewhere it is the only true one we have.
            last_changed_at (datetime.datetime | None): When the registry record last changed. A renewal, a nameserver edit
                or a lock change all move it, so it is a useful "something happened" marker and not a statement of what.
            statuses (list[str]): The EPP status set, lower-cased as RDAP publishes it. An empty array means the registry
                published none — not that the domain has none. Example: ['client transfer prohibited', 'client update
                prohibited'].
            nameservers (list[str]): The nameservers the **registry** holds. May legitimately differ from the public
                delegation mid-propagation — compare with `Delegation.nameservers`, which is what the internet actually answers.
                Example: ['ns1.ntcloudhosting.com', 'ns2.ntcloudhosting.com'].
            dnssec (bool | None): Whether the delegation is signed. `null` when the registry published no `secureDNS` block
                at all, which many do not.
            transfer_locked (bool | None): Whether a client transfer prohibition is set. `null` when no status set was
                published — ⛔ not `false`, for the reason in this schema's description.
            lapsed (bool): Whether the registration is in a redemption or pending-delete window right now. Worth surfacing
                loudly: those windows are short, cost a fee to reverse, and end with the name being released.
            registered (bool | Unset): `false` only when the registry that owns this name's extension answered that it holds
                no record of it (the name is not registered); every published field is then `null` or empty. A registry that did
                not answer is still a `503`, never this. Absent or `true` for every real registry record.
    """

    fqdn: str
    checked_at: datetime.datetime
    registrar: None | str
    registrar_iana_id: None | str
    registered_at: datetime.datetime | None
    expires_at: datetime.datetime | None
    last_changed_at: datetime.datetime | None
    statuses: list[str]
    nameservers: list[str]
    dnssec: bool | None
    transfer_locked: bool | None
    lapsed: bool
    registered: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        checked_at = self.checked_at.isoformat()

        registrar: None | str
        registrar = self.registrar

        registrar_iana_id: None | str
        registrar_iana_id = self.registrar_iana_id

        registered_at: None | str
        if isinstance(self.registered_at, datetime.datetime):
            registered_at = self.registered_at.isoformat()
        else:
            registered_at = self.registered_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        last_changed_at: None | str
        if isinstance(self.last_changed_at, datetime.datetime):
            last_changed_at = self.last_changed_at.isoformat()
        else:
            last_changed_at = self.last_changed_at

        statuses = self.statuses

        nameservers = self.nameservers

        dnssec: bool | None
        dnssec = self.dnssec

        transfer_locked: bool | None
        transfer_locked = self.transfer_locked

        lapsed = self.lapsed

        registered = self.registered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "checked_at": checked_at,
                "registrar": registrar,
                "registrar_iana_id": registrar_iana_id,
                "registered_at": registered_at,
                "expires_at": expires_at,
                "last_changed_at": last_changed_at,
                "statuses": statuses,
                "nameservers": nameservers,
                "dnssec": dnssec,
                "transfer_locked": transfer_locked,
                "lapsed": lapsed,
            }
        )
        if registered is not UNSET:
            field_dict["registered"] = registered

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        def _parse_registrar(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        registrar = _parse_registrar(d.pop("registrar"))

        def _parse_registrar_iana_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        registrar_iana_id = _parse_registrar_iana_id(d.pop("registrar_iana_id"))

        def _parse_registered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                registered_at_type_0 = datetime.datetime.fromisoformat(data)

                return registered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        registered_at = _parse_registered_at(d.pop("registered_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        def _parse_last_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_changed_at = _parse_last_changed_at(d.pop("last_changed_at"))

        statuses = cast(list[str], d.pop("statuses"))

        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_dnssec(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        dnssec = _parse_dnssec(d.pop("dnssec"))

        def _parse_transfer_locked(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        transfer_locked = _parse_transfer_locked(d.pop("transfer_locked"))

        lapsed = d.pop("lapsed")

        registered = d.pop("registered", UNSET)

        registry_profile = cls(
            fqdn=fqdn,
            checked_at=checked_at,
            registrar=registrar,
            registrar_iana_id=registrar_iana_id,
            registered_at=registered_at,
            expires_at=expires_at,
            last_changed_at=last_changed_at,
            statuses=statuses,
            nameservers=nameservers,
            dnssec=dnssec,
            transfer_locked=transfer_locked,
            lapsed=lapsed,
            registered=registered,
        )

        registry_profile.additional_properties = d
        return registry_profile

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
