from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_bio_block_write_kind import SocialBioBlockWriteKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_bio_block_write_data import SocialBioBlockWriteData


T = TypeVar("T", bound="SocialBioBlockWrite")


@_attrs_define
class SocialBioBlockWrite:
    """
    Attributes:
        kind (SocialBioBlockWriteKind | Unset): Required on create.
        label (str | Unset):
        url (str | Unset):
        data (SocialBioBlockWriteData | Unset):
        enabled (bool | Unset):
    """

    kind: SocialBioBlockWriteKind | Unset = UNSET
    label: str | Unset = UNSET
    url: str | Unset = UNSET
    data: SocialBioBlockWriteData | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        label = self.label

        url = self.url

        data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.data, Unset):
            data = self.data.to_dict()

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if label is not UNSET:
            field_dict["label"] = label
        if url is not UNSET:
            field_dict["url"] = url
        if data is not UNSET:
            field_dict["data"] = data
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_block_write_data import SocialBioBlockWriteData  # noqa: PLC0415

        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: SocialBioBlockWriteKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = SocialBioBlockWriteKind(_kind)

        label = d.pop("label", UNSET)

        url = d.pop("url", UNSET)

        _data = d.pop("data", UNSET)
        data: SocialBioBlockWriteData | Unset
        if isinstance(_data, Unset):
            data = UNSET
        else:
            data = SocialBioBlockWriteData.from_dict(_data)

        enabled = d.pop("enabled", UNSET)

        social_bio_block_write = cls(
            kind=kind,
            label=label,
            url=url,
            data=data,
            enabled=enabled,
        )

        social_bio_block_write.additional_properties = d
        return social_bio_block_write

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
