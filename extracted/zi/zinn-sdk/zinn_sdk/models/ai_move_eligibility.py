from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_eligibility_reason import AiMoveEligibilityReason

T = TypeVar("T", bound="AiMoveEligibility")


@_attrs_define
class AiMoveEligibility:
    """
    Attributes:
        offered (bool): The AI Move offer is launched to this account.
        eligible (bool):
        reason (AiMoveEligibilityReason):
        plan_name (str):
        terms_version (str): The consent line's version the intake records.
        own_cdn_connected (bool): The account has its own CDN connected (offered as the default edge).
    """

    offered: bool
    eligible: bool
    reason: AiMoveEligibilityReason
    plan_name: str
    terms_version: str
    own_cdn_connected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offered = self.offered

        eligible = self.eligible

        reason = self.reason.value

        plan_name = self.plan_name

        terms_version = self.terms_version

        own_cdn_connected = self.own_cdn_connected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered": offered,
                "eligible": eligible,
                "reason": reason,
                "plan_name": plan_name,
                "terms_version": terms_version,
                "own_cdn_connected": own_cdn_connected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        offered = d.pop("offered")

        eligible = d.pop("eligible")

        reason = AiMoveEligibilityReason(d.pop("reason"))

        plan_name = d.pop("plan_name")

        terms_version = d.pop("terms_version")

        own_cdn_connected = d.pop("own_cdn_connected")

        ai_move_eligibility = cls(
            offered=offered,
            eligible=eligible,
            reason=reason,
            plan_name=plan_name,
            terms_version=terms_version,
            own_cdn_connected=own_cdn_connected,
        )

        ai_move_eligibility.additional_properties = d
        return ai_move_eligibility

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
