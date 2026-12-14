from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dispute_partner_seo_autopilot_order_body_reason_code import DisputePartnerSeoAutopilotOrderBodyReasonCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="DisputePartnerSeoAutopilotOrderBody")


@_attrs_define
class DisputePartnerSeoAutopilotOrderBody:
    """
    Attributes:
        reason_code (DisputePartnerSeoAutopilotOrderBodyReasonCode):
        reason (str | Unset):
        evidence_urls (list[str] | Unset):
    """

    reason_code: DisputePartnerSeoAutopilotOrderBodyReasonCode
    reason: str | Unset = UNSET
    evidence_urls: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason_code = self.reason_code.value

        reason = self.reason

        evidence_urls: list[str] | Unset = UNSET
        if not isinstance(self.evidence_urls, Unset):
            evidence_urls = self.evidence_urls

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason_code": reason_code,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if evidence_urls is not UNSET:
            field_dict["evidence_urls"] = evidence_urls

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason_code = DisputePartnerSeoAutopilotOrderBodyReasonCode(d.pop("reason_code"))

        reason = d.pop("reason", UNSET)

        evidence_urls = cast(list[str], d.pop("evidence_urls", UNSET))

        dispute_partner_seo_autopilot_order_body = cls(
            reason_code=reason_code,
            reason=reason,
            evidence_urls=evidence_urls,
        )

        dispute_partner_seo_autopilot_order_body.additional_properties = d
        return dispute_partner_seo_autopilot_order_body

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
