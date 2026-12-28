from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.deploy_referral_earned_item import DeployReferralEarnedItem
    from ..models.deploy_referral_reward_type_0 import DeployReferralRewardType0


T = TypeVar("T", bound="DeployReferral")


@_attrs_define
class DeployReferral:
    """
    Attributes:
        code (str): Add as `ref=` to a Deploy link or button. Example: ZABCDEFGH2.
        share_url (str):  Example: https://zinndigital.com/container-hosting?ref=ZABCDEFGH2.
        reward (DeployReferralRewardType0 | None): The credit per new paying customer in your billing currency; null
            while no exchange rate is stored.
        signed_up (int): Customers who signed up through your code.
        credited (int): Of those, how many have paid and earned you credit.
        earned (list[DeployReferralEarnedItem]):
    """

    code: str
    share_url: str
    reward: DeployReferralRewardType0 | None
    signed_up: int
    credited: int
    earned: list[DeployReferralEarnedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.deploy_referral_reward_type_0 import DeployReferralRewardType0  # noqa: PLC0415

        code = self.code

        share_url = self.share_url

        reward: dict[str, Any] | None
        if isinstance(self.reward, DeployReferralRewardType0):
            reward = self.reward.to_dict()
        else:
            reward = self.reward

        signed_up = self.signed_up

        credited = self.credited

        earned = []
        for earned_item_data in self.earned:
            earned_item = earned_item_data.to_dict()
            earned.append(earned_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "share_url": share_url,
                "reward": reward,
                "signed_up": signed_up,
                "credited": credited,
                "earned": earned,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deploy_referral_earned_item import DeployReferralEarnedItem  # noqa: PLC0415
        from ..models.deploy_referral_reward_type_0 import DeployReferralRewardType0  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        share_url = d.pop("share_url")

        def _parse_reward(data: object) -> DeployReferralRewardType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                reward_type_0 = DeployReferralRewardType0.from_dict(data)

                return reward_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DeployReferralRewardType0 | None, data)

        reward = _parse_reward(d.pop("reward"))

        signed_up = d.pop("signed_up")

        credited = d.pop("credited")

        earned = []
        _earned = d.pop("earned")
        for earned_item_data in _earned:
            earned_item = DeployReferralEarnedItem.from_dict(earned_item_data)

            earned.append(earned_item)

        deploy_referral = cls(
            code=code,
            share_url=share_url,
            reward=reward,
            signed_up=signed_up,
            credited=credited,
            earned=earned,
        )

        deploy_referral.additional_properties = d
        return deploy_referral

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
