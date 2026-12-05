from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AddSiteFtpUserKeyBody")


@_attrs_define
class AddSiteFtpUserKeyBody:
    """
    Attributes:
        public_key (str): One OpenSSH public key line (`ssh-ed25519 AAAA... comment`).
    """

    public_key: str

    def to_dict(self) -> dict[str, Any]:
        public_key = self.public_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "public_key": public_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        public_key = d.pop("public_key")

        add_site_ftp_user_key_body = cls(
            public_key=public_key,
        )

        return add_site_ftp_user_key_body
