from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.patch_status_severity import PatchStatusSeverity

if TYPE_CHECKING:
    from ..models.patch_status_component import PatchStatusComponent
    from ..models.patch_status_host import PatchStatusHost
    from ..models.patch_status_renovate import PatchStatusRenovate


T = TypeVar("T", bound="PatchStatus")


@_attrs_define
class PatchStatus:
    """The newest estate patch status reading (docs/1036).

    Attributes:
        reported_at (datetime.datetime | None): Null until the first report has arrived.
        stale (bool): True when the newest report is older than 36 h, or there is none.
        severity (PatchStatusSeverity):
        summary (str): One sentence — the owner's morning-summary line. Never empty.
        hosts (list[PatchStatusHost]):
        stack (list[PatchStatusComponent]):
        renovate (None | PatchStatusRenovate):
    """

    reported_at: datetime.datetime | None
    stale: bool
    severity: PatchStatusSeverity
    summary: str
    hosts: list[PatchStatusHost]
    stack: list[PatchStatusComponent]
    renovate: None | PatchStatusRenovate
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.patch_status_renovate import PatchStatusRenovate  # noqa: PLC0415

        reported_at: None | str
        if isinstance(self.reported_at, datetime.datetime):
            reported_at = self.reported_at.isoformat()
        else:
            reported_at = self.reported_at

        stale = self.stale

        severity = self.severity.value

        summary = self.summary

        hosts = []
        for hosts_item_data in self.hosts:
            hosts_item = hosts_item_data.to_dict()
            hosts.append(hosts_item)

        stack = []
        for stack_item_data in self.stack:
            stack_item = stack_item_data.to_dict()
            stack.append(stack_item)

        renovate: dict[str, Any] | None
        if isinstance(self.renovate, PatchStatusRenovate):
            renovate = self.renovate.to_dict()
        else:
            renovate = self.renovate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reported_at": reported_at,
                "stale": stale,
                "severity": severity,
                "summary": summary,
                "hosts": hosts,
                "stack": stack,
                "renovate": renovate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.patch_status_component import PatchStatusComponent  # noqa: PLC0415
        from ..models.patch_status_host import PatchStatusHost  # noqa: PLC0415
        from ..models.patch_status_renovate import PatchStatusRenovate  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_reported_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reported_at_type_0 = datetime.datetime.fromisoformat(data)

                return reported_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reported_at = _parse_reported_at(d.pop("reported_at"))

        stale = d.pop("stale")

        severity = PatchStatusSeverity(d.pop("severity"))

        summary = d.pop("summary")

        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = PatchStatusHost.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        stack = []
        _stack = d.pop("stack")
        for stack_item_data in _stack:
            stack_item = PatchStatusComponent.from_dict(stack_item_data)

            stack.append(stack_item)

        def _parse_renovate(data: object) -> None | PatchStatusRenovate:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renovate_type_1 = PatchStatusRenovate.from_dict(data)

                return renovate_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PatchStatusRenovate, data)

        renovate = _parse_renovate(d.pop("renovate"))

        patch_status = cls(
            reported_at=reported_at,
            stale=stale,
            severity=severity,
            summary=summary,
            hosts=hosts,
            stack=stack,
            renovate=renovate,
        )

        patch_status.additional_properties = d
        return patch_status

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
