from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_subdomain_status_detail_refusal_type_0_params import SiteSubdomainStatusDetailRefusalType0Params


T = TypeVar("T", bound="SiteSubdomainStatusDetailRefusalType0")


@_attrs_define
class SiteSubdomainStatusDetailRefusalType0:
    """The catalogue form of `status_detail` when the platform wrote it: a `refusal.*` `key` plus its `params`, so the
    dashboard renders the note in the reader's language. Null when `status_detail` is empty or is not a sentence the
    platform writes (a vendor's own text) — show `status_detail` as given then.

        Attributes:
            key (str):  Example: refusal.subdomain.dnsNotOurs.
            params (SiteSubdomainStatusDetailRefusalType0Params):  Example: {'name': 'blog.example.com'}.
    """

    key: str
    params: SiteSubdomainStatusDetailRefusalType0Params

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_subdomain_status_detail_refusal_type_0_params import (
            SiteSubdomainStatusDetailRefusalType0Params,  # noqa: PLC0415
        )

        d = dict(src_dict)
        key = d.pop("key")

        params = SiteSubdomainStatusDetailRefusalType0Params.from_dict(d.pop("params"))

        site_subdomain_status_detail_refusal_type_0 = cls(
            key=key,
            params=params,
        )

        return site_subdomain_status_detail_refusal_type_0
