from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ApplicationSignIn")


@_attrs_define
class ApplicationSignIn:
    """A single-use link that signs the browser in to the site's application as its administrator. Open it at once: it
    expires at `expires_at` (about two minutes) and the site refuses it a second time.

        Attributes:
            url (str): `https://<domain>/zinn-login.php?t=<token>` for a PHP application; `https://<domain>/zinn-
                login#t=<token>` (fragment) for Strapi and Payload. Example: https://cloud.example.com/zinn-
                login.php?t=eyJ2IjoxfQ.c2ln.
            expires_at (datetime.datetime):
    """

    url: str
    expires_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        application_sign_in = cls(
            url=url,
            expires_at=expires_at,
        )

        return application_sign_in
