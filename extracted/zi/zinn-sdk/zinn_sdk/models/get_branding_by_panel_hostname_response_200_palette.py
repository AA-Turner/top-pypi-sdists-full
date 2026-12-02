from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetBrandingByPanelHostnameResponse200Palette")


@_attrs_define
class GetBrandingByPanelHostnameResponse200Palette:
    """The brand's colour tokens, so the **logged-out** sign-in card can paint itself.

    ⚖️ The owner asked directly on 2026-09-03 whether a visitor sent to a login from a members-only page reaches *"their
    branded login and not ours"*. They did not: the panel's own anonymous card renders above the session, where no
    authenticated brand lookup can run, so it showed our mark and our product name on a reseller's hostname.

    ⭐ Served here rather than on a new endpoint because this route is already unauthenticated, already keyed by hostname
    alone and already fetched before sign-in to resolve the OIDC client. One fetch, one answer — two endpoints could
    paint one brand's colours under another brand's name.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        get_branding_by_panel_hostname_response_200_palette = cls()

        get_branding_by_panel_hostname_response_200_palette.additional_properties = d
        return get_branding_by_panel_hostname_response_200_palette

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
