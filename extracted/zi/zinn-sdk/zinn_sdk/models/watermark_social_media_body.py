from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.watermark_social_media_body_position import WatermarkSocialMediaBodyPosition
from ..types import UNSET, Unset

T = TypeVar("T", bound="WatermarkSocialMediaBody")


@_attrs_define
class WatermarkSocialMediaBody:
    """
    Attributes:
        text (str | Unset): Empty when only a logo is used.
        logo_asset_id (None | Unset | UUID): An image in the same library, ideally a PNG with transparency.
        position (WatermarkSocialMediaBodyPosition | Unset):  Default: WatermarkSocialMediaBodyPosition.BOTTOM_RIGHT.
        opacity (int | Unset):  Default: 60.
        scale (int | Unset): Logo width (text height is half) as a percent of the shorter side. Default: 12.
    """

    text: str | Unset = UNSET
    logo_asset_id: None | Unset | UUID = UNSET
    position: WatermarkSocialMediaBodyPosition | Unset = WatermarkSocialMediaBodyPosition.BOTTOM_RIGHT
    opacity: int | Unset = 60
    scale: int | Unset = 12
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        logo_asset_id: None | str | Unset
        if isinstance(self.logo_asset_id, Unset):
            logo_asset_id = UNSET
        elif isinstance(self.logo_asset_id, UUID):
            logo_asset_id = str(self.logo_asset_id)
        else:
            logo_asset_id = self.logo_asset_id

        position: str | Unset = UNSET
        if not isinstance(self.position, Unset):
            position = self.position.value

        opacity = self.opacity

        scale = self.scale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if text is not UNSET:
            field_dict["text"] = text
        if logo_asset_id is not UNSET:
            field_dict["logo_asset_id"] = logo_asset_id
        if position is not UNSET:
            field_dict["position"] = position
        if opacity is not UNSET:
            field_dict["opacity"] = opacity
        if scale is not UNSET:
            field_dict["scale"] = scale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text", UNSET)

        def _parse_logo_asset_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                logo_asset_id_type_0 = UUID(data)

                return logo_asset_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        logo_asset_id = _parse_logo_asset_id(d.pop("logo_asset_id", UNSET))

        _position = d.pop("position", UNSET)
        position: WatermarkSocialMediaBodyPosition | Unset
        if isinstance(_position, Unset):
            position = UNSET
        else:
            position = WatermarkSocialMediaBodyPosition(_position)

        opacity = d.pop("opacity", UNSET)

        scale = d.pop("scale", UNSET)

        watermark_social_media_body = cls(
            text=text,
            logo_asset_id=logo_asset_id,
            position=position,
            opacity=opacity,
            scale=scale,
        )

        watermark_social_media_body.additional_properties = d
        return watermark_social_media_body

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
