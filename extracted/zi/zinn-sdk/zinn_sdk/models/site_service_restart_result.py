from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.restart_guard_state import RestartGuardState
    from ..models.site_service_restart_outcome import SiteServiceRestartOutcome


T = TypeVar("T", bound="SiteServiceRestartResult")


@_attrs_define
class SiteServiceRestartResult:
    """The outcome of the restart, and where the loop guard now stands.

    Attributes:
        outcomes (list[SiteServiceRestartOutcome]):
        guard (RestartGuardState): The loop guard's position for the service that was acted on.
    """

    outcomes: list[SiteServiceRestartOutcome]
    guard: RestartGuardState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcomes = []
        for outcomes_item_data in self.outcomes:
            outcomes_item = outcomes_item_data.to_dict()
            outcomes.append(outcomes_item)

        guard = self.guard.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcomes": outcomes,
                "guard": guard,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.restart_guard_state import RestartGuardState  # noqa: PLC0415
        from ..models.site_service_restart_outcome import SiteServiceRestartOutcome  # noqa: PLC0415

        d = dict(src_dict)
        outcomes = []
        _outcomes = d.pop("outcomes")
        for outcomes_item_data in _outcomes:
            outcomes_item = SiteServiceRestartOutcome.from_dict(outcomes_item_data)

            outcomes.append(outcomes_item)

        guard = RestartGuardState.from_dict(d.pop("guard"))

        site_service_restart_result = cls(
            outcomes=outcomes,
            guard=guard,
        )

        site_service_restart_result.additional_properties = d
        return site_service_restart_result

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
