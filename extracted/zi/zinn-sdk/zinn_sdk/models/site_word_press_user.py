from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressUser")


@_attrs_define
class SiteWordPressUser:
    """One account on a site's WordPress. ⛔ **No password field, in either direction** — the only password on this surface
    travels in a request body.

        Attributes:
            id (str): The account's WordPress id, carried as a string because it is the vendor's identifier rather than
                ours. Example: 12.
            login (str): The name the account signs in with. Example: editor.
            display_name (str): The name shown on the site's posts and comments. Example: Site Editor.
            email (str): The account's email address. Personal data about the customer's **own** users, which is why the
                whole listing is gated on `sites.panel_access`. Example: editor@example.com.
            roles (str): The account's roles, in the vendor's own spelling. Example: editor.
            registered_at (str): When WordPress recorded the account, in the vendor's own format. Not typed as a date-time:
                the platform does not guarantee one, and coercing it would invent precision. Example: 2026-03-11 09:41:02.
            is_administrator (bool): Whether the account is an administrator. ⛔ Set from **which vendor endpoint the row
                came from**, not guessed from the role string — the two lists sit behind two different capability flags.
    """

    id: str
    login: str
    display_name: str
    email: str
    roles: str
    registered_at: str
    is_administrator: bool

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        login = self.login

        display_name = self.display_name

        email = self.email

        roles = self.roles

        registered_at = self.registered_at

        is_administrator = self.is_administrator

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "login": login,
                "display_name": display_name,
                "email": email,
                "roles": roles,
                "registered_at": registered_at,
                "is_administrator": is_administrator,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        login = d.pop("login")

        display_name = d.pop("display_name")

        email = d.pop("email")

        roles = d.pop("roles")

        registered_at = d.pop("registered_at")

        is_administrator = d.pop("is_administrator")

        site_word_press_user = cls(
            id=id,
            login=login,
            display_name=display_name,
            email=email,
            roles=roles,
            registered_at=registered_at,
            is_administrator=is_administrator,
        )

        return site_word_press_user
