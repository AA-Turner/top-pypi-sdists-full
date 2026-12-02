from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_autopilot_account_hold_type_0 import AdsAutopilotAccountHoldType0
    from ..models.ads_autopilot_last_run_type_0 import AdsAutopilotLastRunType0
    from ..models.ads_autopilot_own_values import AdsAutopilotOwnValues
    from ..models.ads_autopilot_steps_item import AdsAutopilotStepsItem


T = TypeVar("T", bound="AdsAutopilot")


@_attrs_define
class AdsAutopilot:
    """za-14 — what the autopilot does on one connected ad account.

    Attributes:
        connection_id (UUID):
        platform (str):  Example: google.
        own_values (AdsAutopilotOwnValues): WASTEFIX r3 (za-79) — "Automatic actions, your values": each threshold the
            waste autopilot decides by, the customer's value beside the recommended one (the screen's "Recommended" label
            and "Reset to recommended"). Set through `updateAdsConnection` (`waste_threshold_minor`, `cluster_min_terms`,
            `modes.negatives`).
        steps (list[AdsAutopilotStepsItem]):
        last_run (AdsAutopilotLastRunType0 | None):
        account_hold (AdsAutopilotAccountHoldType0 | None): za-80 (docs/1006 §53): whether Google has paused the whole
            account (advertiser verification, suspension, billing), read every hour. While `held`, no automatic change
            judged on traffic is sent or queued; the hour it lifts the autopilot resumes and every running push test's end
            date moves on by the days it was paused (`tests_extended`). Null before the account was first checked. Read from
            rows only.
    """

    connection_id: UUID
    platform: str
    own_values: AdsAutopilotOwnValues
    steps: list[AdsAutopilotStepsItem]
    last_run: AdsAutopilotLastRunType0 | None
    account_hold: AdsAutopilotAccountHoldType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_autopilot_account_hold_type_0 import AdsAutopilotAccountHoldType0  # noqa: PLC0415
        from ..models.ads_autopilot_last_run_type_0 import AdsAutopilotLastRunType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        platform = self.platform

        own_values = self.own_values.to_dict()

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        last_run: dict[str, Any] | None
        if isinstance(self.last_run, AdsAutopilotLastRunType0):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        account_hold: dict[str, Any] | None
        if isinstance(self.account_hold, AdsAutopilotAccountHoldType0):
            account_hold = self.account_hold.to_dict()
        else:
            account_hold = self.account_hold

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "own_values": own_values,
                "steps": steps,
                "last_run": last_run,
                "account_hold": account_hold,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_autopilot_account_hold_type_0 import AdsAutopilotAccountHoldType0  # noqa: PLC0415
        from ..models.ads_autopilot_last_run_type_0 import AdsAutopilotLastRunType0  # noqa: PLC0415
        from ..models.ads_autopilot_own_values import AdsAutopilotOwnValues  # noqa: PLC0415
        from ..models.ads_autopilot_steps_item import AdsAutopilotStepsItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        own_values = AdsAutopilotOwnValues.from_dict(d.pop("own_values"))

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = AdsAutopilotStepsItem.from_dict(steps_item_data)

            steps.append(steps_item)

        def _parse_last_run(data: object) -> AdsAutopilotLastRunType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_0 = AdsAutopilotLastRunType0.from_dict(data)

                return last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAutopilotLastRunType0 | None, data)

        last_run = _parse_last_run(d.pop("last_run"))

        def _parse_account_hold(data: object) -> AdsAutopilotAccountHoldType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                account_hold_type_0 = AdsAutopilotAccountHoldType0.from_dict(data)

                return account_hold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAutopilotAccountHoldType0 | None, data)

        account_hold = _parse_account_hold(d.pop("account_hold"))

        ads_autopilot = cls(
            connection_id=connection_id,
            platform=platform,
            own_values=own_values,
            steps=steps,
            last_run=last_run,
            account_hold=account_hold,
        )

        ads_autopilot.additional_properties = d
        return ads_autopilot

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
