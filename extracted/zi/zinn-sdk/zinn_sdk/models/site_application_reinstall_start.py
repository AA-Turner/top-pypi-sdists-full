from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_application_reinstall_mode import SiteApplicationReinstallMode

T = TypeVar("T", bound="SiteApplicationReinstallStart")


@_attrs_define
class SiteApplicationReinstallStart:
    """
    Attributes:
        workflow_id (str):
        mode (SiteApplicationReinstallMode): `keep_database` — fresh files reconnected to the existing tables; `fresh` —
            files, data directory and tables cleared and the application installed from nothing. Both back the database and
            files up first.
        started (bool): `true` once the request is queued. A consumer starts the workflow; a run already going absorbs
            the request (one workflow id per site).
    """

    workflow_id: str
    mode: SiteApplicationReinstallMode
    started: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        workflow_id = self.workflow_id

        mode = self.mode.value

        started = self.started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workflow_id": workflow_id,
                "mode": mode,
                "started": started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        workflow_id = d.pop("workflow_id")

        mode = SiteApplicationReinstallMode(d.pop("mode"))

        started = d.pop("started")

        site_application_reinstall_start = cls(
            workflow_id=workflow_id,
            mode=mode,
            started=started,
        )

        site_application_reinstall_start.additional_properties = d
        return site_application_reinstall_start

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
