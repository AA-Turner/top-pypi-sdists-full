from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_word_press_config import AdsWordPressConfig


T = TypeVar("T", bound="ClaimAdsWordPressSiteResponse201")


@_attrs_define
class ClaimAdsWordPressSiteResponse201:
    """
    Attributes:
        token (str): zwp_… — store it; it is never shown again.
        config (AdsWordPressConfig): What the Zinn® Ads plugin needs to run. Public ids only, never a credential.
    """

    token: str
    config: AdsWordPressConfig
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        config = self.config.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "config": config,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_word_press_config import AdsWordPressConfig  # noqa: PLC0415

        d = dict(src_dict)
        token = d.pop("token")

        config = AdsWordPressConfig.from_dict(d.pop("config"))

        claim_ads_word_press_site_response_201 = cls(
            token=token,
            config=config,
        )

        claim_ads_word_press_site_response_201.additional_properties = d
        return claim_ads_word_press_site_response_201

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
