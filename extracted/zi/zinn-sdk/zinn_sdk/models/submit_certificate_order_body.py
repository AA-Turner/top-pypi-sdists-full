from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SubmitCertificateOrderBody")


@_attrs_define
class SubmitCertificateOrderBody:
    """
    Attributes:
        csr_pem (str): The certificate signing request, PEM. ⛔ Required. Without it the authority has nothing to sign
            and the order is billed and permanently unusable.
    """

    csr_pem: str

    def to_dict(self) -> dict[str, Any]:
        csr_pem = self.csr_pem

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "csr_pem": csr_pem,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        csr_pem = d.pop("csr_pem")

        submit_certificate_order_body = cls(
            csr_pem=csr_pem,
        )

        return submit_certificate_order_body
