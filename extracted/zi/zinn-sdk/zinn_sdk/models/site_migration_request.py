from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_mode import MigrationMode
from ..models.migration_reason import MigrationReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMigrationRequest")


@_attrs_define
class SiteMigrationRequest:
    """
    Attributes:
        reason (MigrationReason | Unset): Why a site is being moved. Five real triggers and they are not one problem
            (docs/88 §1). Only `customer_request` lets an operator name the destination; the other four are the *product*
            and resolve through the pool predicate, because a hand-picked target is how a Footprint-Free site quietly lands
            on a mainstream box. `capacity` (more storage than the box holds) is pinned by the platform. `own_vps` and
            `own_vps_rollback` (docs/88 §11) are system-only — the move onto, and back from, the customer's own server; the
            admin move APIs refuse them as a request value.
        mode (MigrationMode | Unset): How the gap between the snapshot and the cutover is handled. The site keeps
            serving and the customer keeps writing throughout, so rows written after the snapshot are not carried by the
            restore. `fast_differential` closes that gap with a second sync immediately before the cutover;
            `consistent_readonly` makes the site read-only for the snapshot instead. ⛔ These are **not equivalent** and the
            choice is never made silently — a move that quietly loses the last four minutes of a shop's orders is discovered
            in a chargeback (docs/88 §4). `from_backup` (D32458) is for a server that is LOST: nothing is read from the
            source; the site is rebuilt on the target from its newest stored backup whose whole chain is intact, so
            everything written since that backup is lost (its age is audited as the RPO). Allowed only with reason
            `incident` or `decommission`, refused (422, naming them) when any selected site has no stored backup, and the
            only mode for which a non-customer move may pin `target_worker_id` (the replacement box). See docs/958.
        target_worker_id (None | Unset | UUID): ⛔ Only legal for `customer_request`.
    """

    reason: MigrationReason | Unset = UNSET
    mode: MigrationMode | Unset = UNSET
    target_worker_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        target_worker_id: None | str | Unset
        if isinstance(self.target_worker_id, Unset):
            target_worker_id = UNSET
        elif isinstance(self.target_worker_id, UUID):
            target_worker_id = str(self.target_worker_id)
        else:
            target_worker_id = self.target_worker_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if reason is not UNSET:
            field_dict["reason"] = reason
        if mode is not UNSET:
            field_dict["mode"] = mode
        if target_worker_id is not UNSET:
            field_dict["target_worker_id"] = target_worker_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _reason = d.pop("reason", UNSET)
        reason: MigrationReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = MigrationReason(_reason)

        _mode = d.pop("mode", UNSET)
        mode: MigrationMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = MigrationMode(_mode)

        def _parse_target_worker_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_worker_id_type_1 = UUID(data)

                return target_worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        target_worker_id = _parse_target_worker_id(d.pop("target_worker_id", UNSET))

        site_migration_request = cls(
            reason=reason,
            mode=mode,
            target_worker_id=target_worker_id,
        )

        site_migration_request.additional_properties = d
        return site_migration_request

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
