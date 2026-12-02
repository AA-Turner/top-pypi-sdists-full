from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_xero_connection_status import AdminXeroConnectionStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminXeroConnection")


@_attrs_define
class AdminXeroConnection:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (AdminXeroConnectionStatus):
        occupies_slot (bool): Whether this row is costing us one of the application's slots. ⛔ True for
            `needs_reconnect` as well as `connected`.
        tenant_name (str | Unset): The Xero organization's own name — what identifies the row to a human.
        include_subclient_invoices (bool | Unset):
        connected_at (datetime.datetime | None | Unset):
        last_sync_at (datetime.datetime | None | Unset):
        broken_since (datetime.datetime | None | Unset):
        synced_invoices (int | Unset): How much this connection is actually being used — a slot spent on a connection
            that has never synced anything is a different decision from a busy one.
        pending_invoices (int | Unset):
        failed_invoices (int | Unset):
    """

    id: UUID
    org_id: UUID
    status: AdminXeroConnectionStatus
    occupies_slot: bool
    tenant_name: str | Unset = UNSET
    include_subclient_invoices: bool | Unset = UNSET
    connected_at: datetime.datetime | None | Unset = UNSET
    last_sync_at: datetime.datetime | None | Unset = UNSET
    broken_since: datetime.datetime | None | Unset = UNSET
    synced_invoices: int | Unset = UNSET
    pending_invoices: int | Unset = UNSET
    failed_invoices: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        status = self.status.value

        occupies_slot = self.occupies_slot

        tenant_name = self.tenant_name

        include_subclient_invoices = self.include_subclient_invoices

        connected_at: None | str | Unset
        if isinstance(self.connected_at, Unset):
            connected_at = UNSET
        elif isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        last_sync_at: None | str | Unset
        if isinstance(self.last_sync_at, Unset):
            last_sync_at = UNSET
        elif isinstance(self.last_sync_at, datetime.datetime):
            last_sync_at = self.last_sync_at.isoformat()
        else:
            last_sync_at = self.last_sync_at

        broken_since: None | str | Unset
        if isinstance(self.broken_since, Unset):
            broken_since = UNSET
        elif isinstance(self.broken_since, datetime.datetime):
            broken_since = self.broken_since.isoformat()
        else:
            broken_since = self.broken_since

        synced_invoices = self.synced_invoices

        pending_invoices = self.pending_invoices

        failed_invoices = self.failed_invoices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "orgId": org_id,
                "status": status,
                "occupiesSlot": occupies_slot,
            }
        )
        if tenant_name is not UNSET:
            field_dict["tenantName"] = tenant_name
        if include_subclient_invoices is not UNSET:
            field_dict["includeSubclientInvoices"] = include_subclient_invoices
        if connected_at is not UNSET:
            field_dict["connectedAt"] = connected_at
        if last_sync_at is not UNSET:
            field_dict["lastSyncAt"] = last_sync_at
        if broken_since is not UNSET:
            field_dict["brokenSince"] = broken_since
        if synced_invoices is not UNSET:
            field_dict["syncedInvoices"] = synced_invoices
        if pending_invoices is not UNSET:
            field_dict["pendingInvoices"] = pending_invoices
        if failed_invoices is not UNSET:
            field_dict["failedInvoices"] = failed_invoices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("orgId"))

        status = AdminXeroConnectionStatus(d.pop("status"))

        occupies_slot = d.pop("occupiesSlot")

        tenant_name = d.pop("tenantName", UNSET)

        include_subclient_invoices = d.pop("includeSubclientInvoices", UNSET)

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

        connected_at = _parse_connected_at(d.pop("connectedAt", UNSET))

        def _parse_last_sync_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sync_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_sync_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_sync_at = _parse_last_sync_at(d.pop("lastSyncAt", UNSET))

        def _parse_broken_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                broken_since_type_0 = datetime.datetime.fromisoformat(data)

                return broken_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        broken_since = _parse_broken_since(d.pop("brokenSince", UNSET))

        synced_invoices = d.pop("syncedInvoices", UNSET)

        pending_invoices = d.pop("pendingInvoices", UNSET)

        failed_invoices = d.pop("failedInvoices", UNSET)

        admin_xero_connection = cls(
            id=id,
            org_id=org_id,
            status=status,
            occupies_slot=occupies_slot,
            tenant_name=tenant_name,
            include_subclient_invoices=include_subclient_invoices,
            connected_at=connected_at,
            last_sync_at=last_sync_at,
            broken_since=broken_since,
            synced_invoices=synced_invoices,
            pending_invoices=pending_invoices,
            failed_invoices=failed_invoices,
        )

        admin_xero_connection.additional_properties = d
        return admin_xero_connection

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
