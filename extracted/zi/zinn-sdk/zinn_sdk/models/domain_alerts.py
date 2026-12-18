from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_alert_search import DomainAlertSearch
    from ..models.domain_alerts_plans_item import DomainAlertsPlansItem


T = TypeVar("T", bound="DomainAlerts")


@_attrs_define
class DomainAlerts:
    """
    Attributes:
        allowed (int | None): Active searches allowed; null when unlimited.
        unlimited (bool):
        free (int): Active searches every organisation keeps with no plan.
        active (int):
        hard_max (int): Saved searches an organisation may keep at all, paused included.
        plans (list[DomainAlertsPlansItem]):
        searches (list[DomainAlertSearch]):
    """

    allowed: int | None
    unlimited: bool
    free: int
    active: int
    hard_max: int
    plans: list[DomainAlertsPlansItem]
    searches: list[DomainAlertSearch]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed: int | None
        allowed = self.allowed

        unlimited = self.unlimited

        free = self.free

        active = self.active

        hard_max = self.hard_max

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        searches = []
        for searches_item_data in self.searches:
            searches_item = searches_item_data.to_dict()
            searches.append(searches_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed": allowed,
                "unlimited": unlimited,
                "free": free,
                "active": active,
                "hard_max": hard_max,
                "plans": plans,
                "searches": searches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_alert_search import DomainAlertSearch  # noqa: PLC0415
        from ..models.domain_alerts_plans_item import DomainAlertsPlansItem  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_allowed(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        allowed = _parse_allowed(d.pop("allowed"))

        unlimited = d.pop("unlimited")

        free = d.pop("free")

        active = d.pop("active")

        hard_max = d.pop("hard_max")

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = DomainAlertsPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        searches = []
        _searches = d.pop("searches")
        for searches_item_data in _searches:
            searches_item = DomainAlertSearch.from_dict(searches_item_data)

            searches.append(searches_item)

        domain_alerts = cls(
            allowed=allowed,
            unlimited=unlimited,
            free=free,
            active=active,
            hard_max=hard_max,
            plans=plans,
            searches=searches,
        )

        domain_alerts.additional_properties = d
        return domain_alerts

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
