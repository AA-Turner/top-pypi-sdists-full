from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.registrar_domain_action import RegistrarDomainAction

T = TypeVar("T", bound="RegistrarDomainActionResult")


@_attrs_define
class RegistrarDomainActionResult:
    """
    Attributes:
        action (RegistrarDomainAction):
        auto_renew (bool | None):
        locked (bool | None):
        auth_code (None | str): The EPP code, shown once. Never stored by us.
        pending (bool): The registrar applies the change asynchronously.
    """

    action: RegistrarDomainAction
    auto_renew: bool | None
    locked: bool | None
    auth_code: None | str
    pending: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        auto_renew: bool | None
        auto_renew = self.auto_renew

        locked: bool | None
        locked = self.locked

        auth_code: None | str
        auth_code = self.auth_code

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "auto_renew": auto_renew,
                "locked": locked,
                "auth_code": auth_code,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = RegistrarDomainAction(d.pop("action"))

        def _parse_auto_renew(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        auto_renew = _parse_auto_renew(d.pop("auto_renew"))

        def _parse_locked(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        locked = _parse_locked(d.pop("locked"))

        def _parse_auth_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        auth_code = _parse_auth_code(d.pop("auth_code"))

        pending = d.pop("pending")

        registrar_domain_action_result = cls(
            action=action,
            auto_renew=auto_renew,
            locked=locked,
            auth_code=auth_code,
            pending=pending,
        )

        registrar_domain_action_result.additional_properties = d
        return registrar_domain_action_result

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
