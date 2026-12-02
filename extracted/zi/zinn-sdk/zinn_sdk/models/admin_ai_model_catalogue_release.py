from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAiModelCatalogueRelease")


@_attrs_define
class AdminAiModelCatalogueRelease:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        published_at (datetime.datetime):
        key_id (str):
        digest (str):
        simulation (bool):
        models_current (int | Unset):
        models_retiring (int | Unset):
    """

    id: UUID
    published_at: datetime.datetime
    key_id: str
    digest: str
    simulation: bool
    models_current: int | Unset = UNSET
    models_retiring: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        published_at = self.published_at.isoformat()

        key_id = self.key_id

        digest = self.digest

        simulation = self.simulation

        models_current = self.models_current

        models_retiring = self.models_retiring

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "published_at": published_at,
                "key_id": key_id,
                "digest": digest,
                "simulation": simulation,
            }
        )
        if models_current is not UNSET:
            field_dict["models_current"] = models_current
        if models_retiring is not UNSET:
            field_dict["models_retiring"] = models_retiring

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        published_at = datetime.datetime.fromisoformat(d.pop("published_at"))

        key_id = d.pop("key_id")

        digest = d.pop("digest")

        simulation = d.pop("simulation")

        models_current = d.pop("models_current", UNSET)

        models_retiring = d.pop("models_retiring", UNSET)

        admin_ai_model_catalogue_release = cls(
            id=id,
            published_at=published_at,
            key_id=key_id,
            digest=digest,
            simulation=simulation,
            models_current=models_current,
            models_retiring=models_retiring,
        )

        admin_ai_model_catalogue_release.additional_properties = d
        return admin_ai_model_catalogue_release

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
