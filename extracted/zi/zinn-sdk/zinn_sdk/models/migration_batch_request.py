from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_mode import MigrationMode
from ..models.migration_reason import MigrationReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="MigrationBatchRequest")


@_attrs_define
class MigrationBatchRequest:
    """Exactly **one** selector must be given: all sites on a server, all sites for a customer, or an explicit list.

    Attributes:
        name (str):
        reason (MigrationReason): Why a site is being moved. Five real triggers and they are not one problem (docs/88
            §1). Only `customer_request` lets an operator name the destination; the other four are the *product* and resolve
            through the pool predicate, because a hand-picked target is how a Footprint-Free site quietly lands on a
            mainstream box. `capacity` (more storage than the box holds) is pinned by the platform. `own_vps` and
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
        source_worker_id (None | Unset | UUID):
        org_id (None | Unset | UUID):
        site_ids (list[UUID] | Unset):
        product_line (str | Unset): Narrows the chosen selector to one product line — "the Footprint-Free sites on this
            server", "this customer's mainstream sites". ⛔ A **filter**, not a fourth selector: "every PBN site we host"
            names no boundary, and a whole-estate move behind one dropdown is not an operation to start by accident.
            Spellings are folded through the same alias map placement uses, so `pbn`, `footprint-free` and `footprint_free`
            all select the same sites. A line that matches nothing in the selection is a `422` naming the line, not an empty
            batch.
        target_worker_id (None | Unset | UUID): ⛔ Only legal for `customer_request`. Refused, never silently ignored —
            quietly substituting a different destination from the one an operator typed is worse than saying no.
        concurrency (int | Unset):
        source_hold_hours (int | Unset):
        start (bool | Unset): `false` creates the batch in `draft` and starts nothing — the dry run's companion, so an
            operator can create, review, then start. Defaults to `true`.
    """

    name: str
    reason: MigrationReason
    mode: MigrationMode | Unset = UNSET
    source_worker_id: None | Unset | UUID = UNSET
    org_id: None | Unset | UUID = UNSET
    site_ids: list[UUID] | Unset = UNSET
    product_line: str | Unset = UNSET
    target_worker_id: None | Unset | UUID = UNSET
    concurrency: int | Unset = UNSET
    source_hold_hours: int | Unset = UNSET
    start: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        reason = self.reason.value

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        source_worker_id: None | str | Unset
        if isinstance(self.source_worker_id, Unset):
            source_worker_id = UNSET
        elif isinstance(self.source_worker_id, UUID):
            source_worker_id = str(self.source_worker_id)
        else:
            source_worker_id = self.source_worker_id

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        product_line = self.product_line

        target_worker_id: None | str | Unset
        if isinstance(self.target_worker_id, Unset):
            target_worker_id = UNSET
        elif isinstance(self.target_worker_id, UUID):
            target_worker_id = str(self.target_worker_id)
        else:
            target_worker_id = self.target_worker_id

        concurrency = self.concurrency

        source_hold_hours = self.source_hold_hours

        start = self.start

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "reason": reason,
            }
        )
        if mode is not UNSET:
            field_dict["mode"] = mode
        if source_worker_id is not UNSET:
            field_dict["source_worker_id"] = source_worker_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if target_worker_id is not UNSET:
            field_dict["target_worker_id"] = target_worker_id
        if concurrency is not UNSET:
            field_dict["concurrency"] = concurrency
        if source_hold_hours is not UNSET:
            field_dict["source_hold_hours"] = source_hold_hours
        if start is not UNSET:
            field_dict["start"] = start

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        reason = MigrationReason(d.pop("reason"))

        _mode = d.pop("mode", UNSET)
        mode: MigrationMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = MigrationMode(_mode)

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

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_1 = UUID(data)

                return org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        product_line = d.pop("product_line", UNSET)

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

        concurrency = d.pop("concurrency", UNSET)

        source_hold_hours = d.pop("source_hold_hours", UNSET)

        start = d.pop("start", UNSET)

        migration_batch_request = cls(
            name=name,
            reason=reason,
            mode=mode,
            source_worker_id=source_worker_id,
            org_id=org_id,
            site_ids=site_ids,
            product_line=product_line,
            target_worker_id=target_worker_id,
            concurrency=concurrency,
            source_hold_hours=source_hold_hours,
            start=start,
        )

        migration_batch_request.additional_properties = d
        return migration_batch_request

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
