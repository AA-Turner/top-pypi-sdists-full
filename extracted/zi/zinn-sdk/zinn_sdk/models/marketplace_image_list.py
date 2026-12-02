from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_image import MarketplaceImage
    from ..models.marketplace_image_policy import MarketplaceImagePolicy


T = TypeVar("T", bound="MarketplaceImageList")


@_attrs_define
class MarketplaceImageList:
    """
    Attributes:
        images (list[MarketplaceImage]):
        policy (MarketplaceImagePolicy): The effective limits — the listing type's, merged over the platform defaults.
    """

    images: list[MarketplaceImage]
    policy: MarketplaceImagePolicy
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        images = []
        for images_item_data in self.images:
            images_item = images_item_data.to_dict()
            images.append(images_item)

        policy = self.policy.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "images": images,
                "policy": policy,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_image import MarketplaceImage  # noqa: PLC0415
        from ..models.marketplace_image_policy import MarketplaceImagePolicy  # noqa: PLC0415

        d = dict(src_dict)
        images = []
        _images = d.pop("images")
        for images_item_data in _images:
            images_item = MarketplaceImage.from_dict(images_item_data)

            images.append(images_item)

        policy = MarketplaceImagePolicy.from_dict(d.pop("policy"))

        marketplace_image_list = cls(
            images=images,
            policy=policy,
        )

        marketplace_image_list.additional_properties = d
        return marketplace_image_list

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
