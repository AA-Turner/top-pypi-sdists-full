from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TrialPlanType0")


@_attrs_define
class TrialPlanType0:
    """s1014 L70. The plan this trial was started for (the one the customer clicked) and the application it installs, so
    the create-site form opens on that application — a "Moodle Pro" trial opens on Moodle, not WordPress. `null` when no
    plan was recorded (a staff grant); the form then keeps its own default.

        Attributes:
            plan_code (str):
            plan_name (str):
            application (None | str): The one-click application key the plan installs (`moodle`), or `null`.
    """

    plan_code: str
    plan_name: str
    application: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        application: None | str
        application = self.application

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "application": application,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        def _parse_application(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        application = _parse_application(d.pop("application"))

        trial_plan_type_0 = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            application=application,
        )

        trial_plan_type_0.additional_properties = d
        return trial_plan_type_0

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
