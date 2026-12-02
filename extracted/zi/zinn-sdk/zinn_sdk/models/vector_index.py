from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vector_index_metric import VectorIndexMetric
from ..models.vector_index_status import VectorIndexStatus

T = TypeVar("T", bound="VectorIndex")


@_attrs_define
class VectorIndex:
    """
    Attributes:
        id (UUID):
        name (str): Lower-case, hyphenated, unique within the organisation.
        dimension (int): The width your embedding model emits, and the width reads return. Fixed at creation.
        metric (VectorIndexMetric): The distance function. Fixed at creation.
        status (VectorIndexStatus):
        vectors (int): How many vectors the index holds.
        storage_bytes (int): What the index counts for against `vector_index_gb`. A published formula rather than a
            physical table size, so it is reproducible: 96 bytes of row overhead, plus the stored width (4 bytes per value,
            or 2 above 2000 dimensions), plus the byte lengths of your id and metadata.
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    dimension: int
    metric: VectorIndexMetric
    status: VectorIndexStatus
    vectors: int
    storage_bytes: int
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        dimension = self.dimension

        metric = self.metric.value

        status = self.status.value

        vectors = self.vectors

        storage_bytes = self.storage_bytes

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "dimension": dimension,
                "metric": metric,
                "status": status,
                "vectors": vectors,
                "storage_bytes": storage_bytes,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        dimension = d.pop("dimension")

        metric = VectorIndexMetric(d.pop("metric"))

        status = VectorIndexStatus(d.pop("status"))

        vectors = d.pop("vectors")

        storage_bytes = d.pop("storage_bytes")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        vector_index = cls(
            id=id,
            name=name,
            dimension=dimension,
            metric=metric,
            status=status,
            vectors=vectors,
            storage_bytes=storage_bytes,
            created_at=created_at,
        )

        vector_index.additional_properties = d
        return vector_index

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
