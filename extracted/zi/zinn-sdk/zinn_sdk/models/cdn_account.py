from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_account_scope import CdnAccountScope

T = TypeVar("T", bound="CdnAccount")


@_attrs_define
class CdnAccount:
    """Which CDN account a site sits on — ⚖️ the owner's *"the customer sees which account, and cannot move it"*
    (2026-08-26). Rotation is staff-only, in the admin pool console.

        Attributes:
            scope (CdnAccountScope): `own` is the customer's own (BYO) account; `platform` is one of our pool accounts.
            label (str): The account's name — populated for `own` ONLY, and empty for `platform`.

                ⛔⛔ **The emptiness is a refusal, not missing data.** On a Footprint-Free line the pool account is precisely the
                clustering key the product exists to hide: the same label on two sites links them more reliably than any DNS
                record. `provider` is already blanked on a managed line for the weaker version of this reason (register #93), so
                serving the account label would undo that suppression and more. Also empty on a managed line even for an `own`
                account, where a customer's own account login is *more* identifying than a vendor name, not less.
            vendor (str): Driver registry name (`cloudflare`, `bunnycdn`, `cdn77`). Empty on a managed line, for the reason
                `label` gives.
            credential_ok (bool | None): **Tri-state, and the null is the point (§2.44).** `true` = exercised and works.
                `false` = exercised and broken; the customer must act. `null` = **not checked, or no verdict could be obtained**
                — an unreachable vendor is not evidence about a token.

                ⛔ A client that renders two states is wrong in one direction or the other: folding `null` into `true` shows an
                unchecked credential as healthy, and folding it into `false` shows a red banner to a customer whose credential
                is fine.

                ⭐ Always `null` for a `platform` account. Our own pool credential's health is not something a customer can act
                on, and a red banner about our token on their screen is noise they cannot clear; staff see it in the admin pool
                console.
            missing_permissions (list[str]): Permission keys the last check proved ABSENT — what the customer has to go and
                grant at their vendor. ⛔ Keys only: never a credential, and never a vendor exception's own text, which can carry
                the request URL and with it the token.
            checked_at (datetime.datetime | None): When the credential was last exercised, or null for never. ⛔ Null here
                and `credential_ok: null` are the same fact seen twice and a client should say "not checked yet", never leave a
                blank.
    """

    scope: CdnAccountScope
    label: str
    vendor: str
    credential_ok: bool | None
    missing_permissions: list[str]
    checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scope = self.scope.value

        label = self.label

        vendor = self.vendor

        credential_ok: bool | None
        credential_ok = self.credential_ok

        missing_permissions = self.missing_permissions

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scope": scope,
                "label": label,
                "vendor": vendor,
                "credential_ok": credential_ok,
                "missing_permissions": missing_permissions,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = CdnAccountScope(d.pop("scope"))

        label = d.pop("label")

        vendor = d.pop("vendor")

        def _parse_credential_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        credential_ok = _parse_credential_ok(d.pop("credential_ok"))

        missing_permissions = cast(list[str], d.pop("missing_permissions"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        cdn_account = cls(
            scope=scope,
            label=label,
            vendor=vendor,
            credential_ok=credential_ok,
            missing_permissions=missing_permissions,
            checked_at=checked_at,
        )

        cdn_account.additional_properties = d
        return cdn_account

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
