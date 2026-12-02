from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_preview_unavailable_reason import SitePreviewUnavailableReason

if TYPE_CHECKING:
    from ..models.site_preview_url import SitePreviewUrl


T = TypeVar("T", bound="SitePreview")


@_attrs_define
class SitePreview:
    """How to view a site before its DNS resolves. An empty `urls` with an `unavailable_reason` is a valid answer, not an
    error.

        Attributes:
            urls (list[SitePreviewUrl]): Every preview URL the platform serves for this site.
            unavailable_reason (SitePreviewUnavailableReason): Why there is no usable preview URL, blank when there is one.
                A stable machine identifier the client localises — never display text. Example: none_issued.
    """

    urls: list[SitePreviewUrl]
    unavailable_reason: SitePreviewUnavailableReason

    def to_dict(self) -> dict[str, Any]:
        urls = []
        for urls_item_data in self.urls:
            urls_item = urls_item_data.to_dict()
            urls.append(urls_item)

        unavailable_reason = self.unavailable_reason.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "urls": urls,
                "unavailable_reason": unavailable_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_preview_url import SitePreviewUrl  # noqa: PLC0415

        d = dict(src_dict)
        urls = []
        _urls = d.pop("urls")
        for urls_item_data in _urls:
            urls_item = SitePreviewUrl.from_dict(urls_item_data)

            urls.append(urls_item)

        unavailable_reason = SitePreviewUnavailableReason(d.pop("unavailable_reason"))

        site_preview = cls(
            urls=urls,
            unavailable_reason=unavailable_reason,
        )

        return site_preview
