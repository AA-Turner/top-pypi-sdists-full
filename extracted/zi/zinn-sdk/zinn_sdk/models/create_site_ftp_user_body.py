from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateSiteFtpUserBody")


@_attrs_define
class CreateSiteFtpUserBody:
    """
    Attributes:
        username (str | Unset): The login name to create, **required on a vendor package**. The vendor prefixes it per
            package on some package types, so the value that comes back in `SiteFtpUser.username` is the one that signs in —
            the client shows that, never this. Ignored on our own servers, where the SFTP account is the site's own account.
            Example: deploy.
        password (str | Unset): The account's password, **required on a vendor package and refused on our own servers**.
            Write-only: it is accepted here and appears in no response, no log line and no error body.
        public_key (str | Unset): One OpenSSH public-key line (`ssh-ed25519 AAAA… comment` or `ssh-rsa …`), **required
            on our own servers and refused on a vendor package**. It is written to the site account's `authorized_keys` and
            nowhere else; replacing it means switching SFTP off and on again with the new key. Example: ssh-ed25519
            AAAAC3NzaC1lZDI1NTE5AAAAIA7RXbUyn++t2JIgcwSXxPyF1oJAy0ZYAqzlflZndZKk laptop.
        path (str | Unset): The directory the account is confined to, relative to the package root. Defaults to the
            whole site; narrowing it is how a deployment credential stops being a credential for everything. Default: '/'.
            Example: /public_html.
    """

    username: str | Unset = UNSET
    password: str | Unset = UNSET
    public_key: str | Unset = UNSET
    path: str | Unset = "/"

    def to_dict(self) -> dict[str, Any]:
        username = self.username

        password = self.password

        public_key = self.public_key

        path = self.path

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if username is not UNSET:
            field_dict["username"] = username
        if password is not UNSET:
            field_dict["password"] = password
        if public_key is not UNSET:
            field_dict["public_key"] = public_key
        if path is not UNSET:
            field_dict["path"] = path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        username = d.pop("username", UNSET)

        password = d.pop("password", UNSET)

        public_key = d.pop("public_key", UNSET)

        path = d.pop("path", UNSET)

        create_site_ftp_user_body = cls(
            username=username,
            password=password,
            public_key=public_key,
            path=path,
        )

        return create_site_ftp_user_body
