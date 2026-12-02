from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.waap_domain_mode import WaapDomainMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="WaapDomain")


@_attrs_define
class WaapDomain:
    """
    Attributes:
        id (str):
        domain (str):
        mode (WaapDomainMode): ⛔⛔ `monitor` logs every match and **delivers the traffic anyway**. It produces analytics
            and blocks nothing, and on a dashboard it is indistinguishable from `block` unless this field is shown. `locked`
            is assigned by the provider (usually for billing) and cannot be requested or cleared by the customer.
        created_at (datetime.datetime | None | Unset):
        total_requests (int | None | Unset): ⛔ `null` when the provider does not report it — never `0`.
        blocked_requests (int | None | Unset): ⛔ `null` when unknown. "Nothing was blocked" and "we cannot see what was
            blocked" are opposite answers and must not render alike.
    """

    id: str
    domain: str
    mode: WaapDomainMode
    created_at: datetime.datetime | None | Unset = UNSET
    total_requests: int | None | Unset = UNSET
    blocked_requests: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        domain = self.domain

        mode = self.mode.value

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        total_requests: int | None | Unset
        if isinstance(self.total_requests, Unset):
            total_requests = UNSET
        else:
            total_requests = self.total_requests

        blocked_requests: int | None | Unset
        if isinstance(self.blocked_requests, Unset):
            blocked_requests = UNSET
        else:
            blocked_requests = self.blocked_requests

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "mode": mode,
            }
        )
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if total_requests is not UNSET:
            field_dict["total_requests"] = total_requests
        if blocked_requests is not UNSET:
            field_dict["blocked_requests"] = blocked_requests

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        domain = d.pop("domain")

        mode = WaapDomainMode(d.pop("mode"))

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_total_requests(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total_requests = _parse_total_requests(d.pop("total_requests", UNSET))

        def _parse_blocked_requests(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        blocked_requests = _parse_blocked_requests(d.pop("blocked_requests", UNSET))

        waap_domain = cls(
            id=id,
            domain=domain,
            mode=mode,
            created_at=created_at,
            total_requests=total_requests,
            blocked_requests=blocked_requests,
        )

        waap_domain.additional_properties = d
        return waap_domain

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
