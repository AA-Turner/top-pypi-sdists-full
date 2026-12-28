from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_segment_preview_sample_item import EmailMarketingSegmentPreviewSampleItem


T = TypeVar("T", bound="EmailMarketingSegmentPreview")


@_attrs_define
class EmailMarketingSegmentPreview:
    """
    Attributes:
        contacts (int):
        sample (list[EmailMarketingSegmentPreviewSampleItem]):
    """

    contacts: int
    sample: list[EmailMarketingSegmentPreviewSampleItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        contacts = self.contacts

        sample = []
        for sample_item_data in self.sample:
            sample_item = sample_item_data.to_dict()
            sample.append(sample_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contacts": contacts,
                "sample": sample,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_segment_preview_sample_item import EmailMarketingSegmentPreviewSampleItem  # noqa: PLC0415

        d = dict(src_dict)
        contacts = d.pop("contacts")

        sample = []
        _sample = d.pop("sample")
        for sample_item_data in _sample:
            sample_item = EmailMarketingSegmentPreviewSampleItem.from_dict(sample_item_data)

            sample.append(sample_item)

        email_marketing_segment_preview = cls(
            contacts=contacts,
            sample=sample,
        )

        email_marketing_segment_preview.additional_properties = d
        return email_marketing_segment_preview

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
