from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_hub_server_keys_item_kind import AdsTrackingHubServerKeysItemKind

T = TypeVar("T", bound="AdsTrackingHubServerKeysItem")


@_attrs_define
class AdsTrackingHubServerKeysItem:
    """
    Attributes:
        kind (AdsTrackingHubServerKeysItemKind):
        network (str):
        set_ (bool):
        set_at (datetime.datetime | None):
        hint (str): The key's last four characters (blank when not set).
        account_id (str): The Pinterest ad account id (blank for every other kind).
        test_code (str): The network test code the key sends with (blank = live sends).
    """

    kind: AdsTrackingHubServerKeysItemKind
    network: str
    set_: bool
    set_at: datetime.datetime | None
    hint: str
    account_id: str
    test_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        network = self.network

        set_ = self.set_

        set_at: None | str
        if isinstance(self.set_at, datetime.datetime):
            set_at = self.set_at.isoformat()
        else:
            set_at = self.set_at

        hint = self.hint

        account_id = self.account_id

        test_code = self.test_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "network": network,
                "set": set_,
                "set_at": set_at,
                "hint": hint,
                "account_id": account_id,
                "test_code": test_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsTrackingHubServerKeysItemKind(d.pop("kind"))

        network = d.pop("network")

        set_ = d.pop("set")

        def _parse_set_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                set_at_type_0 = datetime.datetime.fromisoformat(data)

                return set_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        set_at = _parse_set_at(d.pop("set_at"))

        hint = d.pop("hint")

        account_id = d.pop("account_id")

        test_code = d.pop("test_code")

        ads_tracking_hub_server_keys_item = cls(
            kind=kind,
            network=network,
            set_=set_,
            set_at=set_at,
            hint=hint,
            account_id=account_id,
            test_code=test_code,
        )

        ads_tracking_hub_server_keys_item.additional_properties = d
        return ads_tracking_hub_server_keys_item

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
