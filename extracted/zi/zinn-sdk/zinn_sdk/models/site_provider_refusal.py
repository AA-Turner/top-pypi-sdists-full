from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_provider_refusal_kind import SiteProviderRefusalKind

T = TypeVar("T", bound="SiteProviderRefusal")


@_attrs_define
class SiteProviderRefusal:
    """
    Attributes:
        kind (SiteProviderRefusalKind): Why the provider refused, as a catalogue key the client localises
            (`sites.providerRefused.reason.<kind>`).
        code (int | None): The provider's own error number where it has one (Cloudflare 1097, 1061, ...).
        vendor (str): The refusing vendor - only when it is the one the customer chose for this site (CLAUDE.md §2.57);
            `""` when the platform chose it, and the client says "the network this site was set up on". Example: cloudflare.
    """

    kind: SiteProviderRefusalKind
    code: int | None
    vendor: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        code: int | None
        code = self.code

        vendor = self.vendor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "code": code,
                "vendor": vendor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SiteProviderRefusalKind(d.pop("kind"))

        def _parse_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        code = _parse_code(d.pop("code"))

        vendor = d.pop("vendor")

        site_provider_refusal = cls(
            kind=kind,
            code=code,
            vendor=vendor,
        )

        site_provider_refusal.additional_properties = d
        return site_provider_refusal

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
