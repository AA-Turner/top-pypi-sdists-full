from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_site_quota_grant_request_resource import AdminSiteQuotaGrantRequestResource
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSiteQuotaGrantRequest")


@_attrs_define
class AdminSiteQuotaGrantRequest:
    """
    Attributes:
        resource (AdminSiteQuotaGrantRequestResource):
        amount (float): How much extra to give, in the resource's sold unit.
        reason (str): Required and non-blank. A capacity gesture with no reason is unexplainable later.
        expires_at (datetime.datetime | None | Unset): When it reverts. Omit or `null` for an open-ended grant. Must be
            in the future and no more than 365 days away — the bound exists to catch a typo, not to limit the gesture.
    """

    resource: AdminSiteQuotaGrantRequestResource
    amount: float
    reason: str
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource.value

        amount = self.amount

        reason = self.reason

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "amount": amount,
                "reason": reason,
            }
        )
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = AdminSiteQuotaGrantRequestResource(d.pop("resource"))

        amount = d.pop("amount")

        reason = d.pop("reason")

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        admin_site_quota_grant_request = cls(
            resource=resource,
            amount=amount,
            reason=reason,
            expires_at=expires_at,
        )

        admin_site_quota_grant_request.additional_properties = d
        return admin_site_quota_grant_request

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
