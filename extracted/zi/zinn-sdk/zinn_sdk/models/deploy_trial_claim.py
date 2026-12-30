from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DeployTrialClaim")


@_attrs_define
class DeployTrialClaim:
    """
    Attributes:
        claim_token (str):
        device_id (str | Unset): The random id our dashboard keeps in this browser. Only a free app uses it, to keep the
            free plan at one app per person; stored as a keyed hash. Leave it out elsewhere.
    """

    claim_token: str
    device_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        claim_token = self.claim_token

        device_id = self.device_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "claim_token": claim_token,
            }
        )
        if device_id is not UNSET:
            field_dict["device_id"] = device_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        claim_token = d.pop("claim_token")

        device_id = d.pop("device_id", UNSET)

        deploy_trial_claim = cls(
            claim_token=claim_token,
            device_id=device_id,
        )

        deploy_trial_claim.additional_properties = d
        return deploy_trial_claim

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
