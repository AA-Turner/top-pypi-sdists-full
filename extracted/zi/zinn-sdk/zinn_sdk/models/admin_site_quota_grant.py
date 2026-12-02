from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_site_quota_grant_kind import AdminSiteQuotaGrantKind
from ..models.admin_site_quota_grant_resource import AdminSiteQuotaGrantResource
from ..models.admin_site_quota_grant_status import AdminSiteQuotaGrantStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSiteQuotaGrant")


@_attrs_define
class AdminSiteQuotaGrant:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (AdminSiteQuotaGrantResource):
        amount (float): How much EXTRA, in the resource's sold unit. Additive on top of the site's base.
        unit (str):
        kind (AdminSiteQuotaGrantKind):
        status (AdminSiteQuotaGrantStatus):
        expires_at (datetime.datetime | None): ⛔ `null` means **no expiry** — the open-ended grant, and what every
            purchased upgrade is. It does not mean "unset". On expiry the grant reverts **even if the site is still over the
            limit**.
        reason (str):
        reverted_at (datetime.datetime | None | Unset): When the sweep actually put the box back. The gap between this
            and `expires_at` is how long a box was unreachable — the only evidence the reconciler is running.
        granted_by (str | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    resource: AdminSiteQuotaGrantResource
    amount: float
    unit: str
    kind: AdminSiteQuotaGrantKind
    status: AdminSiteQuotaGrantStatus
    expires_at: datetime.datetime | None
    reason: str
    reverted_at: datetime.datetime | None | Unset = UNSET
    granted_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        resource = self.resource.value

        amount = self.amount

        unit = self.unit

        kind = self.kind.value

        status = self.status.value

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        reason = self.reason

        reverted_at: None | str | Unset
        if isinstance(self.reverted_at, Unset):
            reverted_at = UNSET
        elif isinstance(self.reverted_at, datetime.datetime):
            reverted_at = self.reverted_at.isoformat()
        else:
            reverted_at = self.reverted_at

        granted_by = self.granted_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "resource": resource,
                "amount": amount,
                "unit": unit,
                "kind": kind,
                "status": status,
                "expires_at": expires_at,
                "reason": reason,
            }
        )
        if reverted_at is not UNSET:
            field_dict["reverted_at"] = reverted_at
        if granted_by is not UNSET:
            field_dict["granted_by"] = granted_by
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        resource = AdminSiteQuotaGrantResource(d.pop("resource"))

        amount = d.pop("amount")

        unit = d.pop("unit")

        kind = AdminSiteQuotaGrantKind(d.pop("kind"))

        status = AdminSiteQuotaGrantStatus(d.pop("status"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        reason = d.pop("reason")

        def _parse_reverted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reverted_at_type_0 = datetime.datetime.fromisoformat(data)

                return reverted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reverted_at = _parse_reverted_at(d.pop("reverted_at", UNSET))

        granted_by = d.pop("granted_by", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        admin_site_quota_grant = cls(
            id=id,
            resource=resource,
            amount=amount,
            unit=unit,
            kind=kind,
            status=status,
            expires_at=expires_at,
            reason=reason,
            reverted_at=reverted_at,
            granted_by=granted_by,
            created_at=created_at,
        )

        admin_site_quota_grant.additional_properties = d
        return admin_site_quota_grant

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
