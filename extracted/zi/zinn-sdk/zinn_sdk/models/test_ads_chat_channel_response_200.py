from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.test_ads_chat_channel_response_200_failure import TestAdsChatChannelResponse200Failure

if TYPE_CHECKING:
    from ..models.ads_chat_channel import AdsChatChannel


T = TypeVar("T", bound="TestAdsChatChannelResponse200")


@_attrs_define
class TestAdsChatChannelResponse200:
    """
    Attributes:
        ok (bool):
        failure (TestAdsChatChannelResponse200Failure):
        data (AdsChatChannel): A Slack or Microsoft Teams channel the organisation's Zinn® Ads alerts go to (za-198).
    """

    ok: bool
    failure: TestAdsChatChannelResponse200Failure
    data: AdsChatChannel
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        failure = self.failure.value

        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "failure": failure,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_chat_channel import AdsChatChannel  # noqa: PLC0415

        d = dict(src_dict)
        ok = d.pop("ok")

        failure = TestAdsChatChannelResponse200Failure(d.pop("failure"))

        data = AdsChatChannel.from_dict(d.pop("data"))

        test_ads_chat_channel_response_200 = cls(
            ok=ok,
            failure=failure,
            data=data,
        )

        test_ads_chat_channel_response_200.additional_properties = d
        return test_ads_chat_channel_response_200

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
