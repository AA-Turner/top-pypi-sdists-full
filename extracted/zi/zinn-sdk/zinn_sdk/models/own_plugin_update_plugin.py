from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.own_plugin_update_plugin_source import OwnPluginUpdatePluginSource

T = TypeVar("T", bound="OwnPluginUpdatePlugin")


@_attrs_define
class OwnPluginUpdatePlugin:
    """
    Attributes:
        slug (str):
        source (OwnPluginUpdatePluginSource):
        from_ (str):
        to (str):
    """

    slug: str
    source: OwnPluginUpdatePluginSource
    from_: str
    to: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        source = self.source.value

        from_ = self.from_

        to = self.to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "source": source,
                "from": from_,
                "to": to,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        source = OwnPluginUpdatePluginSource(d.pop("source"))

        from_ = d.pop("from")

        to = d.pop("to")

        own_plugin_update_plugin = cls(
            slug=slug,
            source=source,
            from_=from_,
            to=to,
        )

        own_plugin_update_plugin.additional_properties = d
        return own_plugin_update_plugin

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
