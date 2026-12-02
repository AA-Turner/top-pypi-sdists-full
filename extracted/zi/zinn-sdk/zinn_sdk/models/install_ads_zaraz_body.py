from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="InstallAdsZarazBody")


@_attrs_define
class InstallAdsZarazBody:
    """
    Attributes:
        consent (bool | Unset): Ask visitors for consent with Zaraz's banner (a banner already on stays on). Default:
            True.
    """

    consent: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        consent = self.consent

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if consent is not UNSET:
            field_dict["consent"] = consent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        consent = d.pop("consent", UNSET)

        install_ads_zaraz_body = cls(
            consent=consent,
        )

        return install_ads_zaraz_body
