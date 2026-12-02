from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.patch_status_component_status import PatchStatusComponentStatus

T = TypeVar("T", bound="PatchStatusComponent")


@_attrs_define
class PatchStatusComponent:
    """
    Attributes:
        name (str):
        running (str):
        latest (str):
        latest_date (str):
        feed (str): Where `latest` was read
        status (PatchStatusComponentStatus): `gated` = a newer release exists but is younger than Renovate's 7-day age
            gate; `unknown` = one side could not be read.
    """

    name: str
    running: str
    latest: str
    latest_date: str
    feed: str
    status: PatchStatusComponentStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        running = self.running

        latest = self.latest

        latest_date = self.latest_date

        feed = self.feed

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "running": running,
                "latest": latest,
                "latest_date": latest_date,
                "feed": feed,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        running = d.pop("running")

        latest = d.pop("latest")

        latest_date = d.pop("latest_date")

        feed = d.pop("feed")

        status = PatchStatusComponentStatus(d.pop("status"))

        patch_status_component = cls(
            name=name,
            running=running,
            latest=latest,
            latest_date=latest_date,
            feed=feed,
            status=status,
        )

        patch_status_component.additional_properties = d
        return patch_status_component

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
