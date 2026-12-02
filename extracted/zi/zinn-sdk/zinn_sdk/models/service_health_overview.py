from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.auto_restart_policy import AutoRestartPolicy
    from ..models.crashed_site_service import CrashedSiteService
    from ..models.suppressed_site_service import SuppressedSiteService


T = TypeVar("T", bound="ServiceHealthOverview")


@_attrs_define
class ServiceHealthOverview:
    """The estate's service health, as the admin overview renders it.

    Attributes:
        crashed (list[CrashedSiteService]):
        suppressed (list[SuppressedSiteService]):
        scanned (int): How many sites were actually read. ⛔ Stated because `crashed: []` from a scan of **nothing** and
            `crashed: []` from a healthy estate are the same payload otherwise, and only one of them is good news.
        unreadable (int): How many sites we could not establish an answer for. A non-zero value means this overview is
            incomplete, and it is reported rather than hidden.
        policy (AutoRestartPolicy): The auto-restart budget, per service per site.
    """

    crashed: list[CrashedSiteService]
    suppressed: list[SuppressedSiteService]
    scanned: int
    unreadable: int
    policy: AutoRestartPolicy
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        crashed = []
        for crashed_item_data in self.crashed:
            crashed_item = crashed_item_data.to_dict()
            crashed.append(crashed_item)

        suppressed = []
        for suppressed_item_data in self.suppressed:
            suppressed_item = suppressed_item_data.to_dict()
            suppressed.append(suppressed_item)

        scanned = self.scanned

        unreadable = self.unreadable

        policy = self.policy.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "crashed": crashed,
                "suppressed": suppressed,
                "scanned": scanned,
                "unreadable": unreadable,
                "policy": policy,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.auto_restart_policy import AutoRestartPolicy  # noqa: PLC0415
        from ..models.crashed_site_service import CrashedSiteService  # noqa: PLC0415
        from ..models.suppressed_site_service import SuppressedSiteService  # noqa: PLC0415

        d = dict(src_dict)
        crashed = []
        _crashed = d.pop("crashed")
        for crashed_item_data in _crashed:
            crashed_item = CrashedSiteService.from_dict(crashed_item_data)

            crashed.append(crashed_item)

        suppressed = []
        _suppressed = d.pop("suppressed")
        for suppressed_item_data in _suppressed:
            suppressed_item = SuppressedSiteService.from_dict(suppressed_item_data)

            suppressed.append(suppressed_item)

        scanned = d.pop("scanned")

        unreadable = d.pop("unreadable")

        policy = AutoRestartPolicy.from_dict(d.pop("policy"))

        service_health_overview = cls(
            crashed=crashed,
            suppressed=suppressed,
            scanned=scanned,
            unreadable=unreadable,
            policy=policy,
        )

        service_health_overview.additional_properties = d
        return service_health_overview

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
