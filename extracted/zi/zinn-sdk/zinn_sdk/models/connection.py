from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connection_provider import ConnectionProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connection_health import ConnectionHealth
    from ..models.permission_report import PermissionReport


T = TypeVar("T", bound="Connection")


@_attrs_define
class Connection:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        account_login (str): The account the token was found to authenticate as.
        scopes (list[str]): Scopes the token was found to carry. May be empty for a token whose permissions the provider
            does not enumerate.
        created_at (datetime.datetime):
        permissions (None | PermissionReport | Unset): The last per-permission checklist taken for this connection, or
            `null` when it has never been tested. ⛔ `null` means **never checked**, which is a different fact from "checked,
            and everything passed" — do not render it as a tick. When present it always carries `checked_at`, because it is
            a measurement frozen at that moment and the customer can revoke a permission at their vendor a second later.
        health (ConnectionHealth | None | Unset): P4-089: what the scheduled read-only re-check (every 6 hours) last
            concluded, or `null` when it has not run on this connection yet. `null` is not "ok".
    """

    id: UUID
    provider: ConnectionProvider
    account_login: str
    scopes: list[str]
    created_at: datetime.datetime
    permissions: None | PermissionReport | Unset = UNSET
    health: ConnectionHealth | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.connection_health import ConnectionHealth  # noqa: PLC0415
        from ..models.permission_report import PermissionReport  # noqa: PLC0415

        id = str(self.id)

        provider = self.provider.value

        account_login = self.account_login

        scopes = self.scopes

        created_at = self.created_at.isoformat()

        permissions: dict[str, Any] | None | Unset
        if isinstance(self.permissions, Unset):
            permissions = UNSET
        elif isinstance(self.permissions, PermissionReport):
            permissions = self.permissions.to_dict()
        else:
            permissions = self.permissions

        health: dict[str, Any] | None | Unset
        if isinstance(self.health, Unset):
            health = UNSET
        elif isinstance(self.health, ConnectionHealth):
            health = self.health.to_dict()
        else:
            health = self.health

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "account_login": account_login,
                "scopes": scopes,
                "created_at": created_at,
            }
        )
        if permissions is not UNSET:
            field_dict["permissions"] = permissions
        if health is not UNSET:
            field_dict["health"] = health

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connection_health import ConnectionHealth  # noqa: PLC0415
        from ..models.permission_report import PermissionReport  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = ConnectionProvider(d.pop("provider"))

        account_login = d.pop("account_login")

        scopes = cast(list[str], d.pop("scopes"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_permissions(data: object) -> None | PermissionReport | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                permissions_type_0 = PermissionReport.from_dict(data)

                return permissions_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PermissionReport | Unset, data)

        permissions = _parse_permissions(d.pop("permissions", UNSET))

        def _parse_health(data: object) -> ConnectionHealth | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                health_type_0 = ConnectionHealth.from_dict(data)

                return health_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ConnectionHealth | None | Unset, data)

        health = _parse_health(d.pop("health", UNSET))

        connection = cls(
            id=id,
            provider=provider,
            account_login=account_login,
            scopes=scopes,
            created_at=created_at,
            permissions=permissions,
            health=health,
        )

        connection.additional_properties = d
        return connection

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
