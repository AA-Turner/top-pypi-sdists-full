from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connection_provider import ConnectionProvider
from ..models.registrar_account_import_state import RegistrarAccountImportState
from ..types import UNSET, Unset

T = TypeVar("T", bound="RegistrarAccount")


@_attrs_define
class RegistrarAccount:
    """
    Attributes:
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
        vendor (str):
        account_login (str | Unset): What the registrar reported about the account when it was connected — a domain
            count at GoDaddy, the account name at Namecheap, the egress address Porkbun saw. Empty when the vendor exposes
            nothing useful.
        connected_at (datetime.datetime | Unset):
        import_state (RegistrarAccountImportState | Unset): Where this account's domain import stands. Connecting an
            account starts the import as a durable job, so the dashboard shows "importing…" while this is `importing` and
            the list once it is `done`. `refused` means the last read could not look (`import_refused` names why); `unknown`
            means the account was never stamped (it was connected before imports were tracked, and the sweep reads it).
        imported_at (datetime.datetime | None | Unset): When the last read of this account finished, or null.
        import_refused (str | Unset): The machine reason the last read could not look (`no_driver`, `listing_failed`),
            or empty. Translated by the client, never rendered raw.
    """

    connection_id: UUID
    provider: ConnectionProvider
    vendor: str
    account_login: str | Unset = UNSET
    connected_at: datetime.datetime | Unset = UNSET
    import_state: RegistrarAccountImportState | Unset = UNSET
    imported_at: datetime.datetime | None | Unset = UNSET
    import_refused: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        provider = self.provider.value

        vendor = self.vendor

        account_login = self.account_login

        connected_at: str | Unset = UNSET
        if not isinstance(self.connected_at, Unset):
            connected_at = self.connected_at.isoformat()

        import_state: str | Unset = UNSET
        if not isinstance(self.import_state, Unset):
            import_state = self.import_state.value

        imported_at: None | str | Unset
        if isinstance(self.imported_at, Unset):
            imported_at = UNSET
        elif isinstance(self.imported_at, datetime.datetime):
            imported_at = self.imported_at.isoformat()
        else:
            imported_at = self.imported_at

        import_refused = self.import_refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "provider": provider,
                "vendor": vendor,
            }
        )
        if account_login is not UNSET:
            field_dict["account_login"] = account_login
        if connected_at is not UNSET:
            field_dict["connected_at"] = connected_at
        if import_state is not UNSET:
            field_dict["import_state"] = import_state
        if imported_at is not UNSET:
            field_dict["imported_at"] = imported_at
        if import_refused is not UNSET:
            field_dict["import_refused"] = import_refused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        provider = ConnectionProvider(d.pop("provider"))

        vendor = d.pop("vendor")

        account_login = d.pop("account_login", UNSET)

        _connected_at = d.pop("connected_at", UNSET)
        connected_at: datetime.datetime | Unset
        if isinstance(_connected_at, Unset):
            connected_at = UNSET
        else:
            connected_at = datetime.datetime.fromisoformat(_connected_at)

        _import_state = d.pop("import_state", UNSET)
        import_state: RegistrarAccountImportState | Unset
        if isinstance(_import_state, Unset):
            import_state = UNSET
        else:
            import_state = RegistrarAccountImportState(_import_state)

        def _parse_imported_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                imported_at_type_0 = datetime.datetime.fromisoformat(data)

                return imported_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        imported_at = _parse_imported_at(d.pop("imported_at", UNSET))

        import_refused = d.pop("import_refused", UNSET)

        registrar_account = cls(
            connection_id=connection_id,
            provider=provider,
            vendor=vendor,
            account_login=account_login,
            connected_at=connected_at,
            import_state=import_state,
            imported_at=imported_at,
            import_refused=import_refused,
        )

        registrar_account.additional_properties = d
        return registrar_account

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
