from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.answer_partner_consent_response_200_state import AnswerPartnerConsentResponse200State

T = TypeVar("T", bound="AnswerPartnerConsentResponse200")


@_attrs_define
class AnswerPartnerConsentResponse200:
    """
    Attributes:
        state (AnswerPartnerConsentResponse200State):
        partner (str):
    """

    state: AnswerPartnerConsentResponse200State
    partner: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        partner = self.partner

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "partner": partner,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = AnswerPartnerConsentResponse200State(d.pop("state"))

        partner = d.pop("partner")

        answer_partner_consent_response_200 = cls(
            state=state,
            partner=partner,
        )

        answer_partner_consent_response_200.additional_properties = d
        return answer_partner_consent_response_200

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
