from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.xero_connection_status import XeroConnectionStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.xero_sync_counts import XeroSyncCounts


T = TypeVar("T", bound="XeroConnection")


@_attrs_define
class XeroConnection:
    """An organization's link to its own Xero. ⛔ `needs_reconnect` is a distinct state from `not_connected` on purpose —
    see `getMyXeroConnection`.

        Attributes:
            status (XeroConnectionStatus): `connected` is healthy. `needs_reconnect` means the link died (Xero expires a
                refresh token after 60 days of inactivity, and access can be revoked in Xero) — invoices raised meanwhile are
                QUEUED and sent on reconnect, not lost.
            counts (XeroSyncCounts): How this organization's invoices stand with Xero.
            id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            tenant_name (str | Unset): The Xero organization's own name. ⭐ The single most useful field on the screen:
                connecting the wrong company is the mistake that hurts, and the name is what lets a customer see it at a glance.
            include_subclient_invoices (bool | Unset): Reseller option — also push the invoices this organization raised to
                its OWN clients. Never includes invoices Zinn® raised directly to those clients.
            entitled (bool | Unset): Whether the plan includes accounting sync (or it has been bought as an add-on).
                Reported even when false so the screen can explain rather than show nothing.
            connected_at (datetime.datetime | None | Unset):
            last_sync_at (datetime.datetime | None | Unset): When a push last SUCCEEDED. Null means never — not "broken".
            broken_since (datetime.datetime | None | Unset): When it first stopped working, so "down for three weeks" is
                answerable.
            last_error (str | Unset): A reason written for the customer. Never the vendor's error verbatim.
    """

    status: XeroConnectionStatus
    counts: XeroSyncCounts
    id: UUID | Unset = UNSET
    tenant_name: str | Unset = UNSET
    include_subclient_invoices: bool | Unset = UNSET
    entitled: bool | Unset = UNSET
    connected_at: datetime.datetime | None | Unset = UNSET
    last_sync_at: datetime.datetime | None | Unset = UNSET
    broken_since: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        counts = self.counts.to_dict()

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        tenant_name = self.tenant_name

        include_subclient_invoices = self.include_subclient_invoices

        entitled = self.entitled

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

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "counts": counts,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if tenant_name is not UNSET:
            field_dict["tenantName"] = tenant_name
        if include_subclient_invoices is not UNSET:
            field_dict["includeSubclientInvoices"] = include_subclient_invoices
        if entitled is not UNSET:
            field_dict["entitled"] = entitled
        if connected_at is not UNSET:
            field_dict["connectedAt"] = connected_at
        if last_sync_at is not UNSET:
            field_dict["lastSyncAt"] = last_sync_at
        if broken_since is not UNSET:
            field_dict["brokenSince"] = broken_since
        if last_error is not UNSET:
            field_dict["lastError"] = last_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_sync_counts import XeroSyncCounts  # noqa: PLC0415

        d = dict(src_dict)
        status = XeroConnectionStatus(d.pop("status"))

        counts = XeroSyncCounts.from_dict(d.pop("counts"))

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        tenant_name = d.pop("tenantName", UNSET)

        include_subclient_invoices = d.pop("includeSubclientInvoices", UNSET)

        entitled = d.pop("entitled", UNSET)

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

        last_error = d.pop("lastError", UNSET)

        xero_connection = cls(
            status=status,
            counts=counts,
            id=id,
            tenant_name=tenant_name,
            include_subclient_invoices=include_subclient_invoices,
            entitled=entitled,
            connected_at=connected_at,
            last_sync_at=last_sync_at,
            broken_since=broken_since,
            last_error=last_error,
        )

        xero_connection.additional_properties = d
        return xero_connection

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
