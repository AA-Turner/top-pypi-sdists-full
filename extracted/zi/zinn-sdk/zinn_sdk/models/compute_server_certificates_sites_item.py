from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_certificates_sites_item_state import ComputeServerCertificatesSitesItemState

T = TypeVar("T", bound="ComputeServerCertificatesSitesItem")


@_attrs_define
class ComputeServerCertificatesSitesItem:
    """
    Attributes:
        site_id (UUID):
        domain (str):
        state (ComputeServerCertificatesSitesItemState):
        source (str): `acme`, `cloudflare_origin_ca`, `uploaded`, or empty when none.
        environment (str):
        shared (bool): A shared platform certificate (wildcard) covers the site.
        serving (bool):
        not_after (datetime.datetime | None):
        days_left (int | None):
        expiring_soon (bool):
        failure_reason (str):
    """

    site_id: UUID
    domain: str
    state: ComputeServerCertificatesSitesItemState
    source: str
    environment: str
    shared: bool
    serving: bool
    not_after: datetime.datetime | None
    days_left: int | None
    expiring_soon: bool
    failure_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        state = self.state.value

        source = self.source

        environment = self.environment

        shared = self.shared

        serving = self.serving

        not_after: None | str
        if isinstance(self.not_after, datetime.datetime):
            not_after = self.not_after.isoformat()
        else:
            not_after = self.not_after

        days_left: int | None
        days_left = self.days_left

        expiring_soon = self.expiring_soon

        failure_reason = self.failure_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "domain": domain,
                "state": state,
                "source": source,
                "environment": environment,
                "shared": shared,
                "serving": serving,
                "not_after": not_after,
                "days_left": days_left,
                "expiring_soon": expiring_soon,
                "failure_reason": failure_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        state = ComputeServerCertificatesSitesItemState(d.pop("state"))

        source = d.pop("source")

        environment = d.pop("environment")

        shared = d.pop("shared")

        serving = d.pop("serving")

        def _parse_not_after(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_after_type_0 = datetime.datetime.fromisoformat(data)

                return not_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        not_after = _parse_not_after(d.pop("not_after"))

        def _parse_days_left(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        days_left = _parse_days_left(d.pop("days_left"))

        expiring_soon = d.pop("expiring_soon")

        failure_reason = d.pop("failure_reason")

        compute_server_certificates_sites_item = cls(
            site_id=site_id,
            domain=domain,
            state=state,
            source=source,
            environment=environment,
            shared=shared,
            serving=serving,
            not_after=not_after,
            days_left=days_left,
            expiring_soon=expiring_soon,
            failure_reason=failure_reason,
        )

        compute_server_certificates_sites_item.additional_properties = d
        return compute_server_certificates_sites_item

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
