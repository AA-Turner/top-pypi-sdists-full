from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BoardsBrand")


@_attrs_define
class BoardsBrand:
    """The identity a board share link carries, plus whether the plan includes it. ⛔ Narrower than `ResellerBrand` on
    purpose — no panel hostname and no sending domain, because a Boards plan buys branding on a shared board and nothing
    else.

        Attributes:
            configured (bool): Whether a brand row exists yet. False renders an empty form, not a 404.
            entitled (bool): Whether branding on shared boards is on this org's plan. ⛔ Computed on the shared-board
                surface, so a Boards Business org reads `true` here while holding no platform-wide white-label.
            surface (str): Which branding surface this answer is about. Always `shared_board`.
            name (str):
            logo_url (str): Where the stored mark is served from, or empty. Read-only — the logo is an upload.
            primary_colour (str):
    """

    configured: bool
    entitled: bool
    surface: str
    name: str
    logo_url: str
    primary_colour: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        entitled = self.entitled

        surface = self.surface

        name = self.name

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "entitled": entitled,
                "surface": surface,
                "name": name,
                "logo_url": logo_url,
                "primary_colour": primary_colour,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        entitled = d.pop("entitled")

        surface = d.pop("surface")

        name = d.pop("name")

        logo_url = d.pop("logo_url")

        primary_colour = d.pop("primary_colour")

        boards_brand = cls(
            configured=configured,
            entitled=entitled,
            surface=surface,
            name=name,
            logo_url=logo_url,
            primary_colour=primary_colour,
        )

        boards_brand.additional_properties = d
        return boards_brand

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
