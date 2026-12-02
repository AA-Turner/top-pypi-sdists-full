from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.permission_check import PermissionCheck


T = TypeVar("T", bound="PermissionReport")


@_attrs_define
class PermissionReport:
    """
    Attributes:
        credential_valid (bool): A statement about the **credential**, not about the permissions. `false` means the
            provider rejected it outright, in which case the rows are not meaningful and the screen must say "this
            credential is dead" — never "these permissions are missing", which sends the customer to tick boxes that are
            already ticked.
        usable (bool): Whether we may store and use this credential: alive, with no **proved** absence of anything
            required. ⛔ Deliberately not "every row passed" — a brand-new account with no zone on it yet has unknowable
            zone-scoped rows, and blocking on those would make the very first connection impossible.
        checks (list[PermissionCheck]): One row per permission, in a stable catalogue order rather than the order the
            checks happened to finish in — a checklist whose rows reshuffle between two retests looks broken to the person
            reading it.
        missing (list[str]): Required permissions the provider **proved** are absent. Not the unknowns.
        unverified (list[str]): Permissions we could not determine either way. The honest amber set.
        account_ref (str): The account or zone the provider reported — discovered, never assumed.
        detail (str): An overall explanation, used mainly for a rejected credential.
        checked_at (datetime.datetime | None): When this was taken. ⛔ Never render the report without it: a checklist
            with no date on it is indistinguishable from a live one and will be read as live, when in fact the customer can
            revoke a permission at their vendor a second after it was written and nothing here would know.
        target (str | Unset): The connection target this report was judged for (`""` = the provider default, `pages` =
            Cloudflare Pages only). A retest re-judges for the same target.
        required (list[str] | Unset): The permission keys this target requires, in catalogue order. Every other row is
            optional for this connection.
    """

    credential_valid: bool
    usable: bool
    checks: list[PermissionCheck]
    missing: list[str]
    unverified: list[str]
    account_ref: str
    detail: str
    checked_at: datetime.datetime | None
    target: str | Unset = UNSET
    required: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        credential_valid = self.credential_valid

        usable = self.usable

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        missing = self.missing

        unverified = self.unverified

        account_ref = self.account_ref

        detail = self.detail

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        target = self.target

        required: list[str] | Unset = UNSET
        if not isinstance(self.required, Unset):
            required = self.required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "credential_valid": credential_valid,
                "usable": usable,
                "checks": checks,
                "missing": missing,
                "unverified": unverified,
                "account_ref": account_ref,
                "detail": detail,
                "checked_at": checked_at,
            }
        )
        if target is not UNSET:
            field_dict["target"] = target
        if required is not UNSET:
            field_dict["required"] = required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.permission_check import PermissionCheck  # noqa: PLC0415

        d = dict(src_dict)
        credential_valid = d.pop("credential_valid")

        usable = d.pop("usable")

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = PermissionCheck.from_dict(checks_item_data)

            checks.append(checks_item)

        missing = cast(list[str], d.pop("missing"))

        unverified = cast(list[str], d.pop("unverified"))

        account_ref = d.pop("account_ref")

        detail = d.pop("detail")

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

        target = d.pop("target", UNSET)

        required = cast(list[str], d.pop("required", UNSET))

        permission_report = cls(
            credential_valid=credential_valid,
            usable=usable,
            checks=checks,
            missing=missing,
            unverified=unverified,
            account_ref=account_ref,
            detail=detail,
            checked_at=checked_at,
            target=target,
            required=required,
        )

        permission_report.additional_properties = d
        return permission_report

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
