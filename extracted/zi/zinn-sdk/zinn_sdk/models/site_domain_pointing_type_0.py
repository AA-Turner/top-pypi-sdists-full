from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_domain_pointing_type_0_state import SiteDomainPointingType0State

T = TypeVar("T", bound="SiteDomainPointingType0")


@_attrs_define
class SiteDomainPointingType0:
    """**Whether this site's domain actually reaches us** (`docs/823`) — the compact form, for the row. `null` means we
    have never measured it, which a client renders as no badge rather than a healthy one: a tick we have not earned is
    the defect this field exists to remove.

    The full answer, with the exact records or nameservers to set and what we observed, is `GET
    /v1/sites/{siteId}/domain-pointing`. It is not inlined here because a 50-row page must not carry a nameserver list.

    ⛔ Distinct from the domain's lifecycle `status`. `connected` means the customer brought their own domain; it has
    never meant a visitor arrives.

        Attributes:
            state (SiteDomainPointingType0State):
            measured_at (datetime.datetime | None): When the VERDICT was reached, not when we last looked.
    """

    state: SiteDomainPointingType0State
    measured_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "measured_at": measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = SiteDomainPointingType0State(d.pop("state"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        site_domain_pointing_type_0 = cls(
            state=state,
            measured_at=measured_at,
        )

        site_domain_pointing_type_0.additional_properties = d
        return site_domain_pointing_type_0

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
