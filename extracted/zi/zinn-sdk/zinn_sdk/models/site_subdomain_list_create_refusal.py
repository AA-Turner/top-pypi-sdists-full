from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_subdomain_list_create_refusal_params import SiteSubdomainListCreateRefusalParams


T = TypeVar("T", bound="SiteSubdomainListCreateRefusal")


@_attrs_define
class SiteSubdomainListCreateRefusal:
    """Present only when NO create can succeed whatever name is typed: own-fleet subdomains on a site still on its
    temporary preview address (every name the panel composes lands under the preview domain, which cannot carry
    subdomains). A `refusal.*` `key` plus its `params`, so the panel shows the reason in the reader's language instead
    of offering the form (SIGNUP422, 2026-12-15).

        Attributes:
            key (str):  Example: refusal.subdomainsCard.previewAddress.
            params (SiteSubdomainListCreateRefusalParams):  Example: {}.
    """

    key: str
    params: SiteSubdomainListCreateRefusalParams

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
        from ..models.site_subdomain_list_create_refusal_params import SiteSubdomainListCreateRefusalParams  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = SiteSubdomainListCreateRefusalParams.from_dict(d.pop("params"))

        site_subdomain_list_create_refusal = cls(
            key=key,
            params=params,
        )

        return site_subdomain_list_create_refusal
