from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.permission_report import PermissionReport


T = TypeVar("T", bound="TokenValidation")


@_attrs_define
class TokenValidation:
    """Returned with HTTP 200 even when valid is false: whether a token is good is the answer being asked for, not a failed
    request.

        Attributes:
            valid (bool):
            account_login (None | str): The account the token authenticates as, when valid.
            scopes (list[str]):
            missing_scopes (list[str]): Required scopes the token lacks. Empty when the token is valid, and also empty when
                the provider could not enumerate its permissions — in that case the connection is usable but unverified, so this
                must not be read as proof that nothing is missing.
            message (None | str): Human-readable explanation, or null when valid.
            permissions (None | PermissionReport | Unset): The per-permission checklist, exercised against the provider. ⛔
                `null` means **we cannot test this provider's permissions** — it does not mean "nothing is required". The two
                readings produce opposite screens and only one is honest; this is the same two-meanings-one-field defect
                `missing_scopes` above already has, spelled out here so its replacement does not inherit it.
    """

    valid: bool
    account_login: None | str
    scopes: list[str]
    missing_scopes: list[str]
    message: None | str
    permissions: None | PermissionReport | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.permission_report import PermissionReport  # noqa: PLC0415

        valid = self.valid

        account_login: None | str
        account_login = self.account_login

        scopes = self.scopes

        missing_scopes = self.missing_scopes

        message: None | str
        message = self.message

        permissions: dict[str, Any] | None | Unset
        if isinstance(self.permissions, Unset):
            permissions = UNSET
        elif isinstance(self.permissions, PermissionReport):
            permissions = self.permissions.to_dict()
        else:
            permissions = self.permissions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "valid": valid,
                "account_login": account_login,
                "scopes": scopes,
                "missing_scopes": missing_scopes,
                "message": message,
            }
        )
        if permissions is not UNSET:
            field_dict["permissions"] = permissions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.permission_report import PermissionReport  # noqa: PLC0415

        d = dict(src_dict)
        valid = d.pop("valid")

        def _parse_account_login(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        account_login = _parse_account_login(d.pop("account_login"))

        scopes = cast(list[str], d.pop("scopes"))

        missing_scopes = cast(list[str], d.pop("missing_scopes"))

        def _parse_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message = _parse_message(d.pop("message"))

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

        token_validation = cls(
            valid=valid,
            account_login=account_login,
            scopes=scopes,
            missing_scopes=missing_scopes,
            message=message,
            permissions=permissions,
        )

        token_validation.additional_properties = d
        return token_validation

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
