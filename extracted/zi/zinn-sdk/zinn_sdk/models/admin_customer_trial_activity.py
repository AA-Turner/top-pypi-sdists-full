from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_activity_state import TrialActivityState

if TYPE_CHECKING:
    from ..models.admin_customer_trial_activity_trial_type_0 import AdminCustomerTrialActivityTrialType0
    from ..models.trial_milestone import TrialMilestone


T = TypeVar("T", bound="AdminCustomerTrialActivity")


@_attrs_define
class AdminCustomerTrialActivity:
    """
    Attributes:
        org_id (UUID):
        state (TrialActivityState): `site_built` = a site answers but only on a preview address we operate; `activated`
            = a site is live on the customer's OWN domain (owner ruling 1108#19, 2026-11-08).
        trial (AdminCustomerTrialActivityTrialType0 | None):
        timeline (list[TrialMilestone]):
    """

    org_id: UUID
    state: TrialActivityState
    trial: AdminCustomerTrialActivityTrialType0 | None
    timeline: list[TrialMilestone]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_customer_trial_activity_trial_type_0 import AdminCustomerTrialActivityTrialType0  # noqa: PLC0415

        org_id = str(self.org_id)

        state = self.state.value

        trial: dict[str, Any] | None
        if isinstance(self.trial, AdminCustomerTrialActivityTrialType0):
            trial = self.trial.to_dict()
        else:
            trial = self.trial

        timeline = []
        for timeline_item_data in self.timeline:
            timeline_item = timeline_item_data.to_dict()
            timeline.append(timeline_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "state": state,
                "trial": trial,
                "timeline": timeline,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_customer_trial_activity_trial_type_0 import AdminCustomerTrialActivityTrialType0  # noqa: PLC0415
        from ..models.trial_milestone import TrialMilestone  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        state = TrialActivityState(d.pop("state"))

        def _parse_trial(data: object) -> AdminCustomerTrialActivityTrialType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                trial_type_0 = AdminCustomerTrialActivityTrialType0.from_dict(data)

                return trial_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCustomerTrialActivityTrialType0 | None, data)

        trial = _parse_trial(d.pop("trial"))

        timeline = []
        _timeline = d.pop("timeline")
        for timeline_item_data in _timeline:
            timeline_item = TrialMilestone.from_dict(timeline_item_data)

            timeline.append(timeline_item)

        admin_customer_trial_activity = cls(
            org_id=org_id,
            state=state,
            trial=trial,
            timeline=timeline,
        )

        admin_customer_trial_activity.additional_properties = d
        return admin_customer_trial_activity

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
