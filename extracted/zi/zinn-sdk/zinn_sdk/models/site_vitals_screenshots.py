from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_vitals_screenshot_frame import SiteVitalsScreenshotFrame


T = TypeVar("T", bound="SiteVitalsScreenshots")


@_attrs_define
class SiteVitalsScreenshots:
    """What the page looked like while it loaded — the filmstrip and the finished render.

    `available` is reported separately from the parent envelope's flag because a perfectly good measurement can carry no
    pictures: a `field` (CrUX) reading photographs nothing, and a `lab` reading taken while the platform's object
    storage was unconfigured stored nothing. An empty `frames` list on its own would make "we did not keep the pictures"
    look identical to "the page rendered nothing".

        Attributes:
            available (bool):
            final_url (str): Presigned URL for the finished-page screenshot. Empty when there is none.
            frames (list[SiteVitalsScreenshotFrame]): The filmstrip, oldest frame first.
    """

    available: bool
    final_url: str
    frames: list[SiteVitalsScreenshotFrame]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        final_url = self.final_url

        frames = []
        for frames_item_data in self.frames:
            frames_item = frames_item_data.to_dict()
            frames.append(frames_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "final_url": final_url,
                "frames": frames,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_vitals_screenshot_frame import SiteVitalsScreenshotFrame  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        final_url = d.pop("final_url")

        frames = []
        _frames = d.pop("frames")
        for frames_item_data in _frames:
            frames_item = SiteVitalsScreenshotFrame.from_dict(frames_item_data)

            frames.append(frames_item)

        site_vitals_screenshots = cls(
            available=available,
            final_url=final_url,
            frames=frames,
        )

        site_vitals_screenshots.additional_properties = d
        return site_vitals_screenshots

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
