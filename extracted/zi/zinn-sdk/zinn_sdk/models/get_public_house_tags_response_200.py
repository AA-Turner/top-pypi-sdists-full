from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.get_public_house_tags_response_200_tags import GetPublicHouseTagsResponse200Tags


T = TypeVar("T", bound="GetPublicHouseTagsResponse200")


@_attrs_define
class GetPublicHouseTagsResponse200:
    """
    Attributes:
        networks (list[str]):
        tags (GetPublicHouseTagsResponse200Tags):
    """

    networks: list[str]
    tags: GetPublicHouseTagsResponse200Tags

    def to_dict(self) -> dict[str, Any]:
        networks = self.networks

        tags = self.tags.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "networks": networks,
                "tags": tags,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_public_house_tags_response_200_tags import GetPublicHouseTagsResponse200Tags  # noqa: PLC0415

        d = dict(src_dict)
        networks = cast(list[str], d.pop("networks"))

        tags = GetPublicHouseTagsResponse200Tags.from_dict(d.pop("tags"))

        get_public_house_tags_response_200 = cls(
            networks=networks,
            tags=tags,
        )

        return get_public_house_tags_response_200
