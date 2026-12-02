from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_grant_revoke_outcome_reason import AdsGrantRevokeOutcomeReason
from ..models.ads_grant_revoke_outcome_state import AdsGrantRevokeOutcomeState

T = TypeVar("T", bound="AdsGrantRevokeOutcome")


@_attrs_define
class AdsGrantRevokeOutcome:
    """za-97: what Disconnect did with the person's grant at the network (docs/1006 §Connect).

    Attributes:
        network (str): The platform (`google`, `microsoft`, `meta`, `x`, `pinterest`).
        state (AdsGrantRevokeOutcomeState):
        reason (AdsGrantRevokeOutcomeReason):
        remove_url (str): The network's own page where the person removes Zinn® Ads themselves ("" when unknown).
    """

    network: str
    state: AdsGrantRevokeOutcomeState
    reason: AdsGrantRevokeOutcomeReason
    remove_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        state = self.state.value

        reason = self.reason.value

        remove_url = self.remove_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
                "state": state,
                "reason": reason,
                "remove_url": remove_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network = d.pop("network")

        state = AdsGrantRevokeOutcomeState(d.pop("state"))

        reason = AdsGrantRevokeOutcomeReason(d.pop("reason"))

        remove_url = d.pop("remove_url")

        ads_grant_revoke_outcome = cls(
            network=network,
            state=state,
            reason=reason,
            remove_url=remove_url,
        )

        ads_grant_revoke_outcome.additional_properties = d
        return ads_grant_revoke_outcome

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
