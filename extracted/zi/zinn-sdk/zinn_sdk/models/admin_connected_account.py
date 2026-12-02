from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_connected_account_owner import AdminConnectedAccountOwner

T = TypeVar("T", bound="AdminConnectedAccount")


@_attrs_define
class AdminConnectedAccount:
    """One credential-bearing integration, in the shape every registry is projected into so a single table can answer "what
    has this customer connected?". **Carries no credential value** — `secret_ref` is a Vault `mount:path` pointer.

        Attributes:
            source (str): Which registry the row came from (`credential_connections`, `ai_credentials`, …).
            id (str):
            kind (str): What the credential is FOR (`dns`, `cdn`, `llm`, `email_sending`, `object_storage`, `cms`).
            vendor (str): The concrete adapter/provider name.
            label (str): The human name
            status (str): The row's own lifecycle word (`active`, `inactive`, `broken`, `revoked`, `pending`, …). A revoked
                row always reports `revoked`, never its stale state column — a revoked-but-active row would otherwise read as
                live.
            owner (AdminConnectedAccountOwner): WHOSE credential this is. `unknown` is *not established* and must be
                presented like `platform`, never like `org` — the two wrong answers are asymmetric: a wrong "we are on it" costs
                a support reply, a wrong "fix your token" sends a paying customer hunting something they cannot see.
            secret_ref (str): Vault **pointer** as `mount:path`. A location, not a secret. Blank when the row names no path
                — which is a broken row, and shown rather than hidden.
            scopes (list[str]): Machine scope identifiers the credential was found to carry. Empty is ambiguous on its own —
                read it with `scopes_unverified`.
            scopes_unverified (bool): True when the credential is live but the provider would not enumerate its permissions.
                The honest amber state: empty `scopes` here does **not** mean "holds nothing".
            account_login (str): The account the credential authenticated as, as the provider reported it.
            last_used_at (datetime.datetime | None):
            last_checked_at (datetime.datetime | None): When the credential last passed a check. `null` is "never checked",
                which is a different fact from "checked and failed" and must not render as a tick.
            created_at (datetime.datetime | None):
            detail (str): Free-text note — last error
    """

    source: str
    id: str
    kind: str
    vendor: str
    label: str
    status: str
    owner: AdminConnectedAccountOwner
    secret_ref: str
    scopes: list[str]
    scopes_unverified: bool
    account_login: str
    last_used_at: datetime.datetime | None
    last_checked_at: datetime.datetime | None
    created_at: datetime.datetime | None
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        id = self.id

        kind = self.kind

        vendor = self.vendor

        label = self.label

        status = self.status

        owner = self.owner.value

        secret_ref = self.secret_ref

        scopes = self.scopes

        scopes_unverified = self.scopes_unverified

        account_login = self.account_login

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "id": id,
                "kind": kind,
                "vendor": vendor,
                "label": label,
                "status": status,
                "owner": owner,
                "secret_ref": secret_ref,
                "scopes": scopes,
                "scopes_unverified": scopes_unverified,
                "account_login": account_login,
                "last_used_at": last_used_at,
                "last_checked_at": last_checked_at,
                "created_at": created_at,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        id = d.pop("id")

        kind = d.pop("kind")

        vendor = d.pop("vendor")

        label = d.pop("label")

        status = d.pop("status")

        owner = AdminConnectedAccountOwner(d.pop("owner"))

        secret_ref = d.pop("secret_ref")

        scopes = cast(list[str], d.pop("scopes"))

        scopes_unverified = d.pop("scopes_unverified")

        account_login = d.pop("account_login")

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        detail = d.pop("detail")

        admin_connected_account = cls(
            source=source,
            id=id,
            kind=kind,
            vendor=vendor,
            label=label,
            status=status,
            owner=owner,
            secret_ref=secret_ref,
            scopes=scopes,
            scopes_unverified=scopes_unverified,
            account_login=account_login,
            last_used_at=last_used_at,
            last_checked_at=last_checked_at,
            created_at=created_at,
            detail=detail,
        )

        admin_connected_account.additional_properties = d
        return admin_connected_account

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
