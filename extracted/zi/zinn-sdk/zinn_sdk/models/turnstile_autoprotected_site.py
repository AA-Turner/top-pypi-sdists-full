from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.turnstile_autoprotected_site_reason import TurnstileAutoprotectedSiteReason
from ..models.turnstile_autoprotected_site_status import TurnstileAutoprotectedSiteStatus

T = TypeVar("T", bound="TurnstileAutoprotectedSite")


@_attrs_define
class TurnstileAutoprotectedSite:
    """
    Attributes:
        site_id (UUID):
        org_id (UUID):
        domain (str):
        reason (TurnstileAutoprotectedSiteReason):
        at (datetime.datetime | None):
        status (TurnstileAutoprotectedSiteStatus):
    """

    site_id: UUID
    org_id: UUID
    domain: str
    reason: TurnstileAutoprotectedSiteReason
    at: datetime.datetime | None
    status: TurnstileAutoprotectedSiteStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        org_id = str(self.org_id)

        domain = self.domain

        reason = self.reason.value

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "siteId": site_id,
                "orgId": org_id,
                "domain": domain,
                "reason": reason,
                "at": at,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("siteId"))

        org_id = UUID(d.pop("orgId"))

        domain = d.pop("domain")

        reason = TurnstileAutoprotectedSiteReason(d.pop("reason"))

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))

        status = TurnstileAutoprotectedSiteStatus(d.pop("status"))

        turnstile_autoprotected_site = cls(
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            reason=reason,
            at=at,
            status=status,
        )

        turnstile_autoprotected_site.additional_properties = d
        return turnstile_autoprotected_site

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
