from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateMediaOffloadUploadsBody")


@_attrs_define
class CreateMediaOffloadUploadsBody:
    """
    Attributes:
        keys (list[str]):
        sizes (list[int] | Unset): Optional. The byte size of each key, in key order (one per key, else a validation
            `422`). Each size is signed into its upload URL as `content-length`.
        plugin_version (str | Unset):
    """

    keys: list[str]
    sizes: list[int] | Unset = UNSET
    plugin_version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        keys = self.keys

        sizes: list[int] | Unset = UNSET
        if not isinstance(self.sizes, Unset):
            sizes = self.sizes

        plugin_version = self.plugin_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keys": keys,
            }
        )
        if sizes is not UNSET:
            field_dict["sizes"] = sizes
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        keys = cast(list[str], d.pop("keys"))

        sizes = cast(list[int], d.pop("sizes", UNSET))

        plugin_version = d.pop("plugin_version", UNSET)

        create_media_offload_uploads_body = cls(
            keys=keys,
            sizes=sizes,
            plugin_version=plugin_version,
        )

        create_media_offload_uploads_body.additional_properties = d
        return create_media_offload_uploads_body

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
