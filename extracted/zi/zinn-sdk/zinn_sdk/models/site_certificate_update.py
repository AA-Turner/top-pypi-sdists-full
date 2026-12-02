from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCertificateUpdate")


@_attrs_define
class SiteCertificateUpdate:
    """The settings a customer may change on the certificate card: the HSTS switch (P4-018) and the policy it sends
    (P6e-014). An omitted policy field keeps the current value. A `max-age` outside the offered choices, or `preload`
    without `includeSubDomains` and a year, is refused with 422.

        Attributes:
            hsts_enabled (bool): Turn the "Always use HTTPS" signal (HSTS) on or off for this site.
            hsts_max_age (int | Unset): The `max-age` in seconds; one of `SiteCertificateStatus.hsts_max_age_choices`.
            hsts_include_subdomains (bool | Unset): Send `includeSubDomains`.
            hsts_preload (bool | Unset): Send `preload` (needs `includeSubDomains` and a year's `max-age`).
    """

    hsts_enabled: bool
    hsts_max_age: int | Unset = UNSET
    hsts_include_subdomains: bool | Unset = UNSET
    hsts_preload: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        hsts_enabled = self.hsts_enabled

        hsts_max_age = self.hsts_max_age

        hsts_include_subdomains = self.hsts_include_subdomains

        hsts_preload = self.hsts_preload

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "hsts_enabled": hsts_enabled,
            }
        )
        if hsts_max_age is not UNSET:
            field_dict["hsts_max_age"] = hsts_max_age
        if hsts_include_subdomains is not UNSET:
            field_dict["hsts_include_subdomains"] = hsts_include_subdomains
        if hsts_preload is not UNSET:
            field_dict["hsts_preload"] = hsts_preload

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hsts_enabled = d.pop("hsts_enabled")

        hsts_max_age = d.pop("hsts_max_age", UNSET)

        hsts_include_subdomains = d.pop("hsts_include_subdomains", UNSET)

        hsts_preload = d.pop("hsts_preload", UNSET)

        site_certificate_update = cls(
            hsts_enabled=hsts_enabled,
            hsts_max_age=hsts_max_age,
            hsts_include_subdomains=hsts_include_subdomains,
            hsts_preload=hsts_preload,
        )

        return site_certificate_update
