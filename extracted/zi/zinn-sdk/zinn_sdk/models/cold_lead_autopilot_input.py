from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ColdLeadAutopilotInput")


@_attrs_define
class ColdLeadAutopilotInput:
    """
    Attributes:
        saved_search_id (UUID): One of the organisation's saved lead searches (`GET /v1/leads/saved-searches`).
        daily_cap_minor (int): The most it may spend per UTC day, in USD cents.
        enabled (bool | Unset):  Default: True.
        use_live_find (bool | Unset): Top the day up with a Live Find order from what is left of the cap. Default:
            False.
    """

    saved_search_id: UUID
    daily_cap_minor: int
    enabled: bool | Unset = True
    use_live_find: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        saved_search_id = str(self.saved_search_id)

        daily_cap_minor = self.daily_cap_minor

        enabled = self.enabled

        use_live_find = self.use_live_find

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "saved_search_id": saved_search_id,
                "daily_cap_minor": daily_cap_minor,
            }
        )
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if use_live_find is not UNSET:
            field_dict["use_live_find"] = use_live_find

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        saved_search_id = UUID(d.pop("saved_search_id"))

        daily_cap_minor = d.pop("daily_cap_minor")

        enabled = d.pop("enabled", UNSET)

        use_live_find = d.pop("use_live_find", UNSET)

        cold_lead_autopilot_input = cls(
            saved_search_id=saved_search_id,
            daily_cap_minor=daily_cap_minor,
            enabled=enabled,
            use_live_find=use_live_find,
        )

        cold_lead_autopilot_input.additional_properties = d
        return cold_lead_autopilot_input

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
