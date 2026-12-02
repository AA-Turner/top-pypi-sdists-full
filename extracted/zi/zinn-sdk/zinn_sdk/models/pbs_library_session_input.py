from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pbs_library_session_input_product import PbsLibrarySessionInputProduct

T = TypeVar("T", bound="PbsLibrarySessionInput")


@_attrs_define
class PbsLibrarySessionInput:
    """
    Attributes:
        product (PbsLibrarySessionInputProduct):
        install_id (str):
        license_id (str):
        site_url (str):
        timestamp (int): Unix seconds; within 300 s of the server clock.
        nonce (str):
        signature (str):
    """

    product: PbsLibrarySessionInputProduct
    install_id: str
    license_id: str
    site_url: str
    timestamp: int
    nonce: str
    signature: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product.value

        install_id = self.install_id

        license_id = self.license_id

        site_url = self.site_url

        timestamp = self.timestamp

        nonce = self.nonce

        signature = self.signature

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "install_id": install_id,
                "license_id": license_id,
                "site_url": site_url,
                "timestamp": timestamp,
                "nonce": nonce,
                "signature": signature,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product = PbsLibrarySessionInputProduct(d.pop("product"))

        install_id = d.pop("install_id")

        license_id = d.pop("license_id")

        site_url = d.pop("site_url")

        timestamp = d.pop("timestamp")

        nonce = d.pop("nonce")

        signature = d.pop("signature")

        pbs_library_session_input = cls(
            product=product,
            install_id=install_id,
            license_id=license_id,
            site_url=site_url,
            timestamp=timestamp,
            nonce=nonce,
            signature=signature,
        )

        pbs_library_session_input.additional_properties = d
        return pbs_library_session_input

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
