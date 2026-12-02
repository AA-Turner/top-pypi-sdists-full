from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateSiteWordPressUserBody")


@_attrs_define
class CreateSiteWordPressUserBody:
    """
    Attributes:
        login (str): The account's login name. WordPress caps `user_login` at 60 characters and rejects anything outside
            this character set, so both are enforced here rather than surfaced as a vendor error. Example: editor.
        email (str): The account's email address. Example: editor@example.com.
        display_name (str): The name shown on the site's posts and comments. Example: Site Editor.
        password (str): The account's password. Write-only: it is accepted here and appears in no response, no log line
            and no error body.
        role (str | Unset): The role to create the account in — any role `listSiteWordPressRoles` reports for this
            install. Omit it (or send `""`) for the platform's default, which is what a vendor with no role field must be
            sent.

            ⛔ **Omitting this field used to be the only option, and the effect was that no customer could add an
            administrator to their own WordPress from our panel at all.** Every account created here landed as a
            `subscriber`, silently, including on hardware we own where any role can be created. The old refusal was correct
            about the managed platform — its create takes no role — and was applied to every platform, so a control the
            fleet has always supported was hidden behind a limitation of one vendor.

            Refused `422` on a platform that has no role field, rather than accepted and ignored. Asking for `administrator`
            additionally requires the package's administrator-management capability: creating one is taking over the site,
            so the lesser `wp_users` capability must not reach it. Example: editor.
    """

    login: str
    email: str
    display_name: str
    password: str
    role: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        login = self.login

        email = self.email

        display_name = self.display_name

        password = self.password

        role = self.role

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "login": login,
                "email": email,
                "display_name": display_name,
                "password": password,
            }
        )
        if role is not UNSET:
            field_dict["role"] = role

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        login = d.pop("login")

        email = d.pop("email")

        display_name = d.pop("display_name")

        password = d.pop("password")

        role = d.pop("role", UNSET)

        create_site_word_press_user_body = cls(
            login=login,
            email=email,
            display_name=display_name,
            password=password,
            role=role,
        )

        return create_site_word_press_user_body
