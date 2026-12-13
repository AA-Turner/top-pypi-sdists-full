from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_bio_block_kind import SocialBioBlockKind

if TYPE_CHECKING:
    from ..models.social_bio_block_data import SocialBioBlockData


T = TypeVar("T", bound="SocialBioBlock")


@_attrs_define
class SocialBioBlock:
    """
    Attributes:
        id (UUID):
        kind (SocialBioBlockKind):
        position (int):
        label (str):
        url (str):
        data (SocialBioBlockData): Per kind: product {price_minor, currency}; latest_posts {count}; capture
            {consent_text}; video {provider, video_id}. Money in integer minor units.
        enabled (bool):
    """

    id: UUID
    kind: SocialBioBlockKind
    position: int
    label: str
    url: str
    data: SocialBioBlockData
    enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        position = self.position

        label = self.label

        url = self.url

        data = self.data.to_dict()

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "position": position,
                "label": label,
                "url": url,
                "data": data,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_block_data import SocialBioBlockData  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SocialBioBlockKind(d.pop("kind"))

        position = d.pop("position")

        label = d.pop("label")

        url = d.pop("url")

        data = SocialBioBlockData.from_dict(d.pop("data"))

        enabled = d.pop("enabled")

        social_bio_block = cls(
            id=id,
            kind=kind,
            position=position,
            label=label,
            url=url,
            data=data,
            enabled=enabled,
        )

        social_bio_block.additional_properties = d
        return social_bio_block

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
