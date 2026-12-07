from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connection_provider import ConnectionProvider
from ..models.registrar_domain_action import RegistrarDomainAction
from ..models.registrar_domain_state import RegistrarDomainState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.registrar_transfer_savings import RegistrarTransferSavings


T = TypeVar("T", bound="RegistrarDomain")


@_attrs_define
class RegistrarDomain:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        provider (ConnectionProvider): A third-party account a customer can connect. Every value is the customer's OWN
            account at that provider: the account, its capacity and its invoice stay theirs.

            `bitbucket` is source control; `render`, `azure_swa` and `aws_amplify` are edge hosts a site can be deployed to
            on the customer's own account (`aws_amplify`, like `vercel`, is bring-your-own only). `cloudflare` and `github`
            each serve two uses with one token (cloud account or source control, plus their Pages edge host); `gitlab`
            serves source control and GitLab Pages; `netlify` and `vercel` are edge hosts only.

            The `registrar_*` values are a customer's own **domain registrar** account, and what they grant is deliberately
            narrow: we read the account's domains and we set a domain's nameservers. Nothing may transfer, renew, unlock,
            delete or re-contact a name; every other operation is refused. Connecting one lets the platform point a domain
            at a new site by itself when that site is deployed. Without it the domain screen still shows the exact
            nameservers to set, and the customer sets them at their registrar.

            `compute_digitalocean` is the customer's own cloud server account (bring-your-own cloud). Connecting it reads
            the account only (`GET /account`); nothing is created and nothing is billed. The token is stored in Vault, never
            in the database.

            The `dns_*` values are **bring-your-own DNS** providers. `dns_cloudflare` is distinct from `cloudflare` (and
            `cdn_cloudflare` from both): the same customer may bring one Cloudflare account for their CDN and a different
            one for DNS, and each is stored and used separately, so connecting the second never overwrites the first.

            The `cdn_*` values are **bring-your-own CDN** providers, driven from the panel (zones and purge). `cdn_akamai`
            advertises a smaller capability set, with no `cdn:zones`, because Akamai has no create-a-pull-zone call: it
            adopts a property the customer already built and drives purge.

            The `seo_*` values are **bring-your-own SEO data** providers. `seo_dataforseo` serves backlinks, keyword
            research, product data and rank tracking from one key.

            `streaming_gcore`, `waap_gcore` and `inference_gcore` are bring-your-own only. `inference_gcore` takes two
            fields, `api_token` and `project_id`: read each provider's form from `/v1/connections/providers` rather than
            assuming a single token field.

            This enum types the `{provider}` path segment of every operation on this surface.
        vendor (str): The driver name behind the provider, e.g. `godaddy`.
        fqdn (str): The domain name, lower-cased and without a trailing dot.
        state (RegistrarDomainState): **Our** verdict about a linked domain — deliberately not the registrar's status,
            which is carried separately and unmapped.

            `unknown` is a real state and must never be rendered as `ok`: "we looked and all is well" and "we could not
            look" are different facts and only the first is reassuring. A freshly imported domain is `unknown` until it has
            been read in detail, because two of the three registrars' account listings carry neither the expiry nor the
            delegation.

            `gone` means the account stopped listing it — sold, transferred away, or the API key's scope narrowed. The row
            is kept rather than deleted, so a domain that comes back returns rather than reappearing as a stranger.
        expires_at (datetime.datetime | None | Unset): ⛔ `null` means the registrar did not state one, **never**
            "expired". A placeholder date here reads as "expired 56 years ago" to everything downstream.
        days_to_expiry (int | None | Unset): Whole days until expiry, or `null` when no expiry is known.
        registrar_status (str | Unset): The registrar's own word for the domain's state, verbatim and unmapped
            (`ACTIVE`, `EXPIRED`, `clientTransferProhibited`…). Empty when it said nothing.
        nameservers (list[str] | None | Unset): The live delegation, or `null` when we have never read it. ⛔ `null` and
            `[]` are different answers — `[]` says the domain is delegated **nowhere**, which is a real and alarming state.
        expected_nameservers (list[str] | None | Unset): Where this name's site needs it to point, or `null` when there
            is no site and therefore no opinion. ⛔ An empty expectation is never rendered as drift.
        nameserver_drift (bool | Unset): Whether the live delegation differs from `expected_nameservers`. `false`
            whenever either side is unknown — an alarming value invented from an absence sends a customer to fix a domain
            that is exactly right.
        auto_renew (bool | None | Unset): ⛔ `null` means the registrar did not say, never "off".
        locked (bool | None | Unset): Transfer lock. ⛔ `null` means the registrar did not say.
        state_reason (str | Unset): A machine key for `state` (`expires_within_30_days`, `not_pointing_at_its_site`,
            `credential_rejected`, `rate_limited`…). ⛔ A client translates it; it is never rendered raw and it is never
            English prose composed by the engine.
        matched_domain_id (None | Unset | UUID): The platform `Domain` for the same name in the same org, when there is
            one.
        last_synced_at (datetime.datetime | None | Unset): When we last **successfully** read this domain. ⛔ `null` on a
            row that exists means it has been listed and never read in detail — not that it is new.
        available_actions (list[RegistrarDomainAction] | Unset): The settings writes the registrar's API offers for this
            row, derived from the adapter. Empty when it offers none, or when the registrar's writes are not yet available
            (see `actions_note`).
        actions_note (str | Unset): A machine key, `not_available_yet` when the registrar's writes are not yet switched
            on, else empty. A client translates it.
        transfer_savings (None | RegistrarTransferSavings | Unset):
    """

    id: UUID
    connection_id: UUID
    provider: ConnectionProvider
    vendor: str
    fqdn: str
    state: RegistrarDomainState
    expires_at: datetime.datetime | None | Unset = UNSET
    days_to_expiry: int | None | Unset = UNSET
    registrar_status: str | Unset = UNSET
    nameservers: list[str] | None | Unset = UNSET
    expected_nameservers: list[str] | None | Unset = UNSET
    nameserver_drift: bool | Unset = UNSET
    auto_renew: bool | None | Unset = UNSET
    locked: bool | None | Unset = UNSET
    state_reason: str | Unset = UNSET
    matched_domain_id: None | Unset | UUID = UNSET
    last_synced_at: datetime.datetime | None | Unset = UNSET
    available_actions: list[RegistrarDomainAction] | Unset = UNSET
    actions_note: str | Unset = UNSET
    transfer_savings: None | RegistrarTransferSavings | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.registrar_transfer_savings import RegistrarTransferSavings  # noqa: PLC0415

        id = str(self.id)

        connection_id = str(self.connection_id)

        provider = self.provider.value

        vendor = self.vendor

        fqdn = self.fqdn

        state = self.state.value

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        days_to_expiry: int | None | Unset
        if isinstance(self.days_to_expiry, Unset):
            days_to_expiry = UNSET
        else:
            days_to_expiry = self.days_to_expiry

        registrar_status = self.registrar_status

        nameservers: list[str] | None | Unset
        if isinstance(self.nameservers, Unset):
            nameservers = UNSET
        elif isinstance(self.nameservers, list):
            nameservers = self.nameservers

        else:
            nameservers = self.nameservers

        expected_nameservers: list[str] | None | Unset
        if isinstance(self.expected_nameservers, Unset):
            expected_nameservers = UNSET
        elif isinstance(self.expected_nameservers, list):
            expected_nameservers = self.expected_nameservers

        else:
            expected_nameservers = self.expected_nameservers

        nameserver_drift = self.nameserver_drift

        auto_renew: bool | None | Unset
        if isinstance(self.auto_renew, Unset):
            auto_renew = UNSET
        else:
            auto_renew = self.auto_renew

        locked: bool | None | Unset
        if isinstance(self.locked, Unset):
            locked = UNSET
        else:
            locked = self.locked

        state_reason = self.state_reason

        matched_domain_id: None | str | Unset
        if isinstance(self.matched_domain_id, Unset):
            matched_domain_id = UNSET
        elif isinstance(self.matched_domain_id, UUID):
            matched_domain_id = str(self.matched_domain_id)
        else:
            matched_domain_id = self.matched_domain_id

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        available_actions: list[str] | Unset = UNSET
        if not isinstance(self.available_actions, Unset):
            available_actions = []
            for available_actions_item_data in self.available_actions:
                available_actions_item = available_actions_item_data.value
                available_actions.append(available_actions_item)

        actions_note = self.actions_note

        transfer_savings: dict[str, Any] | None | Unset
        if isinstance(self.transfer_savings, Unset):
            transfer_savings = UNSET
        elif isinstance(self.transfer_savings, RegistrarTransferSavings):
            transfer_savings = self.transfer_savings.to_dict()
        else:
            transfer_savings = self.transfer_savings

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "provider": provider,
                "vendor": vendor,
                "fqdn": fqdn,
                "state": state,
            }
        )
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if days_to_expiry is not UNSET:
            field_dict["days_to_expiry"] = days_to_expiry
        if registrar_status is not UNSET:
            field_dict["registrar_status"] = registrar_status
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if expected_nameservers is not UNSET:
            field_dict["expected_nameservers"] = expected_nameservers
        if nameserver_drift is not UNSET:
            field_dict["nameserver_drift"] = nameserver_drift
        if auto_renew is not UNSET:
            field_dict["auto_renew"] = auto_renew
        if locked is not UNSET:
            field_dict["locked"] = locked
        if state_reason is not UNSET:
            field_dict["state_reason"] = state_reason
        if matched_domain_id is not UNSET:
            field_dict["matched_domain_id"] = matched_domain_id
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if available_actions is not UNSET:
            field_dict["available_actions"] = available_actions
        if actions_note is not UNSET:
            field_dict["actions_note"] = actions_note
        if transfer_savings is not UNSET:
            field_dict["transfer_savings"] = transfer_savings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.registrar_transfer_savings import RegistrarTransferSavings  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        provider = ConnectionProvider(d.pop("provider"))

        vendor = d.pop("vendor")

        fqdn = d.pop("fqdn")

        state = RegistrarDomainState(d.pop("state"))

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

        def _parse_days_to_expiry(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        days_to_expiry = _parse_days_to_expiry(d.pop("days_to_expiry", UNSET))

        registrar_status = d.pop("registrar_status", UNSET)

        def _parse_nameservers(data: object) -> list[str] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                nameservers_type_0 = cast(list[str], data)

                return nameservers_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None | Unset, data)

        nameservers = _parse_nameservers(d.pop("nameservers", UNSET))

        def _parse_expected_nameservers(data: object) -> list[str] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                expected_nameservers_type_0 = cast(list[str], data)

                return expected_nameservers_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None | Unset, data)

        expected_nameservers = _parse_expected_nameservers(d.pop("expected_nameservers", UNSET))

        nameserver_drift = d.pop("nameserver_drift", UNSET)

        def _parse_auto_renew(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        auto_renew = _parse_auto_renew(d.pop("auto_renew", UNSET))

        def _parse_locked(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        locked = _parse_locked(d.pop("locked", UNSET))

        state_reason = d.pop("state_reason", UNSET)

        def _parse_matched_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                matched_domain_id_type_1 = UUID(data)

                return matched_domain_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        matched_domain_id = _parse_matched_domain_id(d.pop("matched_domain_id", UNSET))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at", UNSET))

        _available_actions = d.pop("available_actions", UNSET)
        available_actions: list[RegistrarDomainAction] | Unset = UNSET
        if _available_actions is not UNSET:
            available_actions = []
            for available_actions_item_data in _available_actions:
                available_actions_item = RegistrarDomainAction(available_actions_item_data)

                available_actions.append(available_actions_item)

        actions_note = d.pop("actions_note", UNSET)

        def _parse_transfer_savings(data: object) -> None | RegistrarTransferSavings | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                transfer_savings_type_1 = RegistrarTransferSavings.from_dict(data)

                return transfer_savings_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RegistrarTransferSavings | Unset, data)

        transfer_savings = _parse_transfer_savings(d.pop("transfer_savings", UNSET))

        registrar_domain = cls(
            id=id,
            connection_id=connection_id,
            provider=provider,
            vendor=vendor,
            fqdn=fqdn,
            state=state,
            expires_at=expires_at,
            days_to_expiry=days_to_expiry,
            registrar_status=registrar_status,
            nameservers=nameservers,
            expected_nameservers=expected_nameservers,
            nameserver_drift=nameserver_drift,
            auto_renew=auto_renew,
            locked=locked,
            state_reason=state_reason,
            matched_domain_id=matched_domain_id,
            last_synced_at=last_synced_at,
            available_actions=available_actions,
            actions_note=actions_note,
            transfer_savings=transfer_savings,
        )

        registrar_domain.additional_properties = d
        return registrar_domain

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
