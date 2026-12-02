from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_google_says_code import AdsGoogleSaysCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsGoogleSays")


@_attrs_define
class AdsGoogleSays:
    """za-334 — one of Google's own `ad_group_ad.action_items` for the ad ("A list of recommendations to improve the ad
    strength", Google Ads API v25), as a code the dashboard says in every language; `text` is Google's English wording,
    verbatim (`googleOther` shows it as written).

        Attributes:
            code (AdsGoogleSaysCode):
            text (str):
            have (int | Unset): `googleSitelinks`: how many more Google asks for.
    """

    code: AdsGoogleSaysCode
    text: str
    have: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        text = self.text

        have = self.have

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "text": text,
            }
        )
        if have is not UNSET:
            field_dict["have"] = have

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = AdsGoogleSaysCode(d.pop("code"))

        text = d.pop("text")

        have = d.pop("have", UNSET)

        ads_google_says = cls(
            code=code,
            text=text,
            have=have,
        )

        ads_google_says.additional_properties = d
        return ads_google_says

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
