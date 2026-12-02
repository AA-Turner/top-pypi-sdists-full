from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_client_desk_settings_difficulty_bands_item import SeoClientDeskSettingsDifficultyBandsItem
    from ..models.seo_client_desk_settings_wallets import SeoClientDeskSettingsWallets


T = TypeVar("T", bound="SeoClientDeskSettings")


@_attrs_define
class SeoClientDeskSettings:
    """
    Attributes:
        wallets (SeoClientDeskSettingsWallets): {coin/network: receiving address}
        difficulty_bands (list[SeoClientDeskSettingsDifficultyBandsItem] | Unset): Keyword-type bands over 0-100,
            derived from the one engine function.
    """

    wallets: SeoClientDeskSettingsWallets
    difficulty_bands: list[SeoClientDeskSettingsDifficultyBandsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wallets = self.wallets.to_dict()

        difficulty_bands: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.difficulty_bands, Unset):
            difficulty_bands = []
            for difficulty_bands_item_data in self.difficulty_bands:
                difficulty_bands_item = difficulty_bands_item_data.to_dict()
                difficulty_bands.append(difficulty_bands_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "wallets": wallets,
            }
        )
        if difficulty_bands is not UNSET:
            field_dict["difficulty_bands"] = difficulty_bands

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_client_desk_settings_difficulty_bands_item import SeoClientDeskSettingsDifficultyBandsItem  # noqa: PLC0415
        from ..models.seo_client_desk_settings_wallets import SeoClientDeskSettingsWallets  # noqa: PLC0415

        d = dict(src_dict)
        wallets = SeoClientDeskSettingsWallets.from_dict(d.pop("wallets"))

        _difficulty_bands = d.pop("difficulty_bands", UNSET)
        difficulty_bands: list[SeoClientDeskSettingsDifficultyBandsItem] | Unset = UNSET
        if _difficulty_bands is not UNSET:
            difficulty_bands = []
            for difficulty_bands_item_data in _difficulty_bands:
                difficulty_bands_item = SeoClientDeskSettingsDifficultyBandsItem.from_dict(difficulty_bands_item_data)

                difficulty_bands.append(difficulty_bands_item)

        seo_client_desk_settings = cls(
            wallets=wallets,
            difficulty_bands=difficulty_bands,
        )

        seo_client_desk_settings.additional_properties = d
        return seo_client_desk_settings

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
