from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_ai_model_catalogue_run_providers import AdminAiModelCatalogueRunProviders


T = TypeVar("T", bound="AdminAiModelCatalogueRun")


@_attrs_define
class AdminAiModelCatalogueRun:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        simulation (bool):
        outcome (str): ok, or partial when a provider's list could not be read.
        workflow_id (str | Unset):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
        providers (AdminAiModelCatalogueRunProviders | Unset):
        added (int | Unset):
        retiring (int | Unset):
        removed (int | Unset):
        migrated (int | Unset):
        release_id (None | str | Unset):
    """

    id: UUID
    simulation: bool
    outcome: str
    workflow_id: str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    providers: AdminAiModelCatalogueRunProviders | Unset = UNSET
    added: int | Unset = UNSET
    retiring: int | Unset = UNSET
    removed: int | Unset = UNSET
    migrated: int | Unset = UNSET
    release_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        simulation = self.simulation

        outcome = self.outcome

        workflow_id = self.workflow_id

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        providers: dict[str, Any] | Unset = UNSET
        if not isinstance(self.providers, Unset):
            providers = self.providers.to_dict()

        added = self.added

        retiring = self.retiring

        removed = self.removed

        migrated = self.migrated

        release_id: None | str | Unset
        if isinstance(self.release_id, Unset):
            release_id = UNSET
        else:
            release_id = self.release_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "simulation": simulation,
                "outcome": outcome,
            }
        )
        if workflow_id is not UNSET:
            field_dict["workflow_id"] = workflow_id
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if providers is not UNSET:
            field_dict["providers"] = providers
        if added is not UNSET:
            field_dict["added"] = added
        if retiring is not UNSET:
            field_dict["retiring"] = retiring
        if removed is not UNSET:
            field_dict["removed"] = removed
        if migrated is not UNSET:
            field_dict["migrated"] = migrated
        if release_id is not UNSET:
            field_dict["release_id"] = release_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ai_model_catalogue_run_providers import AdminAiModelCatalogueRunProviders  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        simulation = d.pop("simulation")

        outcome = d.pop("outcome")

        workflow_id = d.pop("workflow_id", UNSET)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        _providers = d.pop("providers", UNSET)
        providers: AdminAiModelCatalogueRunProviders | Unset
        if isinstance(_providers, Unset):
            providers = UNSET
        else:
            providers = AdminAiModelCatalogueRunProviders.from_dict(_providers)

        added = d.pop("added", UNSET)

        retiring = d.pop("retiring", UNSET)

        removed = d.pop("removed", UNSET)

        migrated = d.pop("migrated", UNSET)

        def _parse_release_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        release_id = _parse_release_id(d.pop("release_id", UNSET))

        admin_ai_model_catalogue_run = cls(
            id=id,
            simulation=simulation,
            outcome=outcome,
            workflow_id=workflow_id,
            started_at=started_at,
            finished_at=finished_at,
            providers=providers,
            added=added,
            retiring=retiring,
            removed=removed,
            migrated=migrated,
            release_id=release_id,
        )

        admin_ai_model_catalogue_run.additional_properties = d
        return admin_ai_model_catalogue_run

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
