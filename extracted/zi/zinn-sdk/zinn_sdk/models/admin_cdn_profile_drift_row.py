from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_cdn_profile_drift_row_outcome import AdminCdnProfileDriftRowOutcome

T = TypeVar("T", bound="AdminCdnProfileDriftRow")


@_attrs_define
class AdminCdnProfileDriftRow:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):
        tier (str): The site's CDN tier (`free`, `premium`, `byo` and so on).
        managed (bool): Whether the customer opted in to automatic re-apply.
        checked_at (datetime.datetime | None): The last check; `null` = never checked.
        outcome (AdminCdnProfileDriftRowOutcome):
        drift (list[str]): The keys that differed.
    """

    site_id: UUID
    org_id: UUID
    domain: str
    tier: str
    managed: bool
    checked_at: datetime.datetime | None
    outcome: AdminCdnProfileDriftRowOutcome
    drift: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        org_id = str(self.org_id)

        domain = self.domain

        tier = self.tier

        managed = self.managed

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        outcome = self.outcome.value

        drift = self.drift

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "org_id": org_id,
                "domain": domain,
                "tier": tier,
                "managed": managed,
                "checked_at": checked_at,
                "outcome": outcome,
                "drift": drift,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        domain = d.pop("domain")

        tier = d.pop("tier")

        managed = d.pop("managed")

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        outcome = AdminCdnProfileDriftRowOutcome(d.pop("outcome"))

        drift = cast(list[str], d.pop("drift"))

        admin_cdn_profile_drift_row = cls(
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            tier=tier,
            managed=managed,
            checked_at=checked_at,
            outcome=outcome,
            drift=drift,
        )

        admin_cdn_profile_drift_row.additional_properties = d
        return admin_cdn_profile_drift_row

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
