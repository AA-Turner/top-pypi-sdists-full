from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoAutopilotBrandIntakeInputSocials")


@_attrs_define
class SeoAutopilotBrandIntakeInputSocials:
    """https links, keyed by network.

    Attributes:
        linkedin (str | Unset):
        facebook (str | Unset):
        x (str | Unset):
        instagram (str | Unset):
        youtube (str | Unset):
        tiktok (str | Unset):
    """

    linkedin: str | Unset = UNSET
    facebook: str | Unset = UNSET
    x: str | Unset = UNSET
    instagram: str | Unset = UNSET
    youtube: str | Unset = UNSET
    tiktok: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        linkedin = self.linkedin

        facebook = self.facebook

        x = self.x

        instagram = self.instagram

        youtube = self.youtube

        tiktok = self.tiktok

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if linkedin is not UNSET:
            field_dict["linkedin"] = linkedin
        if facebook is not UNSET:
            field_dict["facebook"] = facebook
        if x is not UNSET:
            field_dict["x"] = x
        if instagram is not UNSET:
            field_dict["instagram"] = instagram
        if youtube is not UNSET:
            field_dict["youtube"] = youtube
        if tiktok is not UNSET:
            field_dict["tiktok"] = tiktok

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        linkedin = d.pop("linkedin", UNSET)

        facebook = d.pop("facebook", UNSET)

        x = d.pop("x", UNSET)

        instagram = d.pop("instagram", UNSET)

        youtube = d.pop("youtube", UNSET)

        tiktok = d.pop("tiktok", UNSET)

        seo_autopilot_brand_intake_input_socials = cls(
            linkedin=linkedin,
            facebook=facebook,
            x=x,
            instagram=instagram,
            youtube=youtube,
            tiktok=tiktok,
        )

        return seo_autopilot_brand_intake_input_socials
