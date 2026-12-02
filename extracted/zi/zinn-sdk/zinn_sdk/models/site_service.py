from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_service_key import SiteServiceKey
from ..models.site_service_refusal import SiteServiceRefusal
from ..models.site_service_scope import SiteServiceScope
from ..models.site_service_state import SiteServiceState

T = TypeVar("T", bound="SiteService")


@_attrs_define
class SiteService:
    """One service serving one site, as the machine reported it at the moment of the read.

    Attributes:
        key (SiteServiceKey): The service **family**, not a unit. "PHP" is one lsphp pool on our CloudLinux fleet and
            one of two containers on the legacy Docker fleet; resolving which one actually serves this site is the driver's
            job, not the caller's.
        unit (str): The unit as the machine names it — `lsphp (zc574e…)`, `bundle7.apache`, `mariadb`. **Never
            localised**: it is an identifier on a box, and "PHP is crashed" and "which PHP" are different amounts of help at
            3am.
        state (SiteServiceState): `crashed` is the only state a restart is for. `unknown` means we could not establish
            an answer and **must not be rendered as healthy** — an unreachable box and a dead service are the same shape on
            a screen and opposite facts. `stopped` means somebody turned it off deliberately, and auto-restart leaves it
            alone.
        scope (SiteServiceScope): Who else a restart of this affects. `host` means every site on the machine, including
            other customers'.
        refusal (SiteServiceRefusal): Why this cannot be restarted, or `null` when it can. `unreachable` is the only one
            worth retrying; the others are properties of the backend or of the stack.
        detail (str): Evidence for staff — `3 worker(s)`, `exited 137`, `idle — workers are spawned on demand`. Not a
            sentence to render as customer copy, and it may name the vendor: this is a staff surface.
    """

    key: SiteServiceKey
    unit: str
    state: SiteServiceState
    scope: SiteServiceScope
    refusal: SiteServiceRefusal
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        unit = self.unit

        state = self.state.value

        scope = self.scope.value

        refusal = self.refusal.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "unit": unit,
                "state": state,
                "scope": scope,
                "refusal": refusal,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteServiceKey(d.pop("key"))

        unit = d.pop("unit")

        state = SiteServiceState(d.pop("state"))

        scope = SiteServiceScope(d.pop("scope"))

        refusal = SiteServiceRefusal(d.pop("refusal"))

        detail = d.pop("detail")

        site_service = cls(
            key=key,
            unit=unit,
            state=state,
            scope=scope,
            refusal=refusal,
            detail=detail,
        )

        site_service.additional_properties = d
        return site_service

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
