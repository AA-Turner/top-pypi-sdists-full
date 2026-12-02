from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.vector_query_result_matches_item_metadata import VectorQueryResultMatchesItemMetadata


T = TypeVar("T", bound="VectorQueryResultMatchesItem")


@_attrs_define
class VectorQueryResultMatchesItem:
    """
    Attributes:
        id (str):
        distance (float): Distance in the index's own metric. Smaller is nearer for every metric we serve.
        metadata (VectorQueryResultMatchesItemMetadata):
    """

    id: str
    distance: float
    metadata: VectorQueryResultMatchesItemMetadata
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        distance = self.distance

        metadata = self.metadata.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "distance": distance,
                "metadata": metadata,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vector_query_result_matches_item_metadata import VectorQueryResultMatchesItemMetadata  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        distance = d.pop("distance")

        metadata = VectorQueryResultMatchesItemMetadata.from_dict(d.pop("metadata"))

        vector_query_result_matches_item = cls(
            id=id,
            distance=distance,
            metadata=metadata,
        )

        vector_query_result_matches_item.additional_properties = d
        return vector_query_result_matches_item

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
