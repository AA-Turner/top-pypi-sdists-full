from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MeSignInSecurity")


@_attrs_define
class MeSignInSecurity:
    """Whether a person has a second sign-in step (P1-059).

    Attributes:
        checked (bool): False when the identity provider could not be asked.
        authenticator (bool): An authenticator app (one-time codes) is set up.
        passkeys (int): Passkeys and security keys set up.
        two_step (bool): An authenticator app or at least one passkey.
        nudge (bool): Show the "protect your account" prompt.
        password (bool): A password is set.
        email_link_only (bool): No password, no passkey and no linked identity provider, so the e-mailed sign-in link is
            the only way in (a passwordless trial sign-up). The dashboard offers a password or a passkey at once.
    """

    checked: bool
    authenticator: bool
    passkeys: int
    two_step: bool
    nudge: bool
    password: bool
    email_link_only: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked = self.checked

        authenticator = self.authenticator

        passkeys = self.passkeys

        two_step = self.two_step

        nudge = self.nudge

        password = self.password

        email_link_only = self.email_link_only

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checked": checked,
                "authenticator": authenticator,
                "passkeys": passkeys,
                "two_step": two_step,
                "nudge": nudge,
                "password": password,
                "email_link_only": email_link_only,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        checked = d.pop("checked")

        authenticator = d.pop("authenticator")

        passkeys = d.pop("passkeys")

        two_step = d.pop("two_step")

        nudge = d.pop("nudge")

        password = d.pop("password")

        email_link_only = d.pop("email_link_only")

        me_sign_in_security = cls(
            checked=checked,
            authenticator=authenticator,
            passkeys=passkeys,
            two_step=two_step,
            nudge=nudge,
            password=password,
            email_link_only=email_link_only,
        )

        me_sign_in_security.additional_properties = d
        return me_sign_in_security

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
