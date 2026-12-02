from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="PanelLoginLink")


@_attrs_define
class PanelLoginLink:
    """⛔⛔ **`url` IS A LIVE CREDENTIAL** — an authenticated administrative session on the customer's panel. Do not log it,
    do not store it, do not put it in an email. It belongs in one browser.

        Attributes:
            url (str): The one-time login URL. Treat it as a secret.
            username (str): Which panel user the session belongs to. Empty means the administrator.
            single_use (bool | None): Whether the link dies on first use. ⛔ `null` is unknown, and a client must not promise
                single-use on the strength of it. Plesk's are single-use, which is a stronger guarantee than any expiry clock —
                which is why no expiry is returned.
    """

    url: str
    username: str
    single_use: bool | None

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        username = self.username

        single_use: bool | None
        single_use = self.single_use

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
                "username": username,
                "single_use": single_use,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        username = d.pop("username")

        def _parse_single_use(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        single_use = _parse_single_use(d.pop("single_use"))

        panel_login_link = cls(
            url=url,
            username=username,
            single_use=single_use,
        )

        return panel_login_link
