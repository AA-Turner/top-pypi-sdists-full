from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_build_image_slot import SiteBuildImageSlot


T = TypeVar("T", bound="SiteBuildImageQuoteEnvelopeQuote")


@_attrs_define
class SiteBuildImageQuoteEnvelopeQuote:
    """
    Attributes:
        images (list[SiteBuildImageSlot]):
        already_generated (list[str]): Paths already generated for this draft. Not quoted again.
        unit_price_usd_micros (int):
        total_usd_micros (int):
    """

    images: list[SiteBuildImageSlot]
    already_generated: list[str]
    unit_price_usd_micros: int
    total_usd_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        images = []
        for images_item_data in self.images:
            images_item = images_item_data.to_dict()
            images.append(images_item)

        already_generated = self.already_generated

        unit_price_usd_micros = self.unit_price_usd_micros

        total_usd_micros = self.total_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "images": images,
                "already_generated": already_generated,
                "unit_price_usd_micros": unit_price_usd_micros,
                "total_usd_micros": total_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_build_image_slot import SiteBuildImageSlot  # noqa: PLC0415

        d = dict(src_dict)
        images = []
        _images = d.pop("images")
        for images_item_data in _images:
            images_item = SiteBuildImageSlot.from_dict(images_item_data)

            images.append(images_item)

        already_generated = cast(list[str], d.pop("already_generated"))

        unit_price_usd_micros = d.pop("unit_price_usd_micros")

        total_usd_micros = d.pop("total_usd_micros")

        site_build_image_quote_envelope_quote = cls(
            images=images,
            already_generated=already_generated,
            unit_price_usd_micros=unit_price_usd_micros,
            total_usd_micros=total_usd_micros,
        )

        site_build_image_quote_envelope_quote.additional_properties = d
        return site_build_image_quote_envelope_quote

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
