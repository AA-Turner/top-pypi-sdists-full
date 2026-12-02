from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_page_fix_edit import AdsPageFixEdit


T = TypeVar("T", bound="PreviewAdsPageFixResponse200Data")


@_attrs_define
class PreviewAdsPageFixResponse200Data:
    """
    Attributes:
        before (str):
        after (str):
        url (str):
        edits (list[AdsPageFixEdit]):
    """

    before: str
    after: str
    url: str
    edits: list[AdsPageFixEdit]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        before = self.before

        after = self.after

        url = self.url

        edits = []
        for edits_item_data in self.edits:
            edits_item = edits_item_data.to_dict()
            edits.append(edits_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "before": before,
                "after": after,
                "url": url,
                "edits": edits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_page_fix_edit import AdsPageFixEdit  # noqa: PLC0415

        d = dict(src_dict)
        before = d.pop("before")

        after = d.pop("after")

        url = d.pop("url")

        edits = []
        _edits = d.pop("edits")
        for edits_item_data in _edits:
            edits_item = AdsPageFixEdit.from_dict(edits_item_data)

            edits.append(edits_item)

        preview_ads_page_fix_response_200_data = cls(
            before=before,
            after=after,
            url=url,
            edits=edits,
        )

        preview_ads_page_fix_response_200_data.additional_properties = d
        return preview_ads_page_fix_response_200_data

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
