from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_connect_signup_result_account import SeoConnectSignupResultAccount
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_warning import EmailWarning


T = TypeVar("T", bound="SeoConnectSignupResult")


@_attrs_define
class SeoConnectSignupResult:
    """
    Attributes:
        device_code (str): Secret. Keep it on the server; never show it.
        user_code (str):  Example: BCDF-GHJK.
        verification_uri (str):
        verification_uri_complete (str): Open this in a NEW TAB — the code is filled in.
        expires_in (int): Seconds.
        interval (int): Seconds between polls of `exchangeSeoConnect`.
        account (SeoConnectSignupResultAccount): `created` — check your e-mail to set a password; the site connects once
            you sign in. `exists` — sign in at `verification_uri_complete` and approve the site.
        email_warning (EmailWarning | Unset): MAILQUOTA (owner ruling 2026-11-11): the address is a REAL mailbox that
            cannot take mail right now, so messages we send it may bounce. Never a refusal: the buyer is told and carries on
            or changes the address. `code` is `mailbox_full`; `provider` names the mailbox provider ("Gmail", "Outlook") or
            is empty when it is not one we recognise.
    """

    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str
    expires_in: int
    interval: int
    account: SeoConnectSignupResultAccount
    email_warning: EmailWarning | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_code = self.device_code

        user_code = self.user_code

        verification_uri = self.verification_uri

        verification_uri_complete = self.verification_uri_complete

        expires_in = self.expires_in

        interval = self.interval

        account = self.account.value

        email_warning: dict[str, Any] | Unset = UNSET
        if not isinstance(self.email_warning, Unset):
            email_warning = self.email_warning.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "device_code": device_code,
                "user_code": user_code,
                "verification_uri": verification_uri,
                "verification_uri_complete": verification_uri_complete,
                "expires_in": expires_in,
                "interval": interval,
                "account": account,
            }
        )
        if email_warning is not UNSET:
            field_dict["email_warning"] = email_warning

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_warning import EmailWarning  # noqa: PLC0415

        d = dict(src_dict)
        device_code = d.pop("device_code")

        user_code = d.pop("user_code")

        verification_uri = d.pop("verification_uri")

        verification_uri_complete = d.pop("verification_uri_complete")

        expires_in = d.pop("expires_in")

        interval = d.pop("interval")

        account = SeoConnectSignupResultAccount(d.pop("account"))

        _email_warning = d.pop("email_warning", UNSET)
        email_warning: EmailWarning | Unset
        if isinstance(_email_warning, Unset):
            email_warning = UNSET
        else:
            email_warning = EmailWarning.from_dict(_email_warning)

        seo_connect_signup_result = cls(
            device_code=device_code,
            user_code=user_code,
            verification_uri=verification_uri,
            verification_uri_complete=verification_uri_complete,
            expires_in=expires_in,
            interval=interval,
            account=account,
            email_warning=email_warning,
        )

        seo_connect_signup_result.additional_properties = d
        return seo_connect_signup_result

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
