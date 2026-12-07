from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="VerifySeoProLicenceBody")


@_attrs_define
class VerifySeoProLicenceBody:
    """
    Attributes:
        freemius_install_id (str):
        freemius_license_id (str):
    """

    freemius_install_id: str
    freemius_license_id: str

    def to_dict(self) -> dict[str, Any]:
        freemius_install_id = self.freemius_install_id

        freemius_license_id = self.freemius_license_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "freemius_install_id": freemius_install_id,
                "freemius_license_id": freemius_license_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        freemius_install_id = d.pop("freemius_install_id")

        freemius_license_id = d.pop("freemius_license_id")

        verify_seo_pro_licence_body = cls(
            freemius_install_id=freemius_install_id,
            freemius_license_id=freemius_license_id,
        )

        return verify_seo_pro_licence_body
