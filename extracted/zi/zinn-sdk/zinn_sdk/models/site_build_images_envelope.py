from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_build import SiteBuild
    from ..models.site_build_image import SiteBuildImage


T = TypeVar("T", bound="SiteBuildImagesEnvelope")


@_attrs_define
class SiteBuildImagesEnvelope:
    """
    Attributes:
        images (list[SiteBuildImage]):
        build (SiteBuild): One "describe a site and we build it" run.

            `files` is present on the **detail** and create responses and absent from the **list**, deliberately: a
            generated tree can be a hundred kilobytes, and a list of thirty drafts that inlined every one would be a
            response no client can render. `file_count` is always present so a list can still say something true.
    """

    images: list[SiteBuildImage]
    build: SiteBuild
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        images = []
        for images_item_data in self.images:
            images_item = images_item_data.to_dict()
            images.append(images_item)

        build = self.build.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "images": images,
                "build": build,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_build import SiteBuild  # noqa: PLC0415
        from ..models.site_build_image import SiteBuildImage  # noqa: PLC0415

        d = dict(src_dict)
        images = []
        _images = d.pop("images")
        for images_item_data in _images:
            images_item = SiteBuildImage.from_dict(images_item_data)

            images.append(images_item)

        build = SiteBuild.from_dict(d.pop("build"))

        site_build_images_envelope = cls(
            images=images,
            build=build,
        )

        site_build_images_envelope.additional_properties = d
        return site_build_images_envelope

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
