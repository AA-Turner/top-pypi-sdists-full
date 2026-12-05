from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCertificateUpload")


@_attrs_define
class SiteCertificateUpload:
    """P4-021. The customer's own certificate, in PEM. The certificate must cover every name the site answers to (its
    domain, the www/apex partner and every alias; not our preview address), be inside its validity window, and match the
    private key. `chain` holds the intermediates; a full chain pasted into `certificate` is accepted too (the first
    block is the site's certificate). ⛔ `private_key` (unencrypted PEM) is write-only: it is stored in the secrets vault
    and nowhere else, never returned or logged.

        Attributes:
            certificate (str):
            private_key (str):
            chain (str | Unset):
    """

    certificate: str
    private_key: str
    chain: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        certificate = self.certificate

        private_key = self.private_key

        chain = self.chain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "certificate": certificate,
                "private_key": private_key,
            }
        )
        if chain is not UNSET:
            field_dict["chain"] = chain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        certificate = d.pop("certificate")

        private_key = d.pop("private_key")

        chain = d.pop("chain", UNSET)

        site_certificate_upload = cls(
            certificate=certificate,
            private_key=private_key,
            chain=chain,
        )

        return site_certificate_upload
