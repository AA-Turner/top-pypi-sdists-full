from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_canonical_host_update_canonical_host import SiteCanonicalHostUpdateCanonicalHost
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCanonicalHostUpdate")


@_attrs_define
class SiteCanonicalHostUpdate:
    """
    Attributes:
        canonical_host (SiteCanonicalHostUpdateCanonicalHost | Unset):
        force_https (bool | Unset):
    """

    canonical_host: SiteCanonicalHostUpdateCanonicalHost | Unset = UNSET
    force_https: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        canonical_host: str | Unset = UNSET
        if not isinstance(self.canonical_host, Unset):
            canonical_host = self.canonical_host.value

        force_https = self.force_https

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if canonical_host is not UNSET:
            field_dict["canonical_host"] = canonical_host
        if force_https is not UNSET:
            field_dict["force_https"] = force_https

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _canonical_host = d.pop("canonical_host", UNSET)
        canonical_host: SiteCanonicalHostUpdateCanonicalHost | Unset
        if isinstance(_canonical_host, Unset):
            canonical_host = UNSET
        else:
            canonical_host = SiteCanonicalHostUpdateCanonicalHost(_canonical_host)

        force_https = d.pop("force_https", UNSET)

        site_canonical_host_update = cls(
            canonical_host=canonical_host,
            force_https=force_https,
        )

        return site_canonical_host_update
