from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdSourcesReportConfiguredItem")


@_attrs_define
class AdSourcesReportConfiguredItem:
    """
    Attributes:
        source (str):
        label (str):
        default_content (str):
    """

    source: str
    label: str
    default_content: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        label = self.label

        default_content = self.default_content

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "label": label,
                "default_content": default_content,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        label = d.pop("label")

        default_content = d.pop("default_content")

        ad_sources_report_configured_item = cls(
            source=source,
            label=label,
            default_content=default_content,
        )

        ad_sources_report_configured_item.additional_properties = d
        return ad_sources_report_configured_item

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
