from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteFtpUserKey")


@_attrs_define
class SiteFtpUserKey:
    """One public key an SFTP login opens with, identified by its fingerprint.

    Attributes:
        handle (str): `sftp` for the key SFTP was switched on with (replace it through `createSiteFtpUser`), `sftp-2`
            onwards for added keys. Example: sftp-2.
        fingerprint (str): `SHA256:` and the unpadded base64 SHA-256 of the key, exactly as `ssh-keygen -lf` and SFTP
            clients print it. Empty if the key could not be read. Example:
            SHA256:uNiVztksCsDhcc0u9e8BujQXVUpKZIDTMczCvj3tD2s.
        algorithm (str):  Example: ssh-ed25519.
        comment (str): The key's own comment (often `user@machine`); may be empty. Example: deploy@laptop.
    """

    handle: str
    fingerprint: str
    algorithm: str
    comment: str

    def to_dict(self) -> dict[str, Any]:
        handle = self.handle

        fingerprint = self.fingerprint

        algorithm = self.algorithm

        comment = self.comment

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "handle": handle,
                "fingerprint": fingerprint,
                "algorithm": algorithm,
                "comment": comment,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        handle = d.pop("handle")

        fingerprint = d.pop("fingerprint")

        algorithm = d.pop("algorithm")

        comment = d.pop("comment")

        site_ftp_user_key = cls(
            handle=handle,
            fingerprint=fingerprint,
            algorithm=algorithm,
            comment=comment,
        )

        return site_ftp_user_key
