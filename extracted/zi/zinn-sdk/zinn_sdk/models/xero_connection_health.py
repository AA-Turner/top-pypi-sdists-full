from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.xero_connection_health_status import XeroConnectionHealthStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.xero_sync_run import XeroSyncRun


T = TypeVar("T", bound="XeroConnectionHealth")


@_attrs_define
class XeroConnectionHealth:
    """docs/311 §4 — the live OAuth link to Zinn Digital®'s own Xero organisation, plus the last sync attempt. ⛔ Distinct
    from `XeroSettings`, which configures the CSV files.

        Attributes:
            status (XeroConnectionHealthStatus): ⛔ `expired` is a **separate state** from an ordinary failure because the
                remedies are opposite: a retry fixes a 5xx and cannot fix a lapsed consent. A connection that retries a dead
                token for ever looks alive on every screen.
            sync_enabled (bool): The operator's master switch for the scheduled sync. ⛔ Off does **not** disable the CSV
                export — different consumers.
            floor_date (datetime.date): Nothing before this date is ever posted. Enforced inside the builder, not in the UI,
                so every caller is bound by it.
            reference_prefix (str): The prefix on every document this integration creates (`ZD-`). Nothing without it is
                ever read or mutated — Zinn Hub® syncs into the same organisation under `ZH-`.
            tenant_name (str | Unset): The Xero organisation this platform posts into.
            tenant_id (str | Unset):
            granted_scope (str | Unset): The scope Xero actually granted, recorded from the token response rather than from
                what was requested — Xero silently drops a scope it will not grant, so asserting on the request is asserting on
                our own intention.
            connected_at (datetime.datetime | None | Unset):
            connected_by (str | Unset):
            last_refresh_at (datetime.datetime | None | Unset): When the token last rotated. ⛔ The number that matters:
                Xero's refresh token dies after 60 days of inactivity.
            last_error (str | Unset):
            requested_scopes (str | Unset):
            last_run (None | Unset | XeroSyncRun):
    """

    status: XeroConnectionHealthStatus
    sync_enabled: bool
    floor_date: datetime.date
    reference_prefix: str
    tenant_name: str | Unset = UNSET
    tenant_id: str | Unset = UNSET
    granted_scope: str | Unset = UNSET
    connected_at: datetime.datetime | None | Unset = UNSET
    connected_by: str | Unset = UNSET
    last_refresh_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    requested_scopes: str | Unset = UNSET
    last_run: None | Unset | XeroSyncRun = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.xero_sync_run import XeroSyncRun  # noqa: PLC0415

        status = self.status.value

        sync_enabled = self.sync_enabled

        floor_date = self.floor_date.isoformat()

        reference_prefix = self.reference_prefix

        tenant_name = self.tenant_name

        tenant_id = self.tenant_id

        granted_scope = self.granted_scope

        connected_at: None | str | Unset
        if isinstance(self.connected_at, Unset):
            connected_at = UNSET
        elif isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        connected_by = self.connected_by

        last_refresh_at: None | str | Unset
        if isinstance(self.last_refresh_at, Unset):
            last_refresh_at = UNSET
        elif isinstance(self.last_refresh_at, datetime.datetime):
            last_refresh_at = self.last_refresh_at.isoformat()
        else:
            last_refresh_at = self.last_refresh_at

        last_error = self.last_error

        requested_scopes = self.requested_scopes

        last_run: dict[str, Any] | None | Unset
        if isinstance(self.last_run, Unset):
            last_run = UNSET
        elif isinstance(self.last_run, XeroSyncRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "sync_enabled": sync_enabled,
                "floor_date": floor_date,
                "reference_prefix": reference_prefix,
            }
        )
        if tenant_name is not UNSET:
            field_dict["tenant_name"] = tenant_name
        if tenant_id is not UNSET:
            field_dict["tenant_id"] = tenant_id
        if granted_scope is not UNSET:
            field_dict["granted_scope"] = granted_scope
        if connected_at is not UNSET:
            field_dict["connected_at"] = connected_at
        if connected_by is not UNSET:
            field_dict["connected_by"] = connected_by
        if last_refresh_at is not UNSET:
            field_dict["last_refresh_at"] = last_refresh_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if requested_scopes is not UNSET:
            field_dict["requested_scopes"] = requested_scopes
        if last_run is not UNSET:
            field_dict["last_run"] = last_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_sync_run import XeroSyncRun  # noqa: PLC0415

        d = dict(src_dict)
        status = XeroConnectionHealthStatus(d.pop("status"))

        sync_enabled = d.pop("sync_enabled")

        floor_date = datetime.date.fromisoformat(d.pop("floor_date"))

        reference_prefix = d.pop("reference_prefix")

        tenant_name = d.pop("tenant_name", UNSET)

        tenant_id = d.pop("tenant_id", UNSET)

        granted_scope = d.pop("granted_scope", UNSET)

        def _parse_connected_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connected_at_type_0 = datetime.datetime.fromisoformat(data)

                return connected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        connected_at = _parse_connected_at(d.pop("connected_at", UNSET))

        connected_by = d.pop("connected_by", UNSET)

        def _parse_last_refresh_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_refresh_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_refresh_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_refresh_at = _parse_last_refresh_at(d.pop("last_refresh_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        requested_scopes = d.pop("requested_scopes", UNSET)

        def _parse_last_run(data: object) -> None | Unset | XeroSyncRun:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_1 = XeroSyncRun.from_dict(data)

                return last_run_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | XeroSyncRun, data)

        last_run = _parse_last_run(d.pop("last_run", UNSET))

        xero_connection_health = cls(
            status=status,
            sync_enabled=sync_enabled,
            floor_date=floor_date,
            reference_prefix=reference_prefix,
            tenant_name=tenant_name,
            tenant_id=tenant_id,
            granted_scope=granted_scope,
            connected_at=connected_at,
            connected_by=connected_by,
            last_refresh_at=last_refresh_at,
            last_error=last_error,
            requested_scopes=requested_scopes,
            last_run=last_run,
        )

        xero_connection_health.additional_properties = d
        return xero_connection_health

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
