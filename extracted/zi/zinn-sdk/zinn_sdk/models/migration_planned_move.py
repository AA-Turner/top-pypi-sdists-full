from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_planned_target import MigrationPlannedTarget


T = TypeVar("T", bound="MigrationPlannedMove")


@_attrs_define
class MigrationPlannedMove:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        primary_domain (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source_worker_id (None | Unset | UUID):
        source_hostname (str | Unset):
        target (MigrationPlannedTarget | None | Unset):
        blocked_reason (str | Unset): Empty when `target` is set. A **sentence naming the constraint that bit**, not
            "could not place" — an operator has to know whether to add a box or fix a pool label.
    """

    site_id: UUID
    primary_domain: str
    org_id: UUID
    source_worker_id: None | Unset | UUID = UNSET
    source_hostname: str | Unset = UNSET
    target: MigrationPlannedTarget | None | Unset = UNSET
    blocked_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.migration_planned_target import MigrationPlannedTarget  # noqa: PLC0415

        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        org_id = str(self.org_id)

        source_worker_id: None | str | Unset
        if isinstance(self.source_worker_id, Unset):
            source_worker_id = UNSET
        elif isinstance(self.source_worker_id, UUID):
            source_worker_id = str(self.source_worker_id)
        else:
            source_worker_id = self.source_worker_id

        source_hostname = self.source_hostname

        target: dict[str, Any] | None | Unset
        if isinstance(self.target, Unset):
            target = UNSET
        elif isinstance(self.target, MigrationPlannedTarget):
            target = self.target.to_dict()
        else:
            target = self.target

        blocked_reason = self.blocked_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "org_id": org_id,
            }
        )
        if source_worker_id is not UNSET:
            field_dict["source_worker_id"] = source_worker_id
        if source_hostname is not UNSET:
            field_dict["source_hostname"] = source_hostname
        if target is not UNSET:
            field_dict["target"] = target
        if blocked_reason is not UNSET:
            field_dict["blocked_reason"] = blocked_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_planned_target import MigrationPlannedTarget  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        org_id = UUID(d.pop("org_id"))

        def _parse_source_worker_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_worker_id_type_1 = UUID(data)

                return source_worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        source_worker_id = _parse_source_worker_id(d.pop("source_worker_id", UNSET))

        source_hostname = d.pop("source_hostname", UNSET)

        def _parse_target(data: object) -> MigrationPlannedTarget | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                target_type_1 = MigrationPlannedTarget.from_dict(data)

                return target_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MigrationPlannedTarget | None | Unset, data)

        target = _parse_target(d.pop("target", UNSET))

        blocked_reason = d.pop("blocked_reason", UNSET)

        migration_planned_move = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            org_id=org_id,
            source_worker_id=source_worker_id,
            source_hostname=source_hostname,
            target=target,
            blocked_reason=blocked_reason,
        )

        migration_planned_move.additional_properties = d
        return migration_planned_move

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
