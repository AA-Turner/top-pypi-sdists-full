from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdsTrackingHubKeyBody")


@_attrs_define
class SetAdsTrackingHubKeyBody:
    """
    Attributes:
        key (str):
        account_id (str | Unset): pinterest_capi only, and required there: the numeric Pinterest ad account id the
            conversion token belongs to (the Conversions API posts to /ad_accounts/{id}/events). Any other kind refuses it
            (badAccount).
        test_code (str | Unset): Optional network test code: Meta / TikTok test_event_code, Pinterest test=true, GA4's
            validation server, OpenAI validate_only for openai_capi (za-335: any value; OpenAI checks each event and saves
            none). Events sent with it appear in the network's test view only and are not counted as conversions. LinkedIn
            has no test mode and refuses it (badTestCode). reddit_capi (platform organisation only, refused as badKeyKind
            elsewhere): Reddit's test_id, kept in Vault beside the token and sent ONLY by the hub test event (POST
            /v1/ads/tracking-hub/reddit-test-event), never on a production event.
    """

    key: str
    account_id: str | Unset = UNSET
    test_code: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        account_id = self.account_id

        test_code = self.test_code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
            }
        )
        if account_id is not UNSET:
            field_dict["account_id"] = account_id
        if test_code is not UNSET:
            field_dict["test_code"] = test_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        account_id = d.pop("account_id", UNSET)

        test_code = d.pop("test_code", UNSET)

        set_ads_tracking_hub_key_body = cls(
            key=key,
            account_id=account_id,
            test_code=test_code,
        )

        return set_ads_tracking_hub_key_body
