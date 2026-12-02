from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_model_notice_surface import AiModelNoticeSurface
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiModelNotice")


@_attrs_define
class AiModelNotice:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        surface (AiModelNoticeSurface):
        object_id (str):
        provider (str):
        from_model (str):
        to_model (str):
        created_at (datetime.datetime):
        object_name (str | Unset):
    """

    id: UUID
    org_id: UUID
    surface: AiModelNoticeSurface
    object_id: str
    provider: str
    from_model: str
    to_model: str
    created_at: datetime.datetime
    object_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        surface = self.surface.value

        object_id = self.object_id

        provider = self.provider

        from_model = self.from_model

        to_model = self.to_model

        created_at = self.created_at.isoformat()

        object_name = self.object_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "surface": surface,
                "object_id": object_id,
                "provider": provider,
                "from_model": from_model,
                "to_model": to_model,
                "created_at": created_at,
            }
        )
        if object_name is not UNSET:
            field_dict["object_name"] = object_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        surface = AiModelNoticeSurface(d.pop("surface"))

        object_id = d.pop("object_id")

        provider = d.pop("provider")

        from_model = d.pop("from_model")

        to_model = d.pop("to_model")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        object_name = d.pop("object_name", UNSET)

        ai_model_notice = cls(
            id=id,
            org_id=org_id,
            surface=surface,
            object_id=object_id,
            provider=provider,
            from_model=from_model,
            to_model=to_model,
            created_at=created_at,
            object_name=object_name,
        )

        ai_model_notice.additional_properties = d
        return ai_model_notice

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
