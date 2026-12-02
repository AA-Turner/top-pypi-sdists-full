from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ai_model_catalogue_change_kind import AdminAiModelCatalogueChangeKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_ai_model_catalogue_change_data import AdminAiModelCatalogueChangeData


T = TypeVar("T", bound="AdminAiModelCatalogueChange")


@_attrs_define
class AdminAiModelCatalogueChange:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        at (datetime.datetime):
        kind (AdminAiModelCatalogueChangeKind):
        provider (str):
        model_id (str):
        detail (str):
        simulation (bool):
        run_id (None | str | Unset):
        data (AdminAiModelCatalogueChangeData | Unset):
    """

    id: UUID
    at: datetime.datetime
    kind: AdminAiModelCatalogueChangeKind
    provider: str
    model_id: str
    detail: str
    simulation: bool
    run_id: None | str | Unset = UNSET
    data: AdminAiModelCatalogueChangeData | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        at = self.at.isoformat()

        kind = self.kind.value

        provider = self.provider

        model_id = self.model_id

        detail = self.detail

        simulation = self.simulation

        run_id: None | str | Unset
        if isinstance(self.run_id, Unset):
            run_id = UNSET
        else:
            run_id = self.run_id

        data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.data, Unset):
            data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "at": at,
                "kind": kind,
                "provider": provider,
                "model_id": model_id,
                "detail": detail,
                "simulation": simulation,
            }
        )
        if run_id is not UNSET:
            field_dict["run_id"] = run_id
        if data is not UNSET:
            field_dict["data"] = data

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ai_model_catalogue_change_data import AdminAiModelCatalogueChangeData  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        kind = AdminAiModelCatalogueChangeKind(d.pop("kind"))

        provider = d.pop("provider")

        model_id = d.pop("model_id")

        detail = d.pop("detail")

        simulation = d.pop("simulation")

        def _parse_run_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        run_id = _parse_run_id(d.pop("run_id", UNSET))

        _data = d.pop("data", UNSET)
        data: AdminAiModelCatalogueChangeData | Unset
        if isinstance(_data, Unset):
            data = UNSET
        else:
            data = AdminAiModelCatalogueChangeData.from_dict(_data)

        admin_ai_model_catalogue_change = cls(
            id=id,
            at=at,
            kind=kind,
            provider=provider,
            model_id=model_id,
            detail=detail,
            simulation=simulation,
            run_id=run_id,
            data=data,
        )

        admin_ai_model_catalogue_change.additional_properties = d
        return admin_ai_model_catalogue_change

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
