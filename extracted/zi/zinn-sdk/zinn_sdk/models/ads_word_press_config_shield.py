from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_word_press_config_shield_refusal_type_1 import AdsWordPressConfigShieldRefusalType1
from ..models.ads_word_press_config_shield_refusal_type_2_type_1 import AdsWordPressConfigShieldRefusalType2Type1
from ..models.ads_word_press_config_shield_refusal_type_3_type_1 import AdsWordPressConfigShieldRefusalType3Type1

T = TypeVar("T", bound="AdsWordPressConfigShield")


@_attrs_define
class AdsWordPressConfigShield:
    """
    Attributes:
        enabled (bool):
        refusal (AdsWordPressConfigShieldRefusalType1 | AdsWordPressConfigShieldRefusalType2Type1 |
            AdsWordPressConfigShieldRefusalType3Type1 | None): Why the shield may not score this site's clicks now (a site
            we do not host needs the click-shield add-on; §2.46 good standing). While set, the plugin collects nothing and
            shows the add-on offer.
        max_hits (int):
        dwell_seconds (int):
    """

    enabled: bool
    refusal: (
        AdsWordPressConfigShieldRefusalType1
        | AdsWordPressConfigShieldRefusalType2Type1
        | AdsWordPressConfigShieldRefusalType3Type1
        | None
    )
    max_hits: int
    dwell_seconds: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        refusal: None | str
        if isinstance(self.refusal, AdsWordPressConfigShieldRefusalType1):
            refusal = self.refusal.value
        elif isinstance(self.refusal, AdsWordPressConfigShieldRefusalType2Type1):
            refusal = self.refusal.value
        elif isinstance(self.refusal, AdsWordPressConfigShieldRefusalType3Type1):
            refusal = self.refusal.value
        else:
            refusal = self.refusal

        max_hits = self.max_hits

        dwell_seconds = self.dwell_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "refusal": refusal,
                "max_hits": max_hits,
                "dwell_seconds": dwell_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        def _parse_refusal(
            data: object,
        ) -> (
            AdsWordPressConfigShieldRefusalType1
            | AdsWordPressConfigShieldRefusalType2Type1
            | AdsWordPressConfigShieldRefusalType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_1 = AdsWordPressConfigShieldRefusalType1(data)

                return refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_2_type_1 = AdsWordPressConfigShieldRefusalType2Type1(data)

                return refusal_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_3_type_1 = AdsWordPressConfigShieldRefusalType3Type1(data)

                return refusal_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsWordPressConfigShieldRefusalType1
                | AdsWordPressConfigShieldRefusalType2Type1
                | AdsWordPressConfigShieldRefusalType3Type1
                | None,
                data,
            )

        refusal = _parse_refusal(d.pop("refusal"))

        max_hits = d.pop("max_hits")

        dwell_seconds = d.pop("dwell_seconds")

        ads_word_press_config_shield = cls(
            enabled=enabled,
            refusal=refusal,
            max_hits=max_hits,
            dwell_seconds=dwell_seconds,
        )

        ads_word_press_config_shield.additional_properties = d
        return ads_word_press_config_shield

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
