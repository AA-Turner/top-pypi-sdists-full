from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteLoginCheckKeys")


@_attrs_define
class SiteLoginCheckKeys:
    """
    Attributes:
        sitekey (str): Your widget's sitekey (0x…).
        secret (str): Your widget's secret key. Checked with Cloudflare, kept in Vault, never returned.
    """

    sitekey: str
    secret: str

    def to_dict(self) -> dict[str, Any]:
        sitekey = self.sitekey

        secret = self.secret

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sitekey": sitekey,
                "secret": secret,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sitekey = d.pop("sitekey")

        secret = d.pop("secret")

        site_login_check_keys = cls(
            sitekey=sitekey,
            secret=secret,
        )

        return site_login_check_keys
