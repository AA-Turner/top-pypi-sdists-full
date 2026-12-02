from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_crm_stage_rule_step import AdsCrmStageRuleStep
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsCrmStageRule")


@_attrs_define
class AdsCrmStageRule:
    """
    Attributes:
        stage (str): The stage id in the CRM (`sql`, a Pipedrive stage id, `won`).
        step (AdsCrmStageRuleStep):
        action (str): One of this account's conversion actions.
        value_minor (int | None | Unset): A fixed value in integer minor units of the source currency.
        use_crm_value (bool | Unset): Send the CRM's own deal value instead.
    """

    stage: str
    step: AdsCrmStageRuleStep
    action: str
    value_minor: int | None | Unset = UNSET
    use_crm_value: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stage = self.stage

        step = self.step.value

        action = self.action

        value_minor: int | None | Unset
        if isinstance(self.value_minor, Unset):
            value_minor = UNSET
        else:
            value_minor = self.value_minor

        use_crm_value = self.use_crm_value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stage": stage,
                "step": step,
                "action": action,
            }
        )
        if value_minor is not UNSET:
            field_dict["value_minor"] = value_minor
        if use_crm_value is not UNSET:
            field_dict["use_crm_value"] = use_crm_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stage = d.pop("stage")

        step = AdsCrmStageRuleStep(d.pop("step"))

        action = d.pop("action")

        def _parse_value_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        value_minor = _parse_value_minor(d.pop("value_minor", UNSET))

        use_crm_value = d.pop("use_crm_value", UNSET)

        ads_crm_stage_rule = cls(
            stage=stage,
            step=step,
            action=action,
            value_minor=value_minor,
            use_crm_value=use_crm_value,
        )

        ads_crm_stage_rule.additional_properties = d
        return ads_crm_stage_rule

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
