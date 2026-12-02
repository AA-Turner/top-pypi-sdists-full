from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_zero_bounce_modes_item import EmailMarketingZeroBounceModesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingZeroBounce")


@_attrs_define
class EmailMarketingZeroBounce:
    """
    Attributes:
        connected (bool):
        key_hint (None | str): The key's last four characters; null when none is connected.
        connected_at (datetime.datetime | None):
        modes (list[EmailMarketingZeroBounceModesItem]):
        credits_ (int | Unset): Only on `PUT`: the credit balance ZeroBounce reported for the key.
    """

    connected: bool
    key_hint: None | str
    connected_at: datetime.datetime | None
    modes: list[EmailMarketingZeroBounceModesItem]
    credits_: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connected = self.connected

        key_hint: None | str
        key_hint = self.key_hint

        connected_at: None | str
        if isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        modes = []
        for modes_item_data in self.modes:
            modes_item = modes_item_data.value
            modes.append(modes_item)

        credits_ = self.credits_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connected": connected,
                "key_hint": key_hint,
                "connected_at": connected_at,
                "modes": modes,
            }
        )
        if credits_ is not UNSET:
            field_dict["credits"] = credits_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connected = d.pop("connected")

        def _parse_key_hint(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        key_hint = _parse_key_hint(d.pop("key_hint"))

        def _parse_connected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connected_at_type_0 = datetime.datetime.fromisoformat(data)

                return connected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        connected_at = _parse_connected_at(d.pop("connected_at"))

        modes = []
        _modes = d.pop("modes")
        for modes_item_data in _modes:
            modes_item = EmailMarketingZeroBounceModesItem(modes_item_data)

            modes.append(modes_item)

        credits_ = d.pop("credits", UNSET)

        email_marketing_zero_bounce = cls(
            connected=connected,
            key_hint=key_hint,
            connected_at=connected_at,
            modes=modes,
            credits_=credits_,
        )

        email_marketing_zero_bounce.additional_properties = d
        return email_marketing_zero_bounce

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
